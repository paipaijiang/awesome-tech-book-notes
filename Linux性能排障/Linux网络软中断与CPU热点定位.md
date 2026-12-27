# Linux 网络软中断与 CPU 热点定位

## 现象
网络吞吐量不高但 CPU 使用率偏高，或单个 CPU 核心长期繁忙，可能与网卡中断、软中断处理、RSS 队列分布或包处理路径有关。

## 采集命令
```bash
cat /proc/softirqs
cat /proc/interrupts
mpstat -P ALL 1
sar -n DEV 1
ethtool -l <interface>
ethtool -S <interface>
```
命令输出字段依赖驱动和发行版，先确认网卡接口和队列信息。

## 分析方法
1. 对比 NET_RX、NET_TX 软中断计数增量，而非只看累计值。
2. 查看中断是否集中在少数 CPU。
3. 检查 RSS 队列数量和 CPU affinity。
4. 关联丢包、队列溢出、吞吐量与应用延迟。
5. 对照容器/虚拟机网络层，确认热点是否来自宿主机。

## 常见原因
队列数不足、流量哈希不均、单连接热点、驱动问题或包速率过高。吞吐量相同的情况下，小包 PPS 可能造成更高 CPU 开销。

## 注意
不要在生产环境直接修改 IRQ affinity 或网卡队列。先记录原值、评估影响并安排回滚；变更后用相同流量模型验证。