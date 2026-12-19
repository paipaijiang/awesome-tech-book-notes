# Kubernetes 滚动发布与回滚排障

Deployment 滚动更新可以逐步替换 Pod，降低一次性中断风险，但并不自动保证发布安全。发布过程还受 readiness、资源容量、调度、镜像拉取、应用启动和服务依赖影响。

## 1. 查看发布状态

```bash
kubectl rollout status deployment/<name> -n <namespace>
kubectl rollout history deployment/<name> -n <namespace>
kubectl get deployment <name> -n <namespace> -o wide
kubectl get pods -n <namespace> -l app=<label> -o wide
```

如果 rollout 卡住，不要立即回滚。先确认卡在哪个环节：新 Pod 未调度、镜像拉取失败、容器启动失败、Readiness 未通过，还是旧 Pod 无法退出。

## 2. 检查 Deployment 策略

关键字段：

- `strategy.type: RollingUpdate`
- `maxSurge`：更新期间允许额外创建的 Pod 数量或比例。
- `maxUnavailable`：更新期间允许不可用的 Pod 数量或比例。
- `minReadySeconds`：Pod Ready 后至少稳定多久才认为可用。
- `progressDeadlineSeconds`：Deployment 进度超时阈值。

`maxSurge` 和 `maxUnavailable` 需要结合副本数、节点资源、PDB 和业务容量设计。小副本服务尤其要验证取整后的实际行为。

## 3. 典型卡点

| 现象 | 检查方向 |
|---|---|
| Pending | requests、节点资源、污点容忍、亲和性、PVC |
| ImagePullBackOff | 镜像名/tag、仓库认证、网络和镜像仓库可用性 |
| CrashLoopBackOff | 容器日志、启动参数、配置、依赖和探针 |
| Pod Running 但 NotReady | readinessProbe、依赖健康、启动预热 |
| 旧 Pod 长时间 Terminating | preStop、优雅退出、finalizer、节点状态 |
| ProgressDeadlineExceeded | 查看 ReplicaSet、Pod 事件和容器状态，定位发布停滞原因 |

## 4. 逐层采集证据

```bash
kubectl describe deployment <name> -n <namespace>
kubectl get rs -n <namespace> -l app=<label>
kubectl describe pod <pod> -n <namespace>
kubectl logs <pod> -n <namespace> --all-containers --tail=200
kubectl logs <pod> -n <namespace> --previous --all-containers --tail=200
kubectl get events -n <namespace> --sort-by=.lastTimestamp
```

注意 `--previous` 仅在容器存在上一个实例日志时有用。日志和事件可能包含敏感信息，分享前先脱敏。

## 5. 探针与发布的关系

- Startup Probe 用于给慢启动应用足够启动时间；成功前，Liveness 和 Readiness 探针不会按常规方式执行。
- Liveness 失败会触发容器重启，适合检测无法自恢复的进程状态。
- Readiness 失败会让 Pod 暂时不接收 Service 流量，不会因此自动重启容器。

探针端点应反映对应语义。把依赖数据库的瞬时故障全部写进 Liveness，可能导致依赖故障时整个应用反复重启。

## 6. 回滚前的判断

回滚命令：

```bash
kubectl rollout undo deployment/<name> -n <namespace>
kubectl rollout status deployment/<name> -n <namespace>
```

执行前确认：
- 是否有明确发布变更记录和上一个稳定版本；
- 数据库 schema、消息格式或持久化数据是否向前兼容；
- 回滚镜像是否仍可拉取；
- 当前故障是否由配置或外部依赖引起，回滚应用是否有效；
- 回滚是否需要业务审批、流量切换或维护窗口。

应用回滚不一定能回滚数据库迁移或已经产生的数据副作用。

## 7. 发布成功不等于业务成功

发布完成后至少验证：
- Deployment 可用副本数和 Pod Ready；
- Service EndpointSlice 是否包含预期后端；
- 业务健康检查、关键 API 和合成探测；
- 错误率、延迟、吞吐、资源使用；
- 关键下游依赖；
- 日志是否出现新的异常模式。

建议设置发布观察窗口，必要时采用金丝雀或分批发布，而不是只看 rollout status。

## 8. 发布排障记录模板

- 变更单/版本：
- 命名空间与 Deployment：
- 发布开始时间：
- 发布策略：
- 新旧 ReplicaSet：
- Pod 状态与事件：
- 容器日志：
- Readiness/Liveness 结果：
- Service 后端：
- 业务指标变化：
- 回滚决策与结果：
- 最终根因及预防措施：

## 9. 注意事项

本文命令针对 Kubernetes Deployment。StatefulSet、DaemonSet、Operator 管理的工作负载有不同发布语义。执行回滚或修改副本数前，确认资源是否由 Helm、GitOps 或其他控制器管理，避免直接修改被自动覆盖。
