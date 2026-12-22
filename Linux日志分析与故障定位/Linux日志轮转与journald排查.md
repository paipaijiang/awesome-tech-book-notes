# Linux 日志轮转与 journald 排查

## 日志治理目标
日志既是排障证据，也是磁盘消耗来源。治理需要同时解决容量、保留周期、可检索性和敏感信息保护。仅删除旧日志可能破坏审计和故障调查链路。

## logrotate
常见配置项包括 daily、weekly、size、rotate、compress、delaycompress、missingok、notifempty 和 create。可用 logrotate -d /etc/logrotate.conf 调试配置；该模式不实际轮转。手工强制轮转前需确认策略和服务对日志文件句柄的处理方式。

## 应用日志句柄
轮转后若应用仍向旧文件描述符写入，可能出现新日志文件不增长、旧文件持续占空间。确认应用支持 reopen 信号、日志框架滚动策略或受控重启流程。

## systemd-journald
常用命令包括 journalctl -u nginx --since '1 hour ago'、journalctl --disk-usage 和 journalctl -b -1。查看上一次启动周期日志的前提是系统保留了持久化 journal。

## 排查步骤
确认日志类型；对比文件大小、增长速率和轮转时间；检查 logrotate 定时任务和配置；检查应用是否持有旧文件；检查 journald 配额和持久化设置；变更后观察日志持续写入和保留周期。

日志可能含令牌、个人信息和业务参数。不要为快速释放磁盘而清空正在使用的日志或直接删除整个 journal 目录。