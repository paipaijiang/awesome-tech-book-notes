# Alert Correlation：Python 告警关联最小项目

一个用于学习告警去重、事件关联和 API 接入的 Python 项目。核心关联引擎仅依赖标准库；HTTP 服务使用 FastAPI，接收记录使用 SQLite。项目不连接真实监控平台，也不会执行生产操作。

## 功能

- 规范化告警标签并生成稳定 SHA-256 指纹；
- 使用 source_id 实现重复投递幂等；
- 按时间窗口筛选候选事件，并输出可解释的关联分数；
- 最高分并列时拒绝自动合并；
- 适配 Alertmanager firing / resolved 通知；
- 逐条恢复告警实例，只有事件内全部告警恢复后才关闭事件；
- 将恢复事件写入 SQLite，应用重启后重放恢复状态；
- 支持按 ACTIVE / RESOLVED 查询事件；
- 使用 unittest 覆盖引擎、API、持久化和 webhook 映射。

## 环境与启动

- Python 3.10+
- HTTP API：FastAPI + Uvicorn
- 持久化：SQLite

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
uvicorn alert_correlation.app:app --reload
```

默认数据库文件为当前目录下的 `alert-correlation.db`，可通过 `ALERT_DB_PATH` 指定。接口文档：`http://127.0.0.1:8000/docs`。

## API

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/alerts` | 接收一条标准化告警 |
| POST | `/alerts/{source_id}/resolve` | 恢复一条告警实例（标准化接口） |
| POST | `/webhooks/alertmanager` | 接收原生 Alertmanager webhook 批次 |
| GET | `/incidents` | 查询事件列表，可按状态过滤 |
| GET | `/incidents/{incident_id}` | 查询事件详情 |

### 接收告警

```bash
curl -X POST http://127.0.0.1:8000/alerts \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "prometheus:abc123:2026-12-27T10:00:00+00:00",
    "app_id": "order-api",
    "resource": "pod/order-api-7d9",
    "alert_name": "CPU_HIGH",
    "starts_at": "2026-12-27T10:00:00+00:00",
    "labels": {"severity": "critical"}
  }'
```

### 恢复一条告警

```bash
curl -X POST http://127.0.0.1:8000/alerts/prometheus%3Aabc123%3A2026-12-27T10%3A00%3A00%2B00%3A00/resolve \
  -H "Content-Type: application/json" \
  -d '{"resolved_at":"2026-12-27T10:08:00+00:00"}'
```

响应中的 `incident_status` 可能是：

- `ACTIVE`：事件内仍有未恢复告警；
- `RESOLVED`：事件内所有已接收告警均已恢复。

重复提交同一恢复通知是幂等的，返回 `changed=false`。不存在的 source_id 返回 404。恢复时间必须包含时区。

### 按状态查询

```bash
curl "http://127.0.0.1:8000/incidents?status=ACTIVE"
curl "http://127.0.0.1:8000/incidents?status=RESOLVED"
```

## Alertmanager webhook 直接接入

服务提供 POST /webhooks/alertmanager，可以直接接收 Alertmanager 原生 JSON，不需要调用方先运行 Python 适配器。

~~~bash
curl -X POST http://127.0.0.1:8000/webhooks/alertmanager \
  -H "Content-Type: application/json" \
  -d '{
    "receiver": "ops-webhook",
    "status": "firing",
    "version": "4",
    "groupKey": "{}:{alertname=\"HighCPU\"}",
    "alerts": [{
      "status": "firing",
      "labels": {
        "alertname": "HighCPU",
        "appid": "order-api",
        "instance": "10.0.0.8:9100",
        "severity": "critical"
      },
      "startsAt": "2026-12-27T10:00:00Z",
      "endsAt": "0001-01-01T00:00:00Z",
      "fingerprint": "abc123"
    }]
  }'
~~~

响应示例：

~~~json
{
  "accepted": 1,
  "duplicates": 0,
  "resolved": 0,
  "errors": []
}
~~~

字段含义：

- accepted：本次新接收并持久化的 firing 告警数；
- duplicates：按 source_id 判定为重复投递的数量；
- resolved：本次成功处理的恢复告警实例数；
- errors：逐条解析失败或找不到待恢复 source_id 的错误。单条错误不会阻止同批次其他有效记录处理。

重复 webhook 可安全重试。有效告警和恢复记录在一个 SQLite 事务中持久化；若持久化失败，接口返回 503，内存状态不会发布。恢复时间使用服务接收时间；当前示例没有使用 Alertmanager 的 endsAt 作为恢复时间。

### Alertmanager receiver 配置示例

在 Alertmanager 配置中配置 webhook receiver，并开启 send_resolved：

~~~yaml
route:
  receiver: ops-webhook

receivers:
  - name: ops-webhook
    webhook_configs:
      - url: "http://YOUR_API_HOST:8000/webhooks/alertmanager"
        send_resolved: true
        max_alerts: 0
~~~

将 YOUR_API_HOST 替换为运行本项目 API 的实际主机地址；生产环境还应按部署环境配置 HTTPS、网络访问控制和 webhook 鉴权。修改配置后按实际部署方式校验并重载 Alertmanager。

### 标签映射约定

- 应用标识按顺序读取 appid、app_id、service；
- 资源标识按顺序读取 instance、pod、container、namespace；
- 告警名称读取 alertname；
- 告警实例 source_id 使用 Alertmanager fingerprint 与 startsAt 组合，要求 firing/resolved 两次通知的这两个值保持一致。

适配器仍可单独用于脚本或离线测试：parse_alertmanager_webhook(payload) 返回 alerts、resolved_source_ids 和逐条 errors。HTTP 接口内部直接调用该解析器，再由关联引擎完成处理与 SQLite 持久化。


## 事件关闭规则

假设一个事件包含 A、B、C 三条告警：

1. A 恢复：事件仍为 ACTIVE；
2. B 恢复：事件仍为 ACTIVE；
3. C 恢复：事件变为 RESOLVED。

这是教学项目的简化规则。生产系统通常还要考虑恢复延迟、抖动、告警重新 firing、事件静默、人工关闭、迟到通知、告警实例身份变化，以及服务级别的关闭策略。不要仅凭一条告警恢复就关闭整个故障事件。

## SQLite 表

- `accepted_alerts`：保存首次接收的 firing 告警；
- `resolved_alerts`：保存已处理的恢复通知，source_id 为主键。

启动时先重放 firing，再重放 resolved，以恢复事件状态。SQLite 与内存引擎之间通过“复制引擎状态—持久化—发布新状态”降低单进程下写入失败导致的内存/数据库不一致风险。

## 重要边界

这是单进程教学实现。RLock 只保护当前进程，不是分布式锁；多 worker 各自拥有独立内存状态，不能直接横向扩容。生产环境需要数据库事务与唯一约束、并发协调、鉴权、限流、租户隔离、审计、状态迁移、事件人工合并/拆分、数据保留策略和监控告警。

本项目不连接真实监控平台，不执行生产变更。示例应用名和告警均为虚构内容。
