# Kubernetes Service、DNS 与服务发现

> 解释 Pod IP、Service、EndpointSlice 和集群 DNS 的关系，并给出服务访问失败时的排查路径。

## 1. 为什么 Pod IP 不适合直接作为服务地址

Pod 可被重建、扩缩容或调度迁移，Pod IP 可能变化。若调用方把某个 Pod IP 写死，Pod 替换后调用就可能失败。

Service 提供相对稳定的访问入口，并把流量转发到符合选择条件的后端 Pod。

~~~text
调用方 Pod
   |
   | orders.default.svc.cluster.local
   v
Service（稳定的虚拟 IP / DNS 名称）
   |
   +----> Pod A
   +----> Pod B
   +----> Pod C
~~~

Service 不是传统意义上运行在某个 Pod 中的代理进程。通常由 kube-proxy 或替代数据平面实现流量转发，具体取决于集群网络方案。

## 2. Service 常见类型

| 类型 | 作用 | 常见场景 |
|---|---|---|
| ClusterIP | 集群内部虚拟 IP | 集群内服务互访，默认类型 |
| NodePort | 在每个节点上暴露端口 | 上层负载均衡接入 |
| LoadBalancer | 请求外部负载均衡器分配入口 | 云环境或集成 LB 的平台 |
| ExternalName | DNS CNAME 别名 | 将集群内名称映射到外部 DNS |

Headless Service（clusterIP: None）不分配普通 ClusterIP，DNS 可返回后端 Pod 地址，常见于 StatefulSet 等场景。

## 3. Service 配置示例

~~~yaml
apiVersion: v1
kind: Service
metadata:
  name: orders
  namespace: default
spec:
  selector:
    app: orders
  ports:
    - name: http
      port: 80
      targetPort: 8080
      protocol: TCP
  type: ClusterIP
~~~

selector 通过标签选择后端 Pod；port 是 Service 暴露端口；targetPort 是后端 Pod 接收流量的端口。selector 与 Pod 标签不匹配时，Service 可能存在但没有可用后端。

## 4. EndpointSlice：Service 后端列表

现代 Kubernetes 通常通过 EndpointSlice 表示 Service 的后端端点集合：

~~~bash
kubectl get svc -n default
kubectl get endpointslice -n default -l kubernetes.io/service-name=orders
kubectl get pods -n default -l app=orders -o wide
~~~

关注 selector 是否匹配、Pod 是否 Ready、EndpointSlice 是否有地址、端口是否对应，以及拓扑和流量策略是否有限制。

兼容场景也可能查看 Endpoints：

~~~bash
kubectl get endpoints orders -n default
~~~

## 5. 集群 DNS 名称规则

同一命名空间通常可以使用短名称 orders；跨命名空间可以使用 orders.default；完整名称通常是 orders.default.svc.cluster.local。

cluster.local 是常见默认集群域，但不是所有集群都使用它，应以实际配置为准。

DNS 解析成功不等于应用端口一定可达。

## 6. 从 Pod 内部逐层排查

~~~bash
kubectl exec -it <client-pod> -n <namespace> -- sh

# 容器中需具备相应工具
nslookup orders.default.svc.cluster.local
nc -vz orders.default.svc.cluster.local 80
~~~

若镜像没有 nslookup / nc，可使用平台批准的临时调试容器，不要为了排障随意修改业务镜像。

排查顺序：
1. DNS 是否解析成功？
2. Service 是否存在且端口正确？
3. EndpointSlice 是否有 Ready 后端？
4. 客户端到 Service / Pod 的网络策略是否允许？
5. Pod 进程是否监听 targetPort？
6. 应用协议、路径、证书和鉴权是否正确？

## 7. 常见故障现象

| 现象 | 优先检查 |
|---|---|
| DNS 返回 NXDOMAIN | Service 名称、命名空间、集群 DNS |
| DNS 能解析但连接超时 | NetworkPolicy、CNI、路由、防火墙、后端状态 |
| Connection refused | 目标端口无进程监听、targetPort 配错 |
| Service 无后端 | selector、Pod labels、Pod Ready 状态 |
| 只有部分请求失败 | 个别后端异常、连接复用、应用实例差异 |
| 跨命名空间访问失败 | DNS 名称、NetworkPolicy、服务端监听地址 |

## 8. 运维检查命令

~~~bash
kubectl get svc -A
kubectl describe svc orders -n default
kubectl get pods -n default --show-labels
kubectl get endpointslice -n default
kubectl get networkpolicy -A
kubectl get pods -n kube-system
~~~

检查 CoreDNS 日志时，应结合集群部署方式确认实际工作负载名称和命名空间，不要假设所有集群组件名称完全相同。

## 参考资料

- Kubernetes Services：https://kubernetes.io/docs/concepts/services-networking/service/
- DNS for Services and Pods：https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/
- EndpointSlices：https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/
