# Kubernetes 容器日志采集与丢日志排查

## 日志链路
应用 stdout/stderr → 容器运行时日志 → 节点采集 Agent → 缓冲/队列 → 日志平台。排查丢日志应沿链路逐段确认。

## 基础命令
```bash
kubectl logs <pod> -c <container> --since=30m
kubectl logs <pod> -c <container> --previous
kubectl describe pod <pod>
```
多容器 Pod 要指定容器名；previous 用于查看上一次容器实例的日志。

## 常见原因
应用只写容器内部文件而采集器只读 stdout；容器重启后旧日志轮转；节点磁盘压力导致日志被回收；采集规则或权限错误；网络中断导致缓冲区满；多行堆栈解析错误。

## 排障顺序
1. 确认应用是否实际输出。
2. 在 Pod 和节点运行时层确认日志文件。
3. 检查 Agent 状态、错误日志和 offset。
4. 检查缓冲队列、重试、限流和丢弃计数。
5. 在日志平台按 Pod、容器、时间和 trace ID 检索。

## 可靠性
配置合理的磁盘缓冲、重试和背压；明确日志轮转策略；关键业务日志做数量对账。避免无限缓冲耗尽节点磁盘，日志中不得输出密码和令牌。