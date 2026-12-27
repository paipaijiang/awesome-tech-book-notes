# Python HTTP 客户端连接池与限流实践

## 为什么复用连接
连接池减少重复 TCP/TLS 握手，但需要设置连接数、超时、重试和连接生命周期。不同 HTTP 客户端的参数名和默认值不同。

## Requests Session 示例
```python
import requests
from requests.adapters import HTTPAdapter

session = requests.Session()
adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20, max_retries=0)
session.mount("https://", adapter)
session.mount("http://", adapter)

response = session.get("https://example.com/health", timeout=(3, 8))
response.raise_for_status()
```

## 限流
连接池大小不是 QPS 限制。需要根据 API 配额使用令牌桶或漏桶，并对 429 读取 Retry-After。重试应有限且只针对可重试错误。

## 资源管理
复用 Session 时注意线程安全边界；响应体应及时读取或关闭，避免连接无法归还池中。

## 验收
监控连接池等待、超时、重试、429 比例和请求延迟，确保峰值期间不超过下游承载能力。