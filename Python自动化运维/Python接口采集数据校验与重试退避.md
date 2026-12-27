# Python 接口采集：数据校验与重试退避

## 采集流程
请求 → 状态码检查 → JSON 解析 → schema 校验 → 去重 → 持久化。任何一步失败都应记录接口、请求标识、耗时和错误类型。

## 超时与重试
连接超时和读取超时应分开配置。只对可重试错误（连接中断、部分 5xx、429）有限重试；参数错误和大多数 4xx 不应盲目重试。使用指数退避与随机抖动，并尊重 Retry-After。

## 示例
```python
import random
import time
import requests

def get_json(url, attempts=3):
    for attempt in range(attempts):
        try:
            response = requests.get(url, timeout=(3, 10))
            if response.status_code == 429 or response.status_code >= 500:
                response.raise_for_status()
            response.raise_for_status()
            return response.json()
        except (requests.Timeout, requests.ConnectionError):
            if attempt + 1 == attempts:
                raise
            time.sleep(min(8, 2 ** attempt) + random.random())
```
生产实现还应区分 429、Retry-After、响应体大小和 JSON 格式错误。

## 数据质量
检查必填字段、类型、时间戳范围、重复主键和数据新鲜度。采集成功不等于数据正确。

## 运维
监控请求成功率、重试次数、采集延迟、数据缺口和接口限流。