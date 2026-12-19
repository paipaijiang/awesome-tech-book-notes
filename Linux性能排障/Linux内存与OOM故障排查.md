# Linux 内存与 OOM 故障排查

内存问题不能只看 `free` 的 used 数字。Linux 会把空闲内存用于页缓存，必要时可以回收。排障时要区分内存压力、Swap 活动、进程 RSS、容器限制和 OOM Killer。

## 1. 先看整体内存

```bash
free -h
cat /proc/meminfo
vmstat 1 5
```

重点字段：

- **MemAvailable**：内核估算在不发生明显交换的情况下可供新应用使用的内存，比单看 MemFree 更有参考价值。
- **Cached / Buffers**：缓存相关内存，其中一部分可回收；不能简单把它们全部视为“浪费”。
- **Swap used**：表示当前有多少交换空间被占用，不代表此刻一定在频繁换页。
- **si / so**：`vmstat` 中的 swap in / swap out 速率，持续非零并伴随延迟可能说明内存压力。

`vmstat` 第一行通常是自启动以来的平均值，后续行才是采样间隔内的数据；分析时不要误读第一行。

## 2. 定位进程内存占用

```bash
ps -eo pid,ppid,user,comm,rss,vsz,%mem --sort=-rss | head -n 15
grep -E 'VmRSS|VmSize|VmSwap|Threads' /proc/<PID>/status
```

- **RSS**：当前驻留在物理内存中的页面近似值。
- **VSZ/VmSize**：进程虚拟地址空间大小，不等于实际物理内存占用。
- 多进程共享内存会让各进程 RSS 重复计数；需要精细归因时可进一步看 PSS（例如 `smaps_rollup`，权限和内核版本可能影响可用性）。

不要把多个进程 RSS 简单相加后当成整机真实内存消耗。

## 3. OOM Killer 证据

```bash
# 查看内核日志（权限和日志系统依发行版而定）
journalctl -k --since "2 hours ago" | grep -Ei 'oom|out of memory|killed process'
dmesg -T | grep -Ei 'oom|out of memory|killed process'
```

关注：
- OOM 发生时间与受影响进程 PID、名称；
- 被杀进程的内存信息；
- 当时节点可用内存和 Swap；
- 是否为全局 OOM，还是某个 cgroup/容器内存上限触发；
- 同时间是否有发布、流量突增、批处理或内存泄漏迹象。

日志中出现 OOM 相关字样是重要线索，但仍需结合具体事件上下文确认。

## 4. 容器与 cgroup 内存限制

容器看到的内存不一定等于宿主机全部内存。排查 Kubernetes 容器时同时检查：

```bash
kubectl describe pod <pod> -n <namespace>
kubectl top pod <pod> -n <namespace> --containers
kubectl get pod <pod> -n <namespace> -o yaml
```

重点看：
- 容器的 `resources.requests.memory` 与 `resources.limits.memory`；
- Pod 是否出现 `OOMKilled`、重启次数增加；
- 工作负载是否存在内存峰值，而不只是平均值；
- 节点是否同时有 MemoryPressure。

cgroup v1/v2 的内存统计文件路径和字段不同。不要在不了解节点版本的情况下直接套用固定路径或修改 cgroup 参数。

## 5. 常见误区

| 误区 | 更准确的理解 |
|---|---|
| MemFree 很低就是内存耗尽 | 应结合 MemAvailable、缓存回收能力和压力指标 |
| Swap 使用量高就一定正在抖动 | 需要看 si/so、延迟和持续趋势 |
| VSZ 很大就是物理内存泄漏 | VSZ 是虚拟地址空间 |
| OOM 一定是整台机器内存不够 | 也可能是容器/cgroup 限额 |
| 提高 limit 就能根治 | 可能掩盖泄漏或异常分配，需找增长来源 |

## 6. 建议排查顺序

1. 确认影响范围：单进程、单容器、单节点还是整个集群。
2. 记录故障时间，采集 free、vmstat、进程 RSS 和系统日志。
3. 对照发布、流量、定时任务和批处理时间线。
4. 若为容器，检查 cgroup 限额、OOMKilled 和节点 MemoryPressure。
5. 对 Java 等运行时应用，继续检查堆、非堆、直接内存和线程数。
6. 通过压测、堆分析或版本对比验证根因。
7. 调整资源配置前评估节点容量、调度影响和回滚方案。

## 7. 现场记录模板

- 主机/集群/命名空间：
- 故障时间与时区：
- 影响进程/容器：
- MemAvailable、Swap、si/so：
- 进程 RSS/PSS：
- OOM 日志与被杀进程：
- 容器 requests/limits：
- 发布和流量变化：
- 根因证据：
- 处置与恢复验证：

## 8. 安全提醒

不要在生产环境随意执行 `drop_caches`、关闭 Swap、调整 OOM 分数或提高容器 limit。这些操作可能造成缓存抖动、调度风险或掩盖根因。先采集证据，再走变更流程。
