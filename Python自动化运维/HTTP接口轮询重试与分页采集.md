# HTTP 接口轮询、重试与分页采集

## 1. 轮询采集的可靠性问题

运维平台常通过定时轮询接口获取告警、指标或任务状态。接口可能超时、限流、返回重复数据、分页不完整或短暂不可用。可靠采集要同时处理请求超时、重试、分页、去重、游标推进和数据落地。

## 2. 设计原则

- 连接超时和读取超时分开设置。
- 只对可重试错误重试，例如连接失败、超时、429 和部分 5xx。
- 对 400、401、403 等错误先处理请求或权限，不要无限重试。
- 使用指数退避和随机抖动，尊重 Retry-After。
- 每次分页都设置最大页数或总时长，防止游标异常造成无限循环。
- 先持久化数据，再推进 checkpoint，避免丢数。
- 使用稳定业务主键做幂等 upsert，而不是仅依赖内存去重。

## 3. 参考实现（Python 标准库）

    import json
    import time
    import urllib.error
    import urllib.parse
    import urllib.request

    def get_json(url, timeout=10, attempts=4):
        for attempt in range(attempts):
            try:
                request = urllib.request.Request(
                    url, headers={"Accept": "application/json"}
                )
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504):
                    raise
                if attempt == attempts - 1:
                    raise
            except (urllib.error.URLError, TimeoutError):
                if attempt == attempts - 1:
                    raise
            time.sleep(min(2 ** attempt, 30))

该示例用于说明最小重试思路。生产实现还应解析 Retry-After、添加随机抖动、记录请求 ID，并区分连接与读取超时。

## 4. 分页处理

常见分页方式包括 page/size、offset/limit 和 cursor。优先使用服务端提供的 next_cursor 或 next_page_token。不要在数据持续变化的接口上假设 offset 分页永远稳定；新增或删除记录可能导致重复或跳过。

建议每页完成以下步骤：
1. 请求当前页。
2. 校验响应结构和数据条数。
3. 按唯一键写入持久化存储。
4. 成功后保存下一页游标。
5. 检查游标是否重复、页数是否超限。

## 5. 时间窗口与补采

使用明确的时间字段和时区。轮询时保留重叠窗口，例如上次 checkpoint 向前回看一小段，再通过唯一键去重，以降低接口延迟和时钟偏差造成的漏采风险。重叠窗口大小应根据数据延迟、接口限制和业务 SLA 评估。

## 6. 运行指标

- 请求总数、成功率、状态码分布和请求耗时。
- 重试次数、限流次数、超时次数。
- 每轮采集记录数、重复数、解析失败数。
- 当前 checkpoint、最老数据年龄和采集延迟。
- 分页总数、异常游标次数和任务执行时长。

## 7. 凭据与安全

凭据通过环境变量或受控密钥系统注入，日志中不得输出 Authorization、Cookie 或完整请求 URL 中的敏感参数。只访问授权 API，限制轮询频率，遵守接口使用约定。

## 8. 故障恢复

采集失败时保留上次成功 checkpoint，不要先推进再补数据。重启后从 checkpoint 和重叠时间窗口恢复。对连续失败设置告警，对无法解析的原始响应做受控留存，便于定位 schema 变化。
