# Backend 后端工程

记录 Python、FastAPI、Java、Redis、数据库与接口工程实践。

## 已有文章

- [FastAPI 接口工程实践：参数校验、错误处理与幂等性](./FastAPI接口工程实践：参数校验错误处理与幂等性.md)：接口契约、状态码、幂等和事务。
- [Redis 缓存实践与常见故障排查](./Redis缓存实践与常见故障排查.md)：数据结构、TTL、内存淘汰、慢命令和连接问题。
- [SQL索引与执行计划排查](./SQL索引与执行计划排查.md)：索引设计、执行计划、慢 SQL 证据收集和变更风险。

- [异步任务与连接池容量治理](./异步任务与连接池容量治理.md)：Little's Law、连接池容量、任务队列背压和超时治理。

## 后续学习方向

- Python 工程基础、虚拟环境、依赖锁定与日志
- FastAPI 鉴权、后台任务和异步接口
- SQL 索引、执行计划与事务隔离
- Redis 高可用、持久化和缓存治理
- API 测试、性能测试与服务可观测性


## 补充专题
- [Python 配置、日志与依赖管理工程实践](./Python配置日志与依赖管理工程实践.md)：配置优先级、日志脱敏、依赖隔离、异常和测试。


## 新增工程专题
- [SQL 事务隔离级别与并发异常](./SQL事务隔离级别与并发异常实战.md)
- [REST API 分页与游标设计](./REST_API分页游标与大数据量接口设计.md)
- [Redis 缓存穿透、击穿与雪崩治理](./Redis缓存穿透击穿雪崩治理.md)
- [消息消费重试与死信队列](./消息消费失败重试死信队列与顺序性.md)
- [异步任务与连接池容量治理](./异步任务与连接池容量治理.md)
- [数据库慢查询治理与 SQL 回归验证](./数据库慢查询治理与SQL回归验证.md)

## 本目录文章索引（15 篇）

- [FastAPI接口工程实践：参数校验错误处理与幂等性](Backend/FastAPI%E6%8E%A5%E5%8F%A3%E5%B7%A5%E7%A8%8B%E5%AE%9E%E8%B7%B5%EF%BC%9A%E5%8F%82%E6%95%B0%E6%A0%A1%E9%AA%8C%E9%94%99%E8%AF%AF%E5%A4%84%E7%90%86%E4%B8%8E%E5%B9%82%E7%AD%89%E6%80%A7.md)
- [Python配置日志与依赖管理工程实践](Backend/Python%E9%85%8D%E7%BD%AE%E6%97%A5%E5%BF%97%E4%B8%8E%E4%BE%9D%E8%B5%96%E7%AE%A1%E7%90%86%E5%B7%A5%E7%A8%8B%E5%AE%9E%E8%B7%B5.md)
- [REST_API分页游标与大数据量接口设计](Backend/REST_API%E5%88%86%E9%A1%B5%E6%B8%B8%E6%A0%87%E4%B8%8E%E5%A4%A7%E6%95%B0%E6%8D%AE%E9%87%8F%E6%8E%A5%E5%8F%A3%E8%AE%BE%E8%AE%A1.md)
- [Redis缓存实践与常见故障排查](Backend/Redis%E7%BC%93%E5%AD%98%E5%AE%9E%E8%B7%B5%E4%B8%8E%E5%B8%B8%E8%A7%81%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5.md)
- [Redis缓存穿透击穿雪崩治理](Backend/Redis%E7%BC%93%E5%AD%98%E7%A9%BF%E9%80%8F%E5%87%BB%E7%A9%BF%E9%9B%AA%E5%B4%A9%E6%B2%BB%E7%90%86.md)
- [SQL事务隔离级别与并发异常实战](Backend/SQL%E4%BA%8B%E5%8A%A1%E9%9A%94%E7%A6%BB%E7%BA%A7%E5%88%AB%E4%B8%8E%E5%B9%B6%E5%8F%91%E5%BC%82%E5%B8%B8%E5%AE%9E%E6%88%98.md)
- [SQL索引与执行计划排查](Backend/SQL%E7%B4%A2%E5%BC%95%E4%B8%8E%E6%89%A7%E8%A1%8C%E8%AE%A1%E5%88%92%E6%8E%92%E6%9F%A5.md)
- [异步任务与连接池容量治理](Backend/%E5%BC%82%E6%AD%A5%E4%BB%BB%E5%8A%A1%E4%B8%8E%E8%BF%9E%E6%8E%A5%E6%B1%A0%E5%AE%B9%E9%87%8F%E6%B2%BB%E7%90%86.md)
- [数据库Schema变更与应用兼容发布](Backend/%E6%95%B0%E6%8D%AE%E5%BA%93Schema%E5%8F%98%E6%9B%B4%E4%B8%8E%E5%BA%94%E7%94%A8%E5%85%BC%E5%AE%B9%E5%8F%91%E5%B8%83.md)
- [数据库主从延迟与读写一致性策略](Backend/%E6%95%B0%E6%8D%AE%E5%BA%93%E4%B8%BB%E4%BB%8E%E5%BB%B6%E8%BF%9F%E4%B8%8E%E8%AF%BB%E5%86%99%E4%B8%80%E8%87%B4%E6%80%A7%E7%AD%96%E7%95%A5.md)
- [数据库慢查询治理与SQL回归验证](Backend/%E6%95%B0%E6%8D%AE%E5%BA%93%E6%85%A2%E6%9F%A5%E8%AF%A2%E6%B2%BB%E7%90%86%E4%B8%8ESQL%E5%9B%9E%E5%BD%92%E9%AA%8C%E8%AF%81.md)
- [数据库死锁诊断与事务缩短实践](Backend/%E6%95%B0%E6%8D%AE%E5%BA%93%E6%AD%BB%E9%94%81%E8%AF%8A%E6%96%AD%E4%B8%8E%E4%BA%8B%E5%8A%A1%E7%BC%A9%E7%9F%AD%E5%AE%9E%E8%B7%B5.md)
- [数据库连接池耗尽与慢事务排查](Backend/%E6%95%B0%E6%8D%AE%E5%BA%93%E8%BF%9E%E6%8E%A5%E6%B1%A0%E8%80%97%E5%B0%BD%E4%B8%8E%E6%85%A2%E4%BA%8B%E5%8A%A1%E6%8E%92%E6%9F%A5.md)
- [消息消费失败重试死信队列与顺序性](Backend/%E6%B6%88%E6%81%AF%E6%B6%88%E8%B4%B9%E5%A4%B1%E8%B4%A5%E9%87%8D%E8%AF%95%E6%AD%BB%E4%BF%A1%E9%98%9F%E5%88%97%E4%B8%8E%E9%A1%BA%E5%BA%8F%E6%80%A7.md)
- [消息队列消费积压容量估算与扩容](Backend/%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97%E6%B6%88%E8%B4%B9%E7%A7%AF%E5%8E%8B%E5%AE%B9%E9%87%8F%E4%BC%B0%E7%AE%97%E4%B8%8E%E6%89%A9%E5%AE%B9.md)
