# Linux 定时任务 Cron 与 systemd Timer 管理

## Cron 与 Timer
Cron 简单、兼容性好；systemd timer 可与 service 单元关联，具备日志、依赖和 missed-run 行为管理。选择时要考虑发行版和运维规范。

## Cron 排查
```bash
crontab -l
grep -i cron /var/log/syslog
systemctl status cron
```
RHEL 系日志位置和服务名可能不同。

## systemd Timer 排查
```bash
systemctl list-timers --all
systemctl status <name>.timer
systemctl status <name>.service
journalctl -u <name>.service
```

## 常见问题
环境变量缺失、工作目录错误、脚本不可执行、时区不一致、任务执行时间超过周期、重叠执行和输出无人查看。

## 治理
脚本使用绝对路径，设置锁避免并发重入，记录开始/结束时间和退出码。长任务应具备超时和失败告警。

## 验收
验证准点触发、失败重试策略、重复执行保护和日志留存。