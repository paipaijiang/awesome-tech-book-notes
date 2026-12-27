# Linux 运维常用命令实战

这篇笔记不追求把命令背下来，而是理解：遇到问题时，先看什么、命令输出说明什么、下一步怎么查。

## 1. 磁盘空间：df 和 du

### df：看文件系统还剩多少空间

```bash
df -h
df -hT
df -i
```

- `df` 查看文件系统整体使用情况。
- `-h` 用 KB、MB、GB 等更容易阅读的单位显示。
- `-T` 同时显示文件系统类型。
- `-i` 查看 inode 使用情况。

**容易忽略的情况：** 磁盘容量还有空间，但 inode 已经耗尽，也可能无法创建新文件。大量小文件尤其容易造成这种情况。

### du：看哪个目录占空间

```bash
du -sh /var/log
du -h --max-depth=1 /var
```

`df` 像看整栋仓库还剩多少空间，`du` 像逐个房间统计货物。两者统计口径可能因为挂载点、权限、正在被删除但仍被进程占用的文件等因素而不同。

## 2. 进程：ps、top

```bash
ps -ef
ps -ef | grep '[j]ava'
top
```

- `ps -ef` 查看当前进程快照。
- `top` 动态观察 CPU、内存和进程变化。
- 排查时先确认进程是否存在，再看 CPU、内存是否持续异常，最后结合应用日志分析。

不要仅凭某一瞬间的 CPU 高就认定程序故障，应观察一段时间并结合业务指标。

## 3. 日志：tail、grep、less

```bash
tail -n 100 app.log
tail -f app.log
grep -n 'ERROR' app.log
grep -inE 'error|timeout|failed' app.log
less app.log
```

- `tail -n 100` 看最后 100 行。
- `tail -f` 持续跟踪日志追加内容。
- `grep -n` 搜索关键字并显示行号。
- `-i` 忽略大小写，`-E` 使用扩展正则。
- `less` 适合翻阅大文件，可按 `/关键字` 搜索。

日志排查建议先确定时间范围，再搜索错误关键字，最后结合请求 ID、线程名或业务标识串联上下文。对外分享日志前要脱敏。

## 4. 服务：systemctl

```bash
systemctl status sshd
systemctl is-active sshd
systemctl is-enabled sshd
journalctl -u sshd -n 100 --no-pager
```

- `status` 查看服务状态和部分日志。
- `is-active` 判断当前是否运行。
- `is-enabled` 查看是否配置为开机启动。
- `journalctl -u` 查看指定服务的 systemd 日志。

不同发行版服务名称可能不同，例如 SSH 服务常见名称有 `ssh` 和 `sshd`。生产环境不要在未确认影响和变更流程时直接执行 restart。

## 5. 网络：ip、ss、curl

```bash
ip addr
ip route
ss -lntp
ss -ant
curl -I --connect-timeout 3 https://example.com
```

- `ip addr` 查看网卡地址。
- `ip route` 查看路由。
- `ss -lntp` 查看 TCP 监听端口及进程信息（部分进程信息需要权限）。
- `ss -ant` 查看 TCP 连接。
- `curl -I` 发起 HTTP HEAD 请求，快速观察响应状态和响应头。

网络排查可以按链路进行：域名解析 → 路由 → 端口连通 → TLS → HTTP 状态码 → 应用日志。

## 6. 一个常见排障顺序

假设用户反馈“应用访问很慢”，可以按以下顺序收集证据：

1. 确认影响范围：单个用户、单个节点，还是所有用户。
2. 检查主机资源：`top`、`free -h`、`df -h`、`df -i`。
3. 检查进程和端口：`ps`、`ss`。
4. 检查应用日志：围绕故障时间搜索 ERROR、timeout。
5. 检查依赖链路：数据库、缓存、下游服务和网络。
6. 对比近期变更：发布、配置变更、流量变化。
7. 记录证据、时间范围、影响面和结论，不要只写“重启后恢复”。

## 7. 命令安全习惯

- 先用只读命令确认现状，再考虑变更。
- 不熟悉的命令先看 `man 命令名` 或 `命令名 --help`。
- 谨慎使用 `rm`、`kill`、`systemctl restart`、磁盘格式化和权限递归修改命令。
- 生产操作遵循授权、审批、变更窗口和回退方案。
- 复制命令前检查路径、变量展开和通配符范围。


## 8. 查找文件时控制范围

\`\`\`bash
# 查找最近 1 天修改的普通文件
find /var/log/myapp -type f -mtime -1 -print

# 查找大于 100 MiB 的文件
find /var/log -xdev -type f -size +100M -print

# 统计目录一级子目录大小（GNU du）
du -xhd1 /var 2>/dev/null | sort -h
\`\`\`

生产环境优先指定目录和文件系统边界（例如 \`-xdev\`），避免全盘扫描造成额外 I/O。删除操作不要直接拼接在 find 后面；先输出清单、核对归属和保留策略，再走审批流程。

## 9. systemd 日志和定时任务

\`\`\`bash
journalctl -u myapp.service --since "30 min ago" --no-pager
systemctl list-timers --all
systemctl cat myapp.service
systemctl show myapp.service -p User -p Restart -p ExecStart
\`\`\`

排查定时任务“没有执行”时，除了看 crontab，还要确认时区、执行用户、PATH、工作目录、脚本权限、环境变量和上一次运行日志。交互式终端中的环境不一定等于调度器环境。

## 10. 常见命令的安全边界

| 命令 | 风险 | 建议 |
|---|---|---|
| \`find ... -delete\` | 批量删除 | 先只输出清单并确认路径 |
| \`chmod -R\` / \`chown -R\` | 递归改变权限/属主 | 限定目录，先抽样核对 |
| \`kill -9\` | 无法执行清理逻辑 | 先确认进程和优雅退出方式 |
| \`systemctl restart\` | 服务中断 | 评估影响、依赖和回滚 |
| \`dd\`、\`mkfs\` | 可能覆盖数据 | 仅在明确设备和审批下执行 |

建议建立命令记录：执行人、主机、时间、命令、变更单、执行前后状态和验证结果。命令熟悉不代表操作天然安全。
