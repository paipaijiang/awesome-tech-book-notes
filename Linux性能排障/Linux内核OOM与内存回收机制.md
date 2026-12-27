# Linux 内核 OOM 与内存回收机制

## 先理解内存
Linux 会利用空闲内存作为页缓存，因此 free 较低不一定代表内存耗尽。应结合 available、swap、PSI、cgroup 限制和 OOM 日志判断。

## 采集命令
```bash
free -h
vmstat 1 10
cat /proc/meminfo
cat /proc/pressure/memory
journalctl -k --since "30 min ago" | grep -i -E 'oom|killed process'
```

## OOM 排查
1. 确认是否发生内核 OOM 或 cgroup OOM。
2. 找到被杀进程、内存使用和 oom_score_adj。
3. 检查容器 memory limit 与工作集峰值。
4. 对比流量、批任务和发布变更。
5. 检查是否存在内存泄漏或缓存无界增长。

## 内存回收
回收页缓存、压缩内存或使用 swap 都会带来不同延迟成本。关注 major fault、swap in/out 和 memory PSI，而不是只看总内存占用。

## 治理
为服务设置合理 requests/limits，给突发峰值留余量；对缓存设置上限；通过持续曲线识别泄漏。不要仅通过提高 limit 掩盖无界增长。