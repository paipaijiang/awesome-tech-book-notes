# Linux CPU 排障：Load Average、CPU 使用率与进程状态

## 1. 先区分三个容易混淆的概念

Linux CPU 排障中，Load Average、CPU 使用率和进程数不是同一个指标：

- **CPU 使用率**：CPU 在采样时间内有多少时间用于执行任务，而不是处于 idle。
- **Load Average（平均负载）**：系统在一段时间内处于可运行状态（R）或不可中断睡眠状态（D）的任务数量的指数衰减平均值。
- **进程/线程数量**：系统中存在多少任务，不代表它们都在消耗 CPU。

因此，Load Average 高不一定意味着 CPU 使用率高。大量任务可能在等待磁盘 I/O，处于 D 状态，也会推高负载。

## 2. Load Average 怎么看

执行：

```bash
uptime
# 或
cat /proc/loadavg
```

常见输出：

```text
load average: 2.10, 1.85, 1.40
```

三个数分别表示最近 1 分钟、5 分钟和 15 分钟的平均负载。它们不是 CPU 百分比。

### 2.1 和 CPU 核数一起判断

假设机器有 4 个逻辑 CPU：

- Load 约为 1：平均只有少量任务需要 CPU 或处于不可中断等待，通常仍有余量。
- Load 约为 4：任务需求量接近 4 个逻辑 CPU 的规模，但仍需结合任务状态判断。
- Load 持续明显高于 4：可能存在 CPU 竞争，也可能有大量 D 状态任务。

这只是经验性初筛，不是严格的容量阈值。超线程、CPU 配额、虚拟化 steal time 和 I/O 等待都会影响判断。

查看 CPU 数量：

```bash
nproc
lscpu
```

容器环境还要注意：宿主机有多少核，不代表容器能使用多少 CPU。应同时检查 cgroup CPU quota / cpuset 限制。

## 3. CPU 使用率怎么看

常用工具：

```bash
top
mpstat -P ALL 1
vmstat 1
```

在 top 中常见 CPU 时间字段：

| 字段 | 含义 |
|---|---|
| us | 用户态执行时间 |
| sy | 内核态执行时间 |
| ni | 调整过 nice 优先级的用户态时间 |
| id | 空闲时间 |
| wa | I/O 等待时间 |
| st | 虚拟化环境中被宿主机抢占的时间 |

注意：wa 高表示 CPU 时间统计中存在 I/O wait，不应简单理解为 CPU 正在执行 I/O。st 高则需要关注虚拟化宿主机资源竞争。

## 4. 典型场景与判断

### 场景 A：Load 高，CPU 使用率也高

可能是 CPU 密集型任务造成竞争。

排查：

```bash
top -o %CPU
ps -eo pid,ppid,stat,pcpu,pmem,comm --sort=-pcpu | head
pidstat -u 1
```

重点确认高 CPU 进程是否属于预期业务，观察是否有异常循环、线程数暴涨或批处理任务重叠。

### 场景 B：Load 高，但 CPU 使用率不高

优先检查 D 状态任务和存储 I/O：

```bash
ps -eo pid,ppid,stat,wchan:24,comm | awk '$3 ~ /^D/'
iostat -xz 1
vmstat 1
```

关注磁盘延迟、队列长度、设备利用率和内核等待点。D 状态任务可能与磁盘、网络文件系统或驱动等待有关，不要直接认定为磁盘故障。

### 场景 C：CPU 使用率高，但 Load 不高

可能是少量线程持续占用 CPU，尤其在多核机器上，单个线程跑满一个核心时整体 CPU 百分比未必很高。

排查单核和线程：

```bash
mpstat -P ALL 1
top -H -p <PID>
pidstat -t -u -p <PID> 1
```

### 场景 D：CPU 看起来不高，但应用响应慢

继续检查：

- CPU quota 是否被限制或触发 throttling。
- 是否存在内存回收、Swap 或缺页压力。
- 是否等待磁盘、网络、锁或下游服务。
- 虚拟机是否存在 steal time。
- 应用线程池是否耗尽。

## 5. 一套可执行的排障顺序

1. `uptime`：记录 1/5/15 分钟负载。
2. `nproc`、`lscpu`：确认逻辑 CPU 数量和拓扑。
3. `top` 或 `mpstat -P ALL 1`：观察 CPU 时间分布及单核热点。
4. `ps`、`pidstat`：定位高 CPU 进程和线程。
5. `ps ... D`、`iostat -xz 1`：检查不可中断等待与 I/O。
6. 容器场景检查 cgroup CPU quota、throttling 和 cpuset。
7. 对照应用日志、请求延迟和变更时间线，验证根因。

## 6. 采集时要避免的误区

- 只截取一次 top 输出就下结论：瞬时采样可能错过尖峰。
- 把 Load Average 当成 CPU 百分比。
- 只看整机 CPU 平均值，忽略单核饱和。
- 把 wa 直接等同于磁盘故障。
- 在容器中只看宿主机核数，忽略 CPU 配额。
- 看到高负载就直接 kill 进程，未先确认进程归属和业务影响。

## 7. 小结

CPU 排障不是只找“哪个进程占 CPU”。应同时观察负载、CPU 时间分布、任务状态、I/O 和资源限制。Load 高 + CPU 高更像计算竞争；Load 高 + CPU 不高则要重点调查 D 状态和 I/O 等待。最终结论必须由连续采样和业务证据支撑。

## 参考资料

- [Linux proc_loadavg documentation](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html)
- [Linux top manual](https://man7.org/linux/man-pages/man1/top.1.html)
- [sysstat documentation](https://sysstat.github.io/)
