# 定时任务与 systemd timer 运维实践

## 1. 两种常见调度方式

Cron 使用时间表达式触发命令，部署简单、兼容性广。systemd timer 与 service unit 配套，具备日志、依赖、资源控制和失败状态查询能力。选择时考虑发行版、运行环境和团队维护习惯。

## 2. Cron 的关键注意点

Cron 环境变量通常比交互式 Shell 精简，不能假设 PATH、工作目录和用户环境与登录终端一致。

    # 示例：每天凌晨 02:15 执行脚本
    15 2 * * * /usr/bin/python3 /opt/jobs/health_check.py >> /var/log/health_check.log 2>&1

建议：
- 使用绝对路径。
- 明确执行用户和工作目录。
- 将 stdout/stderr 写入受控日志。
- 脚本设置合理超时和退出码。
- 防止上一次任务未结束时下一次又启动，可使用 flock 等互斥机制。

## 3. systemd service 示例

    [Unit]
    Description=Daily maintenance job

    [Service]
    Type=oneshot
    User=ops
    WorkingDirectory=/opt/jobs
    ExecStart=/usr/bin/python3 /opt/jobs/health_check.py
    TimeoutStartSec=10min

## 4. systemd timer 示例

    [Unit]
    Description=Run maintenance job daily

    [Timer]
    OnCalendar=*-*-* 02:15:00
    Persistent=true
    Unit=maintenance.service

    [Install]
    WantedBy=timers.target

将 service 和 timer 分别保存到 /etc/systemd/system/maintenance.service 与 maintenance.timer 后，执行 daemon-reload，再启用 timer。具体操作应遵循目标主机变更流程。

## 5. 查看运行状态

    systemctl list-timers --all
    systemctl status maintenance.timer
    systemctl status maintenance.service
    journalctl -u maintenance.service --since today
    systemctl cat maintenance.service

Persistent=true 可在机器停机错过触发时间后，于下次启动时补执行一次；它不是无限补跑机制。

## 6. 常见问题

| 现象 | 排查点 |
|---|---|
| 手工执行成功，定时执行失败 | PATH、工作目录、权限、环境变量 |
| 任务重复执行 | 执行时长超过周期、缺少互斥 |
| 任务没有触发 | timer 是否启用、日历表达式、系统时间 |
| 日志找不到 | stdout/stderr、journald、日志保留策略 |
| 任务执行过久 | 超时、外部调用阻塞、缺少分页和批量限制 |

## 7. 运维脚本要求

任务应有超时、幂等设计、清晰退出码、结构化日志和运行耗时。对会修改数据或触发生产操作的任务，必须配置审批、执行范围、审计和回滚机制。定时任务失败应产生可追踪告警，不能只依赖人工偶尔查看日志。
