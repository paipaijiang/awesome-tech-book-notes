# Architecture 系统架构

记录分布式系统、系统设计、架构模式、容量规划和高可用实践。

## 已有文章

- [负载均衡、高可用与故障隔离入门](./负载均衡高可用与故障隔离入门.md)：流量分配、健康检查、超时重试、熔断和隔离。
- [缓存设计与一致性策略实战](./缓存设计与一致性策略实战.md)：Cache Aside、缓存一致性、穿透/击穿/雪崩和排障。
- [消息队列投递语义与幂等消费](./消息队列投递语义与幂等消费.md)：至少一次投递、ACK、去重、重试、死信队列和顺序性。

- [分布式事务与最终一致性排障](./分布式事务与最终一致性排障.md)：Outbox、Saga、TCC、幂等、补偿和故障证据。

## 后续学习方向

- 服务发现与注册中心
- 消息队列、至少一次投递与幂等消费
- 分布式事务与最终一致性
- 容量评估、弹性伸缩和故障演练


## 补充专题
- [分布式锁选型与故障边界](./分布式锁选型与故障边界.md)：数据库、Redis、协调服务的选型，以及 TTL、误释放和 fencing token 风险。

## 本目录文章索引（15 篇）

- [事件驱动架构中的最终一致性](Architecture/%E4%BA%8B%E4%BB%B6%E9%A9%B1%E5%8A%A8%E6%9E%B6%E6%9E%84%E4%B8%AD%E7%9A%84%E6%9C%80%E7%BB%88%E4%B8%80%E8%87%B4%E6%80%A7.md)
- [分布式事务Saga与补偿机制实战](Architecture/%E5%88%86%E5%B8%83%E5%BC%8F%E4%BA%8B%E5%8A%A1Saga%E4%B8%8E%E8%A1%A5%E5%81%BF%E6%9C%BA%E5%88%B6%E5%AE%9E%E6%88%98.md)
- [分布式事务与最终一致性排障](Architecture/%E5%88%86%E5%B8%83%E5%BC%8F%E4%BA%8B%E5%8A%A1%E4%B8%8E%E6%9C%80%E7%BB%88%E4%B8%80%E8%87%B4%E6%80%A7%E6%8E%92%E9%9A%9C.md)
- [分布式配置变更与灰度生效机制](Architecture/%E5%88%86%E5%B8%83%E5%BC%8F%E9%85%8D%E7%BD%AE%E5%8F%98%E6%9B%B4%E4%B8%8E%E7%81%B0%E5%BA%A6%E7%94%9F%E6%95%88%E6%9C%BA%E5%88%B6.md)
- [分布式锁选型与故障边界](Architecture/%E5%88%86%E5%B8%83%E5%BC%8F%E9%94%81%E9%80%89%E5%9E%8B%E4%B8%8E%E6%95%85%E9%9A%9C%E8%BE%B9%E7%95%8C.md)
- [幂等性设计与重复请求治理](Architecture/%E5%B9%82%E7%AD%89%E6%80%A7%E8%AE%BE%E8%AE%A1%E4%B8%8E%E9%87%8D%E5%A4%8D%E8%AF%B7%E6%B1%82%E6%B2%BB%E7%90%86.md)
- [幂等键设计与重复请求治理](Architecture/%E5%B9%82%E7%AD%89%E9%94%AE%E8%AE%BE%E8%AE%A1%E4%B8%8E%E9%87%8D%E5%A4%8D%E8%AF%B7%E6%B1%82%E6%B2%BB%E7%90%86.md)
- [数据库连接池容量估算与耗尽排查](Architecture/%E6%95%B0%E6%8D%AE%E5%BA%93%E8%BF%9E%E6%8E%A5%E6%B1%A0%E5%AE%B9%E9%87%8F%E4%BC%B0%E7%AE%97%E4%B8%8E%E8%80%97%E5%B0%BD%E6%8E%92%E6%9F%A5.md)
- [服务熔断降级与舱壁隔离实战](Architecture/%E6%9C%8D%E5%8A%A1%E7%86%94%E6%96%AD%E9%99%8D%E7%BA%A7%E4%B8%8E%E8%88%B1%E5%A3%81%E9%9A%94%E7%A6%BB%E5%AE%9E%E6%88%98.md)
- [服务降级与熔断恢复状态机](Architecture/%E6%9C%8D%E5%8A%A1%E9%99%8D%E7%BA%A7%E4%B8%8E%E7%86%94%E6%96%AD%E6%81%A2%E5%A4%8D%E7%8A%B6%E6%80%81%E6%9C%BA.md)
- [消息队列投递语义与幂等消费](Architecture/%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97%E6%8A%95%E9%80%92%E8%AF%AD%E4%B9%89%E4%B8%8E%E5%B9%82%E7%AD%89%E6%B6%88%E8%B4%B9.md)
- [缓存一致性与Cache-Aside模式](Architecture/%E7%BC%93%E5%AD%98%E4%B8%80%E8%87%B4%E6%80%A7%E4%B8%8ECache-Aside%E6%A8%A1%E5%BC%8F.md)
- [缓存设计与一致性策略实战](Architecture/%E7%BC%93%E5%AD%98%E8%AE%BE%E8%AE%A1%E4%B8%8E%E4%B8%80%E8%87%B4%E6%80%A7%E7%AD%96%E7%95%A5%E5%AE%9E%E6%88%98.md)
- [读写分离复制延迟与一致性问题](Architecture/%E8%AF%BB%E5%86%99%E5%88%86%E7%A6%BB%E5%A4%8D%E5%88%B6%E5%BB%B6%E8%BF%9F%E4%B8%8E%E4%B8%80%E8%87%B4%E6%80%A7%E9%97%AE%E9%A2%98.md)
- [负载均衡高可用与故障隔离入门](Architecture/%E8%B4%9F%E8%BD%BD%E5%9D%87%E8%A1%A1%E9%AB%98%E5%8F%AF%E7%94%A8%E4%B8%8E%E6%95%85%E9%9A%9C%E9%9A%94%E7%A6%BB%E5%85%A5%E9%97%A8.md)
