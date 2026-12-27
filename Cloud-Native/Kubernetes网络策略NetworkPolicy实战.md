# Kubernetes NetworkPolicy 实战

## 作用与前提
NetworkPolicy 控制 Pod 的 Ingress 和 Egress。策略是否生效取决于 CNI 是否支持 NetworkPolicy，资源创建成功不代表流量控制已生效。

## 默认拒绝入站
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: demo
spec:
  podSelector: {}
  policyTypes: [Ingress]
```
该策略选择命名空间内全部 Pod。应用前确认探针、DNS、管理流量和业务访问需求。

## 允许指定来源
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend
  namespace: demo
spec:
  podSelector:
    matchLabels:
      app: backend
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: frontend
      ports:
        - protocol: TCP
          port: 8080
```

## 排障
查看 NetworkPolicy、Pod 标签和命名空间标签；从允许与拒绝的来源分别测试；检查 CNI 插件及策略日志；确认 DNS 和必要出站流量没有被误封。

## 变更安全
先在测试命名空间验证，再小范围应用。不要在生产环境直接套用全局默认拒绝策略。保留回滚 YAML 并记录策略覆盖范围。