# TCP 连接建立与 SYN 队列溢出排查

## 两类队列
Linux TCP 监听端口涉及半连接请求队列和已完成握手等待 accept 的队列。两者压力过高时，客户端可能出现连接超时或拒绝。

## 采集命令
```bash
ss -lnt
ss -s
netstat -s | grep -i -E 'listen|overflow|drop'
nstat -az | grep -E 'Listen|Syncookies'
```
具体计数器名称随内核版本变化。

## 排查步骤
1. 确认目标端口监听和 backlog 配置。
2. 观察 SYN-RECV 数量及变化趋势。
3. 查看 listen overflow/drop 计数增量。
4. 检查应用 accept 速率、线程池和 CPU 调度。
5. 区分合法流量突增与异常 SYN 流量。

## 治理
优化应用 accept 能力和连接处理；合理配置 backlog 与系统上限；对入口做限流和防护。不要只调大队列而忽略应用消费能力。

## 验收
在受控压测下连接成功率、握手延迟和队列积压符合目标，内核丢弃计数不持续增长。