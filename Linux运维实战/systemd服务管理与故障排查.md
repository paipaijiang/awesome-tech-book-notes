# systemd 服务管理与故障排查

本文面向 Linux 应用运维，介绍如何查看服务状态、理解启动失败原因、分析日志，以及安全地验证配置。示例以 systemd 为服务管理器；容器、精简发行版或非 systemd 系统可能不适用。

## 1. 先理解几个对象

- **unit**：systemd 管理的对象，常见类型有 `.service`、`.timer`、`.socket`、`.mount`。
- **service**：长期运行的服务进程，例如 Nginx、SSH、应用 Java 进程。
- **target**：一组 unit 的集合，可粗略理解为系统运行目标。
- **journal**：systemd 日志系统，`journalctl` 用于查询。

服务的状态不只有运行和停止。常见状态包括 `active (running)`、`active (exited)`、`inactive`、`failed`。oneshot 服务执行完后显示 `active (exited)` 可能完全正常，不能一律判断为故障。

## 2. 日常只读检查

```bash
# 查看服务状态和最近日志
systemctl status nginx --no-pager -l

# 查看是否设置为开机启动
systemctl is-enabled nginx

# 查看当前是否处于活动状态
systemctl is-active nginx

# 查看服务定义及覆盖配置
systemctl cat nginx

# 查看服务依赖
systemctl list-dependencies nginx
```

注意：`enabled` 表示配置为相应启动目标自动拉起，不等于当前正在运行；`active` 表示当前状态，不等于开机自启。

## 3. 从日志定位启动失败

```bash
# 查看本次启动以来的服务日志
journalctl -u nginx -b --no-pager

# 最近 30 分钟
journalctl -u nginx --since "30 min ago" --no-pager

# 只看本次启动中的错误级别日志
journalctl -u nginx -b -p err --no-pager

# 实时跟踪
journalctl -u nginx -f
```

建议先看 `systemctl status` 中的退出码和最后几行，再用 journal 拉取完整上下文。不要只截取最后一行错误：真正原因可能出现在前面的配置解析或依赖检查阶段。

## 4. 常见故障分类

| 现象 | 优先检查 | 典型原因 |
|---|---|---|
| Unit not found | `systemctl list-unit-files` | 服务名错误、未安装 unit |
| start-limit-hit | `journalctl -u` | 服务短时间反复失败，触发启动频率限制 |
| Permission denied | unit 的 User、目录权限、SELinux | 运行用户无权访问文件或端口 |
| Address already in use | `ss -lntp` | 端口已被其他进程监听 |
| 配置语法错误 | 服务自身的 config test | 配置文件格式或引用路径错误 |
| 依赖失败 | `systemctl list-dependencies` | 网络、挂载或其他依赖未就绪 |

## 5. 修改 unit 前后的安全流程

1. 先保存当前配置和变更记录。
2. 使用服务自身提供的配置检查命令，例如 Nginx 的 `nginx -t`。
3. 修改 unit 文件后执行 `systemctl daemon-reload`，让 systemd 重新读取 unit 定义。
4. 在维护窗口按变更流程重启或 reload。
5. 检查服务状态、监听端口、应用健康接口和业务指标。
6. 失败时按预案回滚，不要连续盲目重启。

`daemon-reload` 只重新加载 systemd 的 unit 定义，不等于重启服务；`reload` 是让服务进程重新加载自身配置，是否支持取决于服务；`restart` 会停止再启动服务，可能造成连接中断。

## 6. 查看进程与监听端口

```bash
systemctl show nginx -p MainPID -p ExecMainStatus -p ActiveState -p SubState
ps -fp "$(systemctl show nginx -p MainPID --value)"
ss -lntp
```

MainPID 为 0 可能是 oneshot 服务或服务当前没有主进程，需要结合 unit 类型判断。

## 7. 运维排查记录模板

- 时间与时区：
- 主机/环境：
- Unit 名称：
- 变更前状态：
- 现象与影响：
- status 输出及退出码：
- journal 关键日志：
- 配置检查结果：
- 监听端口与进程：
- 根因证据：
- 处置动作及审批/变更单：
- 恢复验证：
- 回滚方式与后续改进：

## 8. 注意事项

- 不要在未确认影响范围时执行 `restart`、`stop` 或 `disable`。
- 不要把日志中的用户名、内网地址、Token 或业务标识直接上传到公共仓库。
- systemd 的具体指令、沙箱选项和默认行为可能随发行版及版本变化，生产操作以目标主机的 man page 和变更规范为准。

## 参考命令

```bash
man systemctl
man systemd.unit
man systemd.service
man journalctl
```
