# Linux 运维实战

本专题通过小而实用的脚本，练习 Linux 日常运维中最常见的检查工作。

## 文件说明

| 文件 | 用途 |
|---|---|
| [磁盘与文件系统巡检.sh](./磁盘与文件系统巡检.sh) | 检查挂载点容量、inode 使用率和文件系统挂载信息 |
| [日志关键字统计.py](./日志关键字统计.py) | 统计指定日志文件中的 ERROR、WARN、timeout 等关键字 |
| [服务健康检查.sh](./服务健康检查.sh) | 检查 systemd 服务是否处于 active 状态 |
| [Linux运维常用命令实战.md](./Linux运维常用命令实战.md) | 解释常用命令、输出含义和排障思路 |
| [systemd服务管理与故障排查.md](./systemd服务管理与故障排查.md) | 查看 unit 状态、journal 日志、启动失败和安全变更流程 |

## 快速开始

在 Linux 终端进入本目录后：

```bash
# 1. 查看磁盘空间和 inode
bash 磁盘与文件系统巡检.sh

# 2. 统计指定日志文件
python3 日志关键字统计.py /var/log/syslog

# 3. 检查服务状态（以 ssh 为例）
bash 服务健康检查.sh ssh
```

不同 Linux 发行版的日志路径和服务名称可能不同。例如，部分系统使用 `/var/log/messages`，Ubuntu 系统常见 `/var/log/syslog`；SSH 服务也可能命名为 `ssh` 或 `sshd`。

## 安全说明

- 默认只读取系统状态和日志，不删除文件、不重启服务、不修改配置。
- 日志统计只处理用户明确指定的单个文件，不递归扫描整个目录。
- 执行前先阅读脚本，确认参数和检查范围符合当前环境。
- 日志可能包含账号、IP、业务标识等敏感信息，不要把未经脱敏的日志提交到公共仓库。

## 环境要求

- Shell 脚本：Bash；磁盘检查依赖常见 Linux 工具 `df`、`findmnt`。
- 服务检查：systemd 环境，依赖 `systemctl`。
- Python 脚本：Python 3.8+，仅使用标准库。

## 返回码约定

脚本使用简单的状态码，便于后续接入定时任务或监控平台：

- `0`：检查正常。
- `1`：发现告警或检查项异常。
- `2`：参数错误、文件不存在或运行环境不满足要求。

注意：返回码是脚本自身的约定，不代表所有 Linux 工具都采用相同标准。


## 补充专题
- [Linux 备份、恢复与校验实战](./Linux备份恢复与校验实战.md)：RPO/RTO、文件归档、校验、恢复演练和备份风险。


## 新增专题
- [定时任务与 systemd timer 运维实践](./定时任务与systemd_timer运维实践.md)：Cron、systemd unit、日志、互斥和失败恢复。

## 本目录文章索引（15 篇）

- [LinuxSSH登录失败与密钥认证排查](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/LinuxSSH%E7%99%BB%E5%BD%95%E5%A4%B1%E8%B4%A5%E4%B8%8E%E5%AF%86%E9%92%A5%E8%AE%A4%E8%AF%81%E6%8E%92%E6%9F%A5.md)
- [Linux主机基线巡检与配置漂移检测](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E4%B8%BB%E6%9C%BA%E5%9F%BA%E7%BA%BF%E5%B7%A1%E6%A3%80%E4%B8%8E%E9%85%8D%E7%BD%AE%E6%BC%82%E7%A7%BB%E6%A3%80%E6%B5%8B.md)
- [Linux备份恢复与校验实战](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E5%A4%87%E4%BB%BD%E6%81%A2%E5%A4%8D%E4%B8%8E%E6%A0%A1%E9%AA%8C%E5%AE%9E%E6%88%98.md)
- [Linux安全补丁与漏洞修复流程](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E5%AE%89%E5%85%A8%E8%A1%A5%E4%B8%81%E4%B8%8E%E6%BC%8F%E6%B4%9E%E4%BF%AE%E5%A4%8D%E6%B5%81%E7%A8%8B.md)
- [Linux定时任务Cron与systemdTimer管理](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E5%AE%9A%E6%97%B6%E4%BB%BB%E5%8A%A1Cron%E4%B8%8EsystemdTimer%E7%AE%A1%E7%90%86.md)
- [Linux文件句柄耗尽与ulimit排查](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E6%96%87%E4%BB%B6%E5%8F%A5%E6%9F%84%E8%80%97%E5%B0%BD%E4%B8%8Eulimit%E6%8E%92%E6%9F%A5.md)
- [Linux文件权限ACL与最小权限实践](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E6%96%87%E4%BB%B6%E6%9D%83%E9%99%90ACL%E4%B8%8E%E6%9C%80%E5%B0%8F%E6%9D%83%E9%99%90%E5%AE%9E%E8%B7%B5.md)
- [Linux用户账户与sudo审计实践](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E7%94%A8%E6%88%B7%E8%B4%A6%E6%88%B7%E4%B8%8Esudo%E5%AE%A1%E8%AE%A1%E5%AE%9E%E8%B7%B5.md)
- [Linux磁盘挂载与fstab故障恢复](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E7%A3%81%E7%9B%98%E6%8C%82%E8%BD%BD%E4%B8%8Efstab%E6%95%85%E9%9A%9C%E6%81%A2%E5%A4%8D.md)
- [Linux系统时间同步与时钟漂移治理](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E7%B3%BB%E7%BB%9F%E6%97%B6%E9%97%B4%E5%90%8C%E6%AD%A5%E4%B8%8E%E6%97%B6%E9%92%9F%E6%BC%82%E7%A7%BB%E6%B2%BB%E7%90%86.md)
- [Linux软件包升级与回滚管理](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E8%BD%AF%E4%BB%B6%E5%8C%85%E5%8D%87%E7%BA%A7%E4%B8%8E%E5%9B%9E%E6%BB%9A%E7%AE%A1%E7%90%86.md)
- [Linux运维常用命令实战](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E8%BF%90%E7%BB%B4%E5%B8%B8%E7%94%A8%E5%91%BD%E4%BB%A4%E5%AE%9E%E6%88%98.md)
- [Linux进程信号与优雅停止实践](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/Linux%E8%BF%9B%E7%A8%8B%E4%BF%A1%E5%8F%B7%E4%B8%8E%E4%BC%98%E9%9B%85%E5%81%9C%E6%AD%A2%E5%AE%9E%E8%B7%B5.md)
- [systemd服务管理与故障排查](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/systemd%E6%9C%8D%E5%8A%A1%E7%AE%A1%E7%90%86%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5.md)
- [定时任务与systemd_timer运维实践](Linux%E8%BF%90%E7%BB%B4%E5%AE%9E%E6%88%98/%E5%AE%9A%E6%97%B6%E4%BB%BB%E5%8A%A1%E4%B8%8Esystemd_timer%E8%BF%90%E7%BB%B4%E5%AE%9E%E8%B7%B5.md)
