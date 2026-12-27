# Java 线程栈与 CPU 高占用定位

## 先定位进程和线程
```bash
top -H -p <java_pid>
ps -Lp <java_pid> -o pid,tid,pcpu,stat,comm --sort=-pcpu | head
```
找到高 CPU 线程 TID，将十进制 TID 转为十六进制，再在线程栈中查找 nid。

## 获取线程栈
```bash
jcmd <java_pid> Thread.print > threads.txt
# 或在评估影响后使用
jstack <java_pid> > threads.txt
```
将 `nid=0x...` 与高 CPU 线程对应，查看线程状态、调用栈和锁等待。

## 分析常见模式
- RUNNABLE 且重复出现在同一循环：可能存在忙循环或高频计算。
- BLOCKED：检查锁竞争和持锁线程。
- WAITING/TIMED_WAITING：结合业务判断是否为正常等待。
- 大量线程堆积在同一外部调用：检查下游延迟和线程池配置。

## 注意事项
线程栈是瞬时快照，建议间隔数秒采集多次对比。不要仅凭单次栈就认定根因。生产采集前评估命令开销和权限。

## 关联证据
将线程栈时间与 GC 日志、请求延迟、CPU、发布记录和下游监控对齐，形成可复核的证据链。