# Kubernetes 健康探针：Startup、Liveness 与 Readiness

## 1. 为什么容器需要健康探针

容器进程处于 Running，并不代表应用已经能够正常对外服务。例如：

- JVM 进程已启动，但还在加载类、建立连接池。
- Web 服务进程存在，但依赖初始化尚未完成。
- 应用仍然运行，但内部线程死锁，已经无法正常处理请求。
- 实例正在退出或暂时过载，不适合继续接收新流量。

Kubernetes 通过探针（Probe）判断容器是否启动、是否应该重启，以及是否应该接收 Service 流量。

## 2. 三种探针的职责

| 探针 | 核心问题 | 失败后的主要动作 |
|---|---|---|
| Startup | 应用是否完成启动？ | 未成功前不执行 liveness/readiness；失败达到阈值后重启容器 |
| Liveness | 应用是否仍然存活、是否需要重启？ | 达到失败阈值后重启容器 |
| Readiness | 应用现在是否适合接收流量？ | 从就绪端点摘除，不因该探针失败而重启容器 |

记忆方法：

- Startup：启动完成了吗？
- Liveness：还活着吗？
- Readiness：现在能接客吗？

## 3. 探针支持的检查方式

### 3.1 HTTP GET

```yaml
readinessProbe:
  httpGet:
    path: /health/ready
    port: 8080
  periodSeconds: 5
  timeoutSeconds: 2
  failureThreshold: 3
```

Kubelet 对容器 IP 发起 HTTP 请求。通常 200–399 状态码视为成功。应使用应用专门提供的健康检查端点。

### 3.2 TCP Socket

```yaml
livenessProbe:
  tcpSocket:
    port: 8080
  initialDelaySeconds: 15
  periodSeconds: 10
```

检查指定端口能否建立 TCP 连接。它只能说明端口可连接，不能证明业务逻辑正常。

### 3.3 Exec 命令

```yaml
readinessProbe:
  exec:
    command:
      - sh
      - -c
      - "test -f /tmp/ready"
  periodSeconds: 5
```

在容器内执行命令，根据退出码判断成功或失败。命令需要足够轻量，避免探针本身造成资源压力。

## 4. 一份包含三种探针的示例

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: demo-api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: demo-api
  template:
    metadata:
      labels:
        app: demo-api
    spec:
      containers:
        - name: api
          image: example/demo-api:1.0
          ports:
            - containerPort: 8080
          startupProbe:
            httpGet:
              path: /health/startup
              port: 8080
            periodSeconds: 5
            failureThreshold: 30
          livenessProbe:
            httpGet:
              path: /health/live
              port: 8080
            periodSeconds: 10
            timeoutSeconds: 2
            failureThreshold: 3
          readinessProbe:
            httpGet:
              path: /health/ready
              port: 8080
            periodSeconds: 5
            timeoutSeconds: 2
            failureThreshold: 2
```

这里 Startup 最多允许约 150 秒的探测失败窗口（具体还受探测调度和超时影响）。Startup 成功后，Liveness 和 Readiness 才开始工作。

三个端点是示例，必须由应用实际实现。不要直接复制到生产环境而不验证应用的健康检查语义。

## 5. 关键参数解释

| 参数 | 含义 |
|---|---|
| initialDelaySeconds | 容器启动后等待多久开始探测（Startup Probe 配置后，相关启动延迟行为需结合探针机制理解） |
| periodSeconds | 探测间隔 |
| timeoutSeconds | 单次探测超时时间 |
| successThreshold | 连续成功多少次才视为成功；Liveness 和 Startup 通常必须为 1 |
| failureThreshold | 连续失败多少次才视为失败 |

探针配置不是越频繁越好。过短的周期和过低的失败阈值可能在瞬时抖动时导致误摘流或重启风暴。

## 6. 常见故障现象与排查

### 6.1 Pod 反复重启

检查：

```bash
kubectl describe pod <pod-name> -n <namespace>
kubectl logs <pod-name> -n <namespace> --previous
kubectl get pod <pod-name> -n <namespace> -w
```

重点看 Events 中是否出现 Liveness probe failed、Startup probe failed，以及上一次容器日志中的启动错误。

### 6.2 Pod Running 但 Service 没有流量

检查：

```bash
kubectl get pod -n <namespace>
kubectl describe pod <pod-name> -n <namespace>
kubectl get endpointslice -n <namespace>
```

Pod 可能尚未 Ready，或 Service selector 与 Pod labels 不匹配。Readiness 失败通常会使 Pod 不再作为正常流量目标。

### 6.3 应用启动慢导致误重启

优先考虑合理配置 Startup Probe，让启动过程有足够时间；不要简单地无限增大 Liveness 的 initialDelaySeconds 来掩盖启动问题。

### 6.4 探针成功但业务仍然不可用

探针端点可能只检查进程或 HTTP Server，没有覆盖关键依赖。需要明确健康检查的边界：

- Liveness 通常只检查进程自身是否需要重启。
- Readiness 可检查实例是否能够处理请求，但应避免把短暂的下游故障传播成全体实例同时不 Ready。
- 不建议让 Liveness 依赖数据库、缓存等远程服务，否则下游短暂故障可能触发所有 Pod 重启。

## 7. 运维设计原则

1. Liveness 检查应用自身是否陷入无法恢复的状态，不要把所有依赖都塞进去。
2. Readiness 判断实例能否接收请求，失败应优先摘流而非重启。
3. Startup 保护慢启动应用，启动成功后再启用其他探针。
4. 健康检查接口要轻量、稳定、可预测。
5. 为探针设置合理超时和失败阈值，结合真实启动耗时和流量特征验证。
6. 通过 Pod Events、容器日志、EndpointSlice 和应用指标交叉定位。

## 8. 小结

Startup、Liveness、Readiness 解决的是三个不同问题。配置错误会导致两类典型事故：应用没准备好就接流量，或应用只是暂时异常却被反复重启。设计探针时应先明确每个端点的语义，再设置周期、超时和失败阈值。

## 参考资料

- [Kubernetes：Configure Liveness, Readiness and Startup Probes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/)
- [Kubernetes：Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
