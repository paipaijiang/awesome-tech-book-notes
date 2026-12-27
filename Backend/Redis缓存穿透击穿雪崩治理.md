# Redis 缓存穿透、击穿与雪崩治理

## 问题区分
- 穿透：查询不存在的数据，缓存和数据库都被访问。
- 击穿：热点 key 过期，大量请求同时回源。
- 雪崩：大量 key 同时失效或缓存整体不可用，数据库流量骤增。

## 治理方式
穿透可对不存在的数据短暂缓存空值、校验参数或使用布隆过滤器；击穿可采用互斥重建、逻辑过期和后台刷新；雪崩可为 TTL 加随机抖动、分批预热、限制回源并发并对非核心请求降级。

## TTL 抖动示例
```python
import random

def cache_ttl(base_seconds: int) -> int:
    if base_seconds <= 0:
        raise ValueError("base_seconds must be positive")
    return base_seconds + random.randint(0, max(1, base_seconds // 5))
```

互斥锁应设置过期时间并用唯一 token 解锁，避免误删其他请求持有的锁。

## 排障顺序
先确认 Redis 可用性、命中率、过期/淘汰数量、慢命令和网络延迟；再看数据库 QPS、连接池等待和慢 SQL；最后关联热点 key 与请求分布。命中率下降本身不能证明 Redis 故障。

## 验收指标
命中率、回源 QPS、热点 key 分布、重建并发、Redis 延迟、数据库连接等待和降级比例应联合观察。