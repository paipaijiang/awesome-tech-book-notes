# DNS 解析链路与缓存排障

## DNS 查询路径
应用可能先查本地缓存，再经过 NSS、/etc/hosts、配置的 resolver，最终访问递归 DNS。容器、宿主机和应用运行时的解析路径可能不同。

## 检查命令
```bash
cat /etc/resolv.conf
getent hosts example.com
dig example.com
dig @<dns-server> example.com A
```

## 排障步骤
1. 对比域名解析结果和 TTL。
2. 使用 getent 确认系统 NSS 的实际解析结果。
3. 指定 DNS 服务器查询，区分本地缓存和上游响应。
4. 检查 search domain、ndots、nameserver 和网络策略。
5. 对照不同节点、容器和时间窗口确认是否局部故障。

## 常见原因
记录变更未传播、负缓存、DNS 超时、解析器配置错误、CoreDNS 资源不足或上游递归异常。不要只用 ping 域名判断 DNS，ICMP 被禁并不代表解析失败。

## 变更注意
修改 resolver 配置前确认网络管理工具和容器运行时的配置来源；避免覆盖自动生成文件。记录变更前后解析结果和 TTL。