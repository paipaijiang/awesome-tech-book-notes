# TCP 重传、丢包与 MTU 问题定位

## 现象
吞吐量下降、请求偶发超时、长连接卡顿可能与丢包、重传、拥塞或 MTU 不匹配有关。单次 ping 成功不能证明业务链路正常。

## 采集命令
```bash
ss -ti
ip -s link
ip route get <destination>
tracepath <destination>
tcpdump -i <interface> -nn 'host <ip> and tcp'
```

## 分析方法
1. 检查接口 RX/TX errors、drops 和队列丢弃。
2. 用 ss 查看 TCP 重传和拥塞信息。
3. 在授权范围内抓取双向报文，确认重传、重复 ACK 和 RST。
4. 检查路径 MTU、隧道封装和防火墙策略。
5. 比较同主机不同目的地址的表现，缩小故障域。

## MTU 注意
路径中存在 VPN、VXLAN 或其他隧道时，有效 MTU 可能小于物理接口 MTU。不要盲目调大 MTU；应结合路径和封装开销验证。

## 安全
抓包可能包含业务数据，应限制过滤条件、采集时长、文件权限和保存期限，并遵守授权要求。