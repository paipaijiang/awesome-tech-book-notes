# Kubernetes 资源配额与 HPA 容量治理

## requests 与 limits
requests 参与调度决策，表示容器申请的资源；limits 限制容器可使用的资源上限。CPU limit 通常通过节流实现，内存 limit 超出可能触发 OOM Kill。requests 不是实际使用量，limits 也不代表节点一定有足够资源。

## ResourceQuota 与 LimitRange
ResourceQuota 限制命名空间整体 CPU、内存、Pod 数等资源；LimitRange 为容器设置默认 requests/limits 或允许范围。配额过紧会导致 Pod 创建失败，上线前应核对工作负载、峰值和扩容需求。

## HPA 工作方式
HPA 根据 CPU、内存或自定义指标调整 Deployment/StatefulSet 副本数。CPU 利用率通常相对于 requests 计算，因此 requests 设置不合理会影响扩缩容行为。

## 常见扩容失败
指标 API 不可用；requests 设置不合理；节点资源不足导致 Pod Pending；副本数达到 min/max；启动时间长；readiness 探针不通过。HPA 只调整副本数，不会自动增加集群节点资源，也不会解决下游容量不足。

## 排障顺序
1. describe hpa 查看 Conditions 和 Events。
2. 检查 metrics-server 或自定义指标适配器。
3. 检查 requests/limits 与实际资源曲线。
4. 查看 Pending Pod 调度事件和节点余量。
5. 检查启动耗时、探针和应用并发限制。
6. 核对数据库、缓存和消息队列能否承受新增副本。

容量规划应同时评估峰值流量、单 Pod 处理能力、资源 requests、启动时间、扩缩容冷却行为、节点余量和下游限额。变更前记录基线，分批调整并观察节流、OOM、P95/P99 和错误率。