# Linux Load Average 与 D 状态进程排查

## 1. Load Average 到底是什么

Linux Load Average 统计一段时间内处于可运行状态（通常为 R）以及不可中断睡眠状态（通常为 D）的任务数量的平均值。它不是 CPU 使用率，也不是 CPU 队列长度的简单同义词。

因此：
- Load 高、CPU 忙：可能是 CPU 竞争，也可能同时存在 I/O 等待。
- Load 高、CPU 不忙：要重点检查 D 状态任务、存储、NFS、设备驱动和内核等待。
- Load 低：不代表业务一定健康，单线程阻塞或少量关键请求卡住也可能造成严重影响。

判断时必须结合 CPU 逻辑核数、任务状态、PSI、I/O 和业务延迟。

## 2. 第一轮现场采集

```bash
# 负载、运行时间和登录用户
uptime

# 运行队列、阻塞进程、CPU 和交换分区概况
vmstat 1 10

# 按状态查看进程
ps -eo state,pid,ppid,wchan:32,etimes,comm,args --sort=state

# CPU / I/O Pressure Stall Information（内核支持时）
cat /proc/pressure/cpu
cat /proc/pressure/io
cat /proc/pressure/memory

# CPU 数量
nproc
```

`vmstat` 第一行通常是开机以来的平均统计，分析瞬时变化时应关注后续采样行。不同发行版和内核版本的字段、PSI 支持情况可能不同。

## 3. 如何理解 R、D 状态

| 状态 | 含义（简化） | 排查方向 |
|---|---|---|
| R | 正在运行或等待 CPU 调度 | CPU 使用率、run queue、线程数 |
| D | 不可中断睡眠，通常在等待内核资源 | 块设备、NFS、驱动、文件系统 |
| S | 可中断睡眠 | 常见空闲等待，不一定异常 |
| Z | 僵尸进程，已退出但父进程未回收 | 父进程及 wait/reap 逻辑 |

D 状态常见于 I/O 等待，但不能只凭状态字母就认定是磁盘故障。需要结合等待通道（wchan）、内核日志、设备指标和进程调用栈判断。

## 4. 定位 D 状态进程

```bash
# 找出 D 状态进程
ps -eo state,pid,ppid,wchan:32,etimes,comm,args | awk '$1 ~ /^D/'

# 查看单个进程状态
cat /proc/<PID>/status
cat /proc/<PID>/wchan

# 查看内核日志中的存储、文件系统和驱动异常
dmesg -T | grep -Ei 'blocked for more than|I/O error|timeout|reset|nfs|nvme|scsi'
```

如果系统允许且有权限，可以检查进程内核栈：

```bash
sudo cat /proc/<PID>/stack
```

内核栈可能包含路径、内部函数等敏感运行信息，对外提交前应脱敏。部分系统因权限、安全策略或内核配置无法读取。

## 5. 判断是 CPU 压力还是 I/O 阻塞

### CPU 压力线索

- `vmstat` 的 r 列持续高于可用 CPU 核数；
- CPU 使用率持续较高；
- `/proc/pressure/cpu` 的 some/full 指标持续上升；
- 进程大量处于 R 状态。

可进一步使用：

```bash
mpstat -P ALL 1
pidstat -u -w 1
top -H
```

### I/O 阻塞线索

- D 状态进程数量上升；
- `vmstat` 的 b 列增加；
- `/proc/pressure/io` 持续出现较高停顿；
- `iostat -xz 1` 显示设备延迟或队列异常；
- 内核日志出现 I/O timeout、设备 reset 或文件系统错误。

```bash
iostat -xz 1
pidstat -d 1
findmnt
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
```

### 网络文件系统线索

如果进程访问 NFS 或其他网络文件系统，D 状态可能与远端服务、网络路径或挂载参数有关。先查看挂载点和内核日志，不要在不了解业务影响的情况下直接卸载文件系统。

## 6. 为什么 kill -9 可能没有效果

SIGKILL 不能被进程捕获或忽略，但处于不可中断内核睡眠的进程，通常要等内核等待条件解除后才能处理信号。因此，D 状态进程可能表现为执行 `kill -9` 后仍然存在。

这时反复发送信号或批量重启进程通常不能解决底层问题。应先定位等待的资源，按存储、网络文件系统或驱动故障流程处理。强制重启主机可能造成数据风险，必须走变更和故障决策流程。

## 7. 一个排障案例的推理方式

现象：Load Average 持续升高，但 CPU 使用率并不高。

采集后发现：
1. D 状态进程数量明显增加；
2. 多个进程的等待通道与文件系统 I/O 路径相关；
3. 同一时间块设备读延迟升高；
4. 内核日志出现设备 I/O timeout。

可以得出的结论是：当前证据更支持存储 I/O 路径异常，而不是单纯 CPU 算力不足。仍需结合存储设备日志、云盘监控或存储团队反馈确认具体故障点。

## 8. 处置顺序

1. 确认受影响主机、业务、挂载点和进程范围。
2. 保存 `uptime`、`vmstat`、PSI、进程状态、`iostat` 和内核日志。
3. 检查存储、NFS、网络和驱动状态。
4. 按对应平台流程恢复底层资源。
5. 观察 D 状态数量、Load、PSI 和业务延迟是否回落。
6. 对残留进程和文件系统进行谨慎处理，必要时升级处理。

## 9. 验收标准

- D 状态任务数量回落到基线；
- Load Average 与 CPU 核数、业务负载相匹配；
- CPU / I/O / Memory PSI 恢复；
- 设备超时和内核错误不再增长；
- 业务接口延迟、任务积压恢复；
- 没有通过粗暴杀进程或重启掩盖底层故障。

**核心原则：Load Average 是症状指标。先区分 CPU 竞争与不可中断等待，再沿着进程等待点追到具体资源。**
