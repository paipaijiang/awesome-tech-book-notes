# Redis 缓存实践与常见故障排查

> 从应用开发与运维交界处介绍 Redis 常见数据结构、命令、缓存风险和排障方法。生产执行命令前应确认权限、数据影响和变更流程。

## 1. Redis 在系统里做什么

Redis 是以内存为主要工作介质的数据结构服务器，常用于缓存、计数、会话、排行榜、轻量队列和分布式协调。

| 数据结构 | 常见用途 | 常见命令 |
|---|---|---|
| String | 缓存对象、计数器、简单状态 | GET、SET、INCR |
| Hash | 对象字段 | HGET、HSET、HGETALL |
| List | 简单队列、列表 | LPUSH、RPOP、LRANGE |
| Set | 去重、集合关系 | SADD、SISMEMBER、SINTER |
| Sorted Set | 排行榜、按分数排序 | ZADD、ZRANGE、ZREVRANGE |
| Stream | 消息流和消费组 | XADD、XREADGROUP、XACK |

选择结构时先看访问模式、数据量、过期要求和并发语义。

## 2. 常用操作示例

~~~bash
# 写入并设置 10 分钟过期
SET user:1001:name "Alice" EX 600

# 查看剩余 TTL
TTL user:1001:name

# Hash 对象
HSET user:1001 profile_name "Alice" level "3"
HGETALL user:1001

# 计数器
INCR api:login:count

# Sorted Set 排行榜
ZADD leaderboard 98.5 user:1001
ZREVRANGE leaderboard 0 9 WITHSCORES
~~~

注意：KEYS * 在大 keyspace 中可能阻塞 Redis，不要在生产环境随意执行。排查时优先使用 SCAN 分批迭代，并控制执行频率。

## 3. 过期时间与内存淘汰不是一回事

- TTL 过期：key 到达过期时间后变为不可用，Redis 通过主动和惰性等机制清理。
- 内存淘汰：达到 maxmemory 后，Redis 根据配置策略选择淘汰 key。
- 持久化：RDB / AOF 用于恢复数据，不等于缓存 TTL 或副本高可用。

常见淘汰策略包括 allkeys-lru、allkeys-lfu、volatile-lru、volatile-ttl 和 noeviction。具体行为以部署版本和配置为准。

~~~bash
redis-cli INFO memory
redis-cli INFO stats
redis-cli CONFIG GET maxmemory
redis-cli CONFIG GET maxmemory-policy
~~~

部分托管环境会限制 CONFIG 命令，运维账号也可能没有读取配置的权限。

## 4. 连接与延迟问题排查

~~~bash
redis-cli -h <host> -p <port> PING
redis-cli INFO clients
redis-cli INFO commandstats
redis-cli SLOWLOG GET 20
~~~

排查方向：
1. 网络：DNS、路由、防火墙、安全组、TLS 和认证。
2. 连接：客户端连接池上限、空闲连接回收、连接泄漏。
3. 服务端：CPU、内存、慢命令、阻塞客户端和网络带宽。
4. 命令：是否存在大范围扫描、大 key 操作或高复杂度命令。
5. 应用：超时配置是否合理，是否对失败请求进行无上限重试。

不要仅凭单次 PING 延迟判断 Redis 性能，应结合业务链路、连接池等待和慢日志。

## 5. 慢命令与大 key

常见风险包括大型 List / Hash / Set 的一次性全量读取、大范围扫描、高峰期复杂 Lua 脚本，以及大对象频繁序列化和传输。

SLOWLOG 可以查看 Redis 记录的慢命令，但不包含客户端网络等待和应用排队时间。大 key 检查可评估 redis-cli --bigkeys；它会遍历 keyspace，应先评估负载。

删除大 key 时可评估 UNLINK，将内存释放工作放到后台线程；仍需结合版本、数据结构和资源情况评估。

## 6. 命中率与回源压力

~~~bash
redis-cli INFO stats
~~~

常见字段：
- keyspace_hits
- keyspace_misses
- evicted_keys
- expired_keys
- rejected_connections

粗略命中率 = hits / (hits + misses)。应明确统计窗口，并注意不同业务 key 的访问量差异。命中率降低时，同时观察数据库 QPS、接口延迟和缓存错误率。

## 7. 生产故障场景

### Redis 内存接近上限

表现可能包括淘汰次数增加、写入失败或命中率下降。查看 used_memory、maxmemory、evicted_keys；检查 TTL 缺失、key 数量增长、大 key 和业务流量变化。不要未经评估直接清空全库。

### 应用连接数突然升高

可能是连接池配置变化、连接未归还、请求量突增或客户端重连风暴。对比 connected_clients、rejected_connections、应用实例数和连接池上限，检查故障后是否所有实例同时重连。

### Redis 正常但接口变慢

可能是应用线程池排队、网络 RTT、序列化开销、数据库慢查询或下游依赖。通过 Trace 或请求日志拆分缓存调用、应用排队和其他依赖耗时。

## 8. 安全与运维注意事项

- 不要将 Redis 暴露到公网。
- 使用 ACL / 最小权限和强认证，按环境隔离。
- 按安全要求启用 TLS。
- 不在日志或命令历史中泄露密码、Token。
- 对 FLUSHALL、FLUSHDB、CONFIG、DEBUG 等高风险操作实施审批和审计。
- 备份恢复演练应验证恢复时间和数据完整性。

## 参考资料

- Redis 文档：https://redis.io/docs/latest/
- Redis 命令参考：https://redis.io/docs/latest/commands/
- Redis 安全：https://redis.io/docs/latest/operate/oss_and_stack/management/security/
