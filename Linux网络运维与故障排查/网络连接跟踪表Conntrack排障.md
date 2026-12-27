# Linux Conntrack 连接跟踪表排障

## Conntrack 的作用
连接跟踪记录网络会话状态，常用于有状态防火墙、NAT 和容器网络。连接跟踪表接近上限时，新连接可能失败，即使 CPU 和带宽看起来正常。

## 检查命令
```bash
sysctl net.netfilter.nf_conntrack_count
sysctl net.netfilter.nf_conntrack_max
conntrack -S
```
工具和计数器可用性取决于内核模块与发行版。

## 排查步骤
1. 查看当前连接数与最大值的比例。
2. 观察 insert_failed、drop 等计数增量。
3. 按协议、源/目的地址和状态分析连接分布。
4. 检查短连接风暴、异常重试和连接未关闭。
5. 对照 NAT 网关、容器节点和防火墙日志。

## 治理
优先解决连接风暴和异常连接生命周期；必要时评估连接跟踪容量、超时和内存预算。不要只提高 nf_conntrack_max 而不评估内存。

## 验证
记录变更前后连接数、失败计数和新建连接成功率，并确认峰值流量下仍有安全余量。