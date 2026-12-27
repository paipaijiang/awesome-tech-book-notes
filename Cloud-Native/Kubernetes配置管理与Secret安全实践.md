# Kubernetes 配置管理与 Secret 安全实践

## 1. 配置对象的职责

ConfigMap 用于非机密配置，例如开关、服务地址和日志级别。Secret 用于密码、令牌、证书等敏感数据。Secret 并不意味着自动获得端到端加密保护：还需要结合 API Server 加密配置、RBAC、节点安全、审计和密钥轮换。

## 2. 配置变更的生效方式

- 作为环境变量注入的配置通常在容器启动时读取，修改对象不会自动改变已运行进程的环境变量。
- 以 Volume 挂载的 ConfigMap/Secret 通常通过投影更新，但应用是否重新读取文件取决于应用实现。
- 使用 subPath 挂载时，不应假设内容会自动更新。
- 应用可能在启动时把配置加载到内存，文件更新后仍需要 reload 或重启。

发布前必须明确配置消费方式和生效机制。

## 3. 推荐发布流程

1. 在版本控制中审查非敏感配置变更。
2. Secret 通过受控密钥系统或安全流水线注入，不提交明文。
3. 对配置做 schema、必填项和格式校验。
4. 先在测试环境验证应用读取行为。
5. 使用滚动发布或显式 reload，让新旧配置切换可观测。
6. 验证 Pod Ready、业务探测、错误率和关键功能。
7. 保留上一版本配置，必要时回滚。

## 4. 权限与泄露风险

- 遵循最小权限，限制谁能 get/list/watch Secret。
- 避免把 Secret 输出到日志、命令行参数、工单和构建日志。
- 限制可创建 Pod 的权限，因为能够创建任意 Pod 的主体可能间接读取命名空间内 Secret。
- 为不同环境、应用和用途使用独立凭据。
- 建立轮换流程，验证旧凭据撤销后没有遗留消费者。
- 对备份、etcd 快照和调试包同样执行敏感数据保护。

## 5. 常用检查命令

    kubectl get configmap -n <namespace>
    kubectl get secret -n <namespace>
    kubectl describe pod <pod> -n <namespace>
    kubectl rollout status deployment/<name> -n <namespace>
    kubectl rollout history deployment/<name> -n <namespace>

不要在公共终端或共享日志中直接执行会解码并打印 Secret 明文的命令。

## 6. 常见故障定位

| 现象 | 排查方向 |
|---|---|
| Pod 启动失败 | 键名拼写、引用对象是否存在、挂载权限 |
| 修改配置未生效 | 环境变量注入、subPath、应用是否 reload |
| 滚动发布后部分实例行为不同 | 旧 Pod 未退出、配置版本不一致 |
| Secret 读取失败 | ServiceAccount、Role/RoleBinding、命名空间 |
| 证书更新后 TLS 仍失败 | 应用是否重新加载证书、证书链和有效期 |

## 7. 生产注意事项

配置回滚不一定能撤销已经发生的业务副作用。Secret 轮换要先部署新凭据、验证新旧并行期，再撤销旧凭据。禁止把真实 Secret、内部域名和生产配置样本提交到公开仓库。
