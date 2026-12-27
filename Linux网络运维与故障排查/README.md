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
