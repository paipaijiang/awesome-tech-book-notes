# Kubernetes 调度机制入门：从 Pending 到节点分配

## 1. Scheduler 负责什么

Kubernetes Scheduler 的主要职责是为尚未绑定节点的 Pod 选择合适的 Node。它负责调度决策，不负责真正启动容器；容器运行由节点上的 kubelet 和容器运行时等组件完成。

Pod 处于 Pending 不一定是镜像拉取失败。若 Pod 尚未被调度，可能是没有可满足约束的节点。

## 2. 调度过程的基本阶段

可以把调度过程概括为：

1. **发现待调度 Pod**：Scheduler 观察 API Server 中尚未绑定节点的 Pod。
2. **过滤（Filter）**：排除不满足资源、污点容忍、节点选择器、亲和性等条件的节点。
3. **打分（Score）**：对通过过滤的候选节点评分。
4. **选择节点**：选择评分较高的节点。
5. **绑定（Bind）**：将 Pod 与选定节点建立绑定关系。

实际调度还涉及队列、插件扩展点、抢占和调度周期等机制。不同 Kubernetes 版本及 Scheduler 配置可能影响细节。

## 3. 常见调度约束

### 3.1 requests 和 limits

容器资源请求和限制示例：

```yaml
resources:
  requests:
    cpu: "500m"
    memory: "512Mi"
  limits:
    cpu: "2"
    memory: "2Gi"
```

- requests 是调度器进行资源可分配判断的重要依据。
- limits 是容器运行时资源限制的重要配置。
- CPU 的 500m 表示 0.5 个 CPU。
- requests 不是实际使用量，也不代表节点必须预留一块物理 CPU 给容器。

如果集群节点可分配资源不足，Pod 可能因为 Insufficient cpu 或 Insufficient memory 无法调度。

### 3.2 nodeSelector 和 Node Affinity

```yaml
spec:
  nodeSelector:
    workload: general
```

nodeSelector 要求节点具备指定标签。Node Affinity 提供更丰富的硬性或偏好性规则。

先查看节点标签：

```bash
kubectl get nodes --show-labels
```

### 3.3 Taints 和 Tolerations

节点可以通过 Taint 表达不希望普通 Pod 被调度到该节点。Pod 需要配置匹配的 Toleration 才能容忍对应污点。

```bash
kubectl describe node <node-name>
```

注意：Toleration 只表示 Pod 可以容忍污点，不等于 Pod 一定会被调度到该节点。

## 4. Pending Pod 怎么排查

第一步查看 Pod：

```bash
kubectl get pod <pod-name> -n <namespace> -o wide
kubectl describe pod <pod-name> -n <namespace>
```

重点看 Events 中的调度失败信息，例如：

- `0/5 nodes are available: Insufficient cpu`
- `node(s) had taint ... that the pod didn't tolerate`
- `node(s) didn't match Pod's node affinity/selector`
- `pod has unbound immediate PersistentVolumeClaims`

这些提示分别指向资源不足、污点不匹配、节点标签约束不满足和存储卷绑定问题。

第二步查看节点资源：

```bash
kubectl describe nodes
kubectl top nodes
kubectl top pods -A
```

`kubectl top` 需要 Metrics Server 或兼容的资源指标 API。注意它显示的是实际使用情况，不等于调度器使用的 requests 账本。

第三步检查 PVC：

```bash
kubectl get pvc -n <namespace>
kubectl describe pvc <pvc-name> -n <namespace>
kubectl get pv
```

若 PVC 未绑定，需检查 StorageClass、动态供应器、访问模式、容量和拓扑约束。

## 5. requests 配置为什么重要

假设一个节点可分配 CPU 为 4 核，已经调度的 Pod requests 合计为 3.7 核。即使当前实际 CPU 使用率只有 20%，新的 Pod 若请求 500m，也可能因可分配 requests 不足而无法调度。

因此需要区分：

- **实际使用量**：当前容器真实消耗的 CPU / 内存。
- **资源请求量**：调度时用于资源放置判断的声明。
- **资源限制量**：运行时对容器资源使用施加的上限。

不要仅根据 `kubectl top` 的低使用率就断定节点还有足够调度容量。

## 6. 常见误区

1. Pod Pending 就认定镜像拉取失败：先看 Events 判断是否已分配节点。
2. 加了 Toleration 就认为一定能上目标节点：还要满足资源、亲和性等其他条件。
3. requests 设置得越小越好：过小会导致节点超卖风险和资源争抢。
4. limits 等于 requests：两者用途不同，可根据服务特征合理配置。
5. 只看节点 CPU 实际使用率：调度还会考虑 requests、内存、扩展资源和其他约束。
6. 把 Scheduler 选节点和 kubelet 启动容器混为一谈：二者是不同阶段。

## 7. 推荐排查顺序

1. `kubectl describe pod` 查看 Events。
2. 判断 Pod 是否尚未绑定节点。
3. 核对 requests 与节点 Allocatable。
4. 检查 nodeSelector、Affinity、Taints / Tolerations。
5. 检查 PVC 和 StorageClass。
6. 检查集群调度器事件、插件和配额限制。
7. 修复后观察 Pod 是否完成调度并进入 Ready。

## 参考资料

- [Kubernetes：Scheduling, Preemption and Eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/)
- [Kubernetes：Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/)
- [Kubernetes：Resource Management for Pods and Containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
