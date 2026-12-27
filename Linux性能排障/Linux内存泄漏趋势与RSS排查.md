# Linux 内存泄漏趋势与 RSS 排查

## RSS 与缓存
RSS 表示进程当前驻留物理内存，不等于进程所有逻辑分配，也不能简单与系统 page cache 混为一谈。容器内还需区分进程 RSS、cgroup memory.current 和文件缓存。

## 采集命令
```bash
ps -o pid,rss,vsz,comm -p <pid>
cat /proc/<pid>/status
cat /proc/<pid>/smaps_rollup
cat /sys/fs/cgroup/memory.current
```
cgroup 路径和文件名因版本而异。

## 判断趋势
1. 在相近流量和负载下观察 RSS 是否持续增长。
2. 对比请求量、缓存大小、线程数和对象数量。
3. 区分启动预热、正常缓存增长和无界增长。
4. 检查 GC、堆外内存、mmap 和 native 分配。
5. 使用语言运行时工具或受控 profiling 定位分配来源。

## 风险控制
生产 heap dump 或内存分析可能造成暂停和磁盘压力，应评估影响并保护转储文件中的敏感数据。

## 验收
经过完整业务周期后内存曲线趋于稳定，峰值有余量，容器未触发 OOM。