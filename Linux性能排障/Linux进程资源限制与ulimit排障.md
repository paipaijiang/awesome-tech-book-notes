# Linux 进程资源限制与 ulimit 排障

## 资源限制的作用
进程可能受到文件描述符、进程数、栈大小、核心转储等限制。系统整体资源充足，不代表单个服务没有触及自身限制。

## 检查命令
```bash
ulimit -a
cat /proc/<pid>/limits
ls /proc/<pid>/fd | wc -l
systemctl show <service> -p LimitNOFILE -p TasksMax
```
对 systemd 服务，交互式 shell 的 ulimit 不一定等于服务进程实际限制，应以进程 limits 和 unit 配置为准。

## 常见故障
- Too many open files：检查 FD 数量、连接泄漏和 LimitNOFILE。
- fork: Resource temporarily unavailable：检查进程/线程数、TasksMax 和 cgroup pids 限制。
- core 文件未生成：检查 core pattern、权限、磁盘空间和进程限制。

## 排障步骤
1. 记录进程 PID 和启动时间。
2. 查看 /proc/PID/limits 与 FD 数量。
3. 查看 systemd unit 和 cgroup 限制。
4. 识别异常增长的 FD 类型或线程。
5. 修复泄漏或调整经过评估的限制。

## 风险
不要直接把所有限制调成 unlimited。调整前确认内核、系统服务和资源预算，变更后验证进程实际继承的新值。