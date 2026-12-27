# Kubernetes 滚动升级兼容性与版本治理

## 升级前检查
阅读目标版本发布说明和弃用 API；检查清单 apiVersion；验证数据库迁移兼容性；确认 readinessProbe；评估 maxSurge、maxUnavailable 与集群剩余容量；准备镜像回退和数据恢复方案。

## 滚动策略
```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```
该策略倾向先创建新 Pod 再终止旧 Pod，但要求集群有额外容量。具体值按副本数、启动耗时和业务可用性确定。

## 发布观察
```bash
kubectl rollout status deployment/<name> -n <namespace>
kubectl rollout history deployment/<name> -n <namespace>
kubectl describe deployment <name> -n <namespace>
```
同时观察错误率、延迟、重启次数、资源使用和业务成功率。

## 回滚边界
Deployment 回滚只恢复工作负载模板，不一定回滚数据库 schema、消息格式或外部配置。数据迁移应采用兼容性设计，避免只能向前的变更导致回滚失败。

## 发布门禁
小流量验证 → 指标稳定 → 扩大流量 → 完成发布。异常时暂停扩大范围，保留事件时间线和变更版本，再决定回滚。