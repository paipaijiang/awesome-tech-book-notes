# Linux 文件句柄耗尽与 ulimit 排查

## 典型症状
应用报 Too many open files、连接创建失败或日志文件无法打开。可能是进程句柄泄漏、连接未关闭或系统级 file table 接近上限。

## 采集命令
```bash
cat /proc/<pid>/limits
ls /proc/<pid>/fd | wc -l
lsof -p <pid>
cat /proc/sys/fs/file-nr
cat /proc/sys/fs/file-max
```

## 分析步骤
1. 比较进程 FD 数量与 soft/hard limit。
2. 按文件、socket、pipe 类型分类。
3. 观察 FD 数量是否随时间持续增长。
4. 检查连接池、文件流和异常路径是否关闭资源。
5. 区分单进程限制与系统级限制。

## 治理
修复资源生命周期；设置合理连接池；评估 systemd LimitNOFILE 和系统参数。单纯调大限制可能延后而非解决泄漏。

## 验收
稳定负载下 FD 数量趋于稳定，错误不再增长，重启与异常退出场景资源释放正确。