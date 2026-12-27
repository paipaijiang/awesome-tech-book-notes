# Kubernetes 探针设计与应用启动治理

## 三类探针
- startupProbe：保护慢启动应用，在启动成功前避免 liveness/readiness 过早判失败。
- readinessProbe：决定 Pod 是否接收流量。
- livenessProbe：判断容器是否需要重启。

## 设计原则
探针应检查与自身职责相关的状态。readiness 可检查关键依赖是否可服务；liveness 不宜因短暂下游故障而失败，否则可能引发重启风暴。

## 参数
initialDelaySeconds、periodSeconds、timeoutSeconds、failureThreshold 和 successThreshold 需要结合启动时间与故障检测目标设置。

## 排障
查看 Pod events、探针失败日志、容器启动日志和重启次数。检查探针路径、端口、认证、超时和应用实际监听地址。

## 验收
模拟慢启动、依赖短暂不可用和应用死锁，验证流量摘除、恢复和重启行为符合预期。