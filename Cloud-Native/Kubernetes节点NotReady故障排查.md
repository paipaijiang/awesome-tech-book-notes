# Kubernetes 节点 NotReady 故障排查

## 影响判断
节点 NotReady 会影响新 Pod 调度和已有 Pod 稳定性。先确认影响节点、工作负载分布和是否存在多节点同时异常。

## 检查命令
```bash
kubectl get nodes -o wide
kubectl describe node <node>
kubectl get events -A --sort-by=.lastTimestamp
```
在节点侧检查 kubelet、容器运行时、磁盘、内存、网络和证书状态。

## 常见原因
kubelet 心跳异常、磁盘压力、内存压力、容器运行时故障、CNI 网络问题、证书过期或节点时间漂移。

## 处理步骤
1. 查看 Node Conditions 和最近事件。
2. 检查 kubelet 与 runtime 服务状态。
3. 检查磁盘 inode、空间和系统负载。
4. 验证 API Server 连通性、DNS 和 CNI。
5. 评估是否需要 cordon/drain，并遵守 PDB。

## 验收
节点恢复 Ready，Pod 调度正常，业务指标稳定；记录根因和避免再次发生的容量/监控措施。