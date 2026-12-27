# Linux 网络运维与故障排查

面向应用运维的网络基础检查工具与排障笔记。重点解决 DNS 解析、TCP 端口连通性、监听端口、连接状态和网络延迟问题。

## 文件

- [网络基础检查.sh](网络基础检查.sh)：检查主机名、路由、网卡地址、监听端口和常见网络命令。
- [TCP端口连通性检查.py](TCP端口连通性检查.py)：使用 TCP connect 检查目标地址端口是否可达，并记录耗时。
- [DNS解析检查.py](DNS解析检查.py)：检查域名解析结果和解析耗时。
- [网络排障命令与案例.md](网络排障命令与案例.md)：常见命令解释与逐层排障案例。
- [TCP连接状态与故障定位.md](TCP连接状态与故障定位.md)：SYN、ESTABLISHED、CLOSE-WAIT、TIME-WAIT 与分层诊断。

## 快速使用

```bash
bash 网络基础检查.sh
python3 TCP端口连通性检查.py example.com 443
python3 DNS解析检查.py example.com
```

Windows PowerShell 可使用 `python` 代替 `python3`。脚本使用 Python 标准库，无需 pip 安装依赖。

## 重要说明

- TCP connect 成功只说明当前网络路径上的 TCP 连接建立成功，不代表应用接口正常或业务交易成功。
- DNS 查询使用系统解析器，结果可能受到 hosts、缓存、搜索域和企业 DNS 策略影响。
- 网络检查可能被防火墙、安全组、代理或访问控制策略影响。
- 只对自己有权限检查的主机和端口执行探测；不要扫描无关网段或第三方系统。
- 脚本以诊断为目的，不修改路由、防火墙或网卡配置。


## 补充专题
- [TLS 证书与 HTTPS 链路排障](./TLS证书与HTTPS链路排障.md)：DNS、TCP、SNI、证书链、代理和 HTTP 分层定位。


## 新增专题
- [tcpdump 抓包与网络分层诊断](./tcpdump抓包与网络分层诊断.md)：过滤表达式、TCP 现象识别、抓包边界和敏感数据保护。

## 本目录文章索引（15 篇）

- [DNS解析链路与缓存排障](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/DNS%E8%A7%A3%E6%9E%90%E9%93%BE%E8%B7%AF%E4%B8%8E%E7%BC%93%E5%AD%98%E6%8E%92%E9%9A%9C.md)
- [HTTP状态码与反向代理故障定位](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/HTTP%E7%8A%B6%E6%80%81%E7%A0%81%E4%B8%8E%E5%8F%8D%E5%90%91%E4%BB%A3%E7%90%86%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D.md)
- [HTTP长连接KeepAlive与连接池排障](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/HTTP%E9%95%BF%E8%BF%9E%E6%8E%A5KeepAlive%E4%B8%8E%E8%BF%9E%E6%8E%A5%E6%B1%A0%E6%8E%92%E9%9A%9C.md)
- [IPv4路由策略与多网卡回程路径排查](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/IPv4%E8%B7%AF%E7%94%B1%E7%AD%96%E7%95%A5%E4%B8%8E%E5%A4%9A%E7%BD%91%E5%8D%A1%E5%9B%9E%E7%A8%8B%E8%B7%AF%E5%BE%84%E6%8E%92%E6%9F%A5.md)
- [TCP连接建立与SYN队列溢出排查](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/TCP%E8%BF%9E%E6%8E%A5%E5%BB%BA%E7%AB%8B%E4%B8%8ESYN%E9%98%9F%E5%88%97%E6%BA%A2%E5%87%BA%E6%8E%92%E6%9F%A5.md)
- [TCP连接状态与故障定位](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/TCP%E8%BF%9E%E6%8E%A5%E7%8A%B6%E6%80%81%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D.md)
- [TCP重传丢包与MTU问题定位](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/TCP%E9%87%8D%E4%BC%A0%E4%B8%A2%E5%8C%85%E4%B8%8EMTU%E9%97%AE%E9%A2%98%E5%AE%9A%E4%BD%8D.md)
- [TLS握手失败与证书链验证](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/TLS%E6%8F%A1%E6%89%8B%E5%A4%B1%E8%B4%A5%E4%B8%8E%E8%AF%81%E4%B9%A6%E9%93%BE%E9%AA%8C%E8%AF%81.md)
- [TLS证书与HTTPS链路排障](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/TLS%E8%AF%81%E4%B9%A6%E4%B8%8EHTTPS%E9%93%BE%E8%B7%AF%E6%8E%92%E9%9A%9C.md)
- [tcpdump抓包与网络分层诊断](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/tcpdump%E6%8A%93%E5%8C%85%E4%B8%8E%E7%BD%91%E7%BB%9C%E5%88%86%E5%B1%82%E8%AF%8A%E6%96%AD.md)
- [端口监听与防火墙规则排查](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/%E7%AB%AF%E5%8F%A3%E7%9B%91%E5%90%AC%E4%B8%8E%E9%98%B2%E7%81%AB%E5%A2%99%E8%A7%84%E5%88%99%E6%8E%92%E6%9F%A5.md)
- [网络抓包过滤与TCP会话重组](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/%E7%BD%91%E7%BB%9C%E6%8A%93%E5%8C%85%E8%BF%87%E6%BB%A4%E4%B8%8ETCP%E4%BC%9A%E8%AF%9D%E9%87%8D%E7%BB%84.md)
- [网络排障命令与案例](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/%E7%BD%91%E7%BB%9C%E6%8E%92%E9%9A%9C%E5%91%BD%E4%BB%A4%E4%B8%8E%E6%A1%88%E4%BE%8B.md)
- [网络故障变更回溯与证据采集](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/%E7%BD%91%E7%BB%9C%E6%95%85%E9%9A%9C%E5%8F%98%E6%9B%B4%E5%9B%9E%E6%BA%AF%E4%B8%8E%E8%AF%81%E6%8D%AE%E9%87%87%E9%9B%86.md)
- [网络连接跟踪表Conntrack排障](Linux%E7%BD%91%E7%BB%9C%E8%BF%90%E7%BB%B4%E4%B8%8E%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5/%E7%BD%91%E7%BB%9C%E8%BF%9E%E6%8E%A5%E8%B7%9F%E8%B8%AA%E8%A1%A8Conntrack%E6%8E%92%E9%9A%9C.md)
