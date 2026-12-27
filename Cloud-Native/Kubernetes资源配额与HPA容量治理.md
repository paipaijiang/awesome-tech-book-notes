# Kubernetes 资源配额与 HPA 容量治理

## 1. requests 与 limits

- \`requests\` 参与调度决策，表示容器申请的资源。
- \`limits\` 限制容器可使用的资源上限。
- CPU limit 通常通过节流实现；内存 limit 超出可能触发 OOM Kill。

requests 不是实际使用量，limits 也不代表节点一定有足够资源。requests 过低可能导致调度过度承诺或 HPA 利用率失真；过高则可能造成资源碎片和 Pod Pending。

## 2. ResourceQuota 与 LimitRange

ResourceQuota 限制命名空间整体 CPU、内存、Pod 数等资源；LimitRange 为容器设置默认 requests/limits 或允许范围。配额过紧会导致 Pod 创建失败，上线前应核对工作负载、峰值和扩容需求。

\`\`\`bash
kubectl describe resourcequota -n <namespace>
kubectl describe limitrange -n <namespace>
kubectl describe pod <pod> -n <namespace>
\`\`\`

## 3. HPA 工作方式

HPA 根据 CPU、内存或自定义指标调整 Deployment/StatefulSet 副本数。CPU 利用率通常相对于 requests 计算，因此 requests 设置不合理会影响扩缩容行为。

\`\`\`bash
kubectl get hpa -n <namespace>
kubectl describe hpa <hpa-name> -n <namespace>
kubectl get deployment <deployment-name> -n <namespace>
kubectl top pods -n <namespace>
kubectl top nodes
\`\`\`

\`kubectl top\` 依赖 Metrics API 可用；指标缺失时不能仅凭该命令判断负载为零。

## 4. 常见扩容失败

| 现象 | 可能原因 | 检查方向 |
|---|---|---|
| HPA 显示 unknown | 指标 API/适配器异常 | HPA Conditions、metrics API |
| 副本数不增长 | 达到 maxReplicas 或指标未达阈值 | HPA 配置与指标 |
| Pod Pending | 节点资源不足、配额或亲和性限制 | Pod Events、节点余量 |
| 扩容后仍然超时 | 下游容量不足或应用限流 | 数据库、缓存、线程池 |
| Pod 频繁重启 | OOM、探针失败或启动时间过长 | describe、容器日志 |

HPA 只调整副本数，不会自动增加集群节点资源，也不会解决下游容量不足。

## 5. 排障顺序

1. \`describe hpa\` 查看 Conditions 和 Events。
2. 检查 metrics-server 或自定义指标适配器。
3. 检查 requests/limits 与实际资源曲线。
4. 查看 Pending Pod 调度事件和节点余量。
5. 检查启动耗时、探针和应用并发限制。
6. 核对数据库、缓存和消息队列能否承受新增副本。

## 6. 容量治理

容量规划应同时评估峰值流量、单 Pod 处理能力、资源 requests、启动时间、扩缩容冷却行为、节点余量和下游限额。变更前记录基线，分批调整并观察 CPU throttling、OOM、P95/P99 和错误率。

不要只通过提高 maxReplicas 解决容量问题；应验证每增加一个副本对下游连接数、缓存命中和消息消费速率的影响。
