# Kubernetes Pod 驱逐与节点压力治理

## 驱逐原因
节点内存压力、磁盘空间不足、inode 耗尽和临时存储超限，都可能触发 Pod eviction。被驱逐不一定意味着应用自身发生崩溃。

## 诊断
查看 Pod reason/message、Node Conditions、kubelet 日志、资源 requests/limits 和节点实际使用。区分容器 OOMKilled 与 kubelet eviction。

## 资源配置
requests 影响调度和 QoS；limits 限制容器资源使用。临时存储也应设置合理 requests/limits，避免日志和临时文件无限增长。

## 治理
清理无用镜像和日志、扩容节点、调整工作负载资源声明、限制临时文件、优化驱逐阈值前先评估风险。

## 注意
不要仅通过调低 requests 来解决调度问题；这可能让节点过度承载。变更驱逐参数需评估系统组件和业务 Pod 的保护优先级。

## 验收
压力演练时节点保持可管理，关键 Pod 优先得到保障，驱逐事件和磁盘/内存趋势可观测。