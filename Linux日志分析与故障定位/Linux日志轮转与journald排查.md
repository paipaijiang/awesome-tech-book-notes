# Linux 日志轮转与 journald 排查

## 1. 日志治理的四个目标

日志治理不仅是释放磁盘，还要同时保证：容量可控、保留周期符合要求、故障时可检索、敏感信息受到保护。不要为了释放空间直接删除审计或正在写入的日志。

先建立基线：

\`\`\`bash
df -hT
du -xhd1 /var/log 2>/dev/null | sort -h
journalctl --disk-usage
\`\`\`

## 2. logrotate 常用配置

示例配置（仅作为模板，路径、周期和权限应按业务要求调整）：

\`\`\`conf
/var/log/myapp/*.log {
    daily
    rotate 14
    missingok
    notifempty
    compress
    delaycompress
    dateext
    create 0640 myapp adm
    sharedscripts
    postrotate
        # 仅当应用文档明确支持时，通知应用重新打开日志
        systemctl kill -s HUP myapp.service >/dev/null 2>&1 || true
    endscript
}
\`\`\`

配置项说明：
- \`daily\` / \`weekly\`：按时间轮转；\`size\` 可按文件大小触发。
- \`rotate 14\`：保留轮转文件数量，不等于固定保留 14 天。
- \`compress\` / \`delaycompress\`：压缩旧日志，延迟压缩最近一次轮转文件。
- \`create\`：创建新日志文件时指定权限和属主。
- \`postrotate\`：轮转后通知应用 reopen；信号必须符合应用自身行为。

先做 dry-run：

\`\`\`bash
sudo logrotate -d /etc/logrotate.conf
\`\`\`

\`-d\` 用于调试，不执行实际轮转。不要在生产环境未经评估就使用强制轮转参数。

## 3. 文件句柄导致的“轮转后仍占空间”

轮转通常通过重命名旧文件并创建新文件完成。如果应用继续向旧文件描述符写入，可能出现旧文件持续增长、新文件几乎不增长的情况。

\`\`\`bash
sudo lsof +L1
sudo lsof /var/log/myapp/
\`\`\`

确认 PID、服务、文件名后，按应用支持的方式 reopen 日志或执行受控重启。不要直接 kill 未确认的进程。

## 4. journald 常用查询

\`\`\`bash
# 某服务最近一小时日志
journalctl -u nginx --since "1 hour ago"

# 本次启动日志
journalctl -b

# 上一次启动周期（需要系统保留相应 journal）
journalctl -b -1

# 查看 journal 占用
journalctl --disk-usage

# 按优先级过滤
journalctl -p warning..alert
\`\`\`

持久化 journal 通常位于 \`/var/log/journal\`，易失 journal 通常位于运行时目录。实际行为受发行版和 journald 配置影响。

## 5. journald 容量策略

配置文件通常为 \`/etc/systemd/journald.conf\` 或其 drop-in 目录。常见限制项包括：
- \`SystemMaxUse\`：持久化 journal 的最大空间。
- \`SystemKeepFree\`：尽量为文件系统保留的可用空间。
- \`RuntimeMaxUse\`：运行时 journal 的最大空间。
- \`MaxRetentionSec\`：保留时长上限。

修改后按系统变更流程重启或 reload journald，并验证实际占用。配置值不是“立即删除所有超限文件”的保证，需结合当前 journal 状态观察。

## 6. 排查流程

1. 确认增长的是普通文件日志还是 journal。
2. 记录文件大小、增长速率、最近一次轮转时间。
3. 检查 logrotate 配置、定时器/cron 执行记录和调试输出。
4. 检查应用是否继续持有旧文件句柄。
5. 检查 journald 配额、持久化设置和启动周期。
6. 变更后验证新日志持续写入、旧日志按策略保留。

## 7. 验收与安全

- [ ] 日志保留周期满足审计与业务要求。
- [ ] 新文件属主、权限正确，应用可以写入。
- [ ] 轮转后应用已切换到新文件。
- [ ] journal 占用在预期范围内。
- [ ] 日志中没有密码、Token 或不必要的个人信息。

日志轮转策略必须和应用写日志方式一起验证，不能只看配置文件是否存在。
