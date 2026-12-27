# Kubernetes 节点 NotReady 与 Pod 驱逐排障

## 区分问题
Node NotReady 表示控制面无法确认节点正常；Pod Evicted 可能由节点压力、资源限制或维护操作触发。两者可能相关，但不能直接等同。

## 采集证据
```bash
kubectl get nodes -o wide
kubectl describe node <node-name>
kubectl get pods -A -o wide
kubectl get events -A --sort-by=.lastTimestamp
```
关注 Ready、MemoryPressure、DiskPressure、PIDPressure、心跳和最近事件。

## 节点侧检查
在授权范围内检查 kubelet、容器运行时、磁盘空间、inode、内存、网络和系统时间。节点无法访问时，结合虚拟化或云平台事件判断底层故障。

## 常见驱逐原因
内存不足、镜像或容器日志占满磁盘、临时存储超限、管理员 drain、节点失联后的故障处理。

## 恢复流程
先恢复节点和 kubelet，再观察 Ready 与 Pod 重建情况。不要在节点未恢复时反复删除 Pod；强制删除前确认实际进程状态，避免重复运行任务。

## 预防
配置 requests/limits，监控节点磁盘与 inode，合理设置 eviction 阈值，定期清理无用镜像和日志，并演练 drain 与恢复。