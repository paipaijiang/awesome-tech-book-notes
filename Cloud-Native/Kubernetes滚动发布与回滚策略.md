# Kubernetes 滚动发布与回滚策略

## 滚动发布机制
Deployment 通过 ReplicaSet 管理新旧版本副本。maxSurge 和 maxUnavailable 决定发布过程中的额外副本和不可用副本上限。

## 发布前检查
镜像版本不可变、readiness 探针可靠、资源 requests/limits 合理、配置与 Secret 已准备，数据库变更具备向前兼容能力。

## 发布观察
```bash
kubectl rollout status deployment/<name>
kubectl rollout history deployment/<name>
kubectl get pods -l app=<label> -o wide
kubectl describe deployment <name>
```

## 回滚边界
Deployment 回滚只恢复工作负载模板，不会自动回滚数据库 schema、外部配置或已产生的业务数据。应用需兼容新旧 schema 的发布窗口。

## 验收
检查新版本 Pod 就绪、错误率、延迟和业务关键指标；确认回滚命令、权限和历史 ReplicaSet 可用。