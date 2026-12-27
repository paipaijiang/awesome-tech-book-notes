# Linux 上下文切换与运行队列分析

## 指标含义
上下文切换是 CPU 从一个执行上下文切换到另一个上下文。高切换量可能来自大量线程、锁竞争、频繁唤醒或 I/O；单看切换次数不能判断性能好坏。

## 采集命令
```bash
vmstat 1
pidstat -w 1
mpstat -P ALL 1
perf stat -e context-switches,cpu-migrations -p <pid> -- sleep 10
```

## 分析步骤
1. 比较系统级与进程级 voluntary/involuntary switches。
2. 检查线程数、运行队列和 CPU 利用率。
3. 关联锁等待、调度延迟和请求延迟。
4. 对热点线程进行受控 profiling。
5. 判断是线程过多、短任务过多还是锁竞争。

## 优化方向
合理设置线程池和队列，减少不必要唤醒；使用批处理降低调度开销；避免盲目增加线程数。

## 验收
对比吞吐量、P95 延迟、上下文切换、CPU 使用和线程数，确保没有把瓶颈转移到下游。