# Linux Load Average 与 D 状态进程排查

## Load Average 的含义
Linux Load Average 统计可运行任务以及不可中断睡眠任务的平均数量。它不是 CPU 利用率，不能脱离 CPU 核数和任务类型单独判断。

## 采集命令
```bash
uptime
vmstat 1
ps -eo state,pid,ppid,wchan:32,comm --sort=state
cat /proc/pressure/io
cat /proc/pressure/cpu
```

## 排查步骤
1. 查看 runnable 与 blocked 任务数量。
2. 找出 D 状态进程及其等待内核函数。
3. 关联磁盘 I/O、NFS、块设备和驱动状态。
4. 检查 CPU run queue、PSI 和上下文切换。
5. 将异常时间与存储/网络变更对齐。

## 注意
D 状态通常表示不可中断睡眠，kill 信号可能无法立即生效。不要反复重启进程掩盖底层 I/O 卡死。

## 验收
阻塞任务数量回落，PSI 和业务延迟恢复，底层存储/网络错误不再增长。