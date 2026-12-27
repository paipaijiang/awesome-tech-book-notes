# TLS 证书与 HTTPS 链路排障

> 目标：把 DNS、TCP、TLS、HTTP 和应用鉴权分层，避免把所有 HTTPS 错误都归因于“证书问题”。

## 1. HTTPS 请求经过什么

\`\`\`text
客户端
  │ DNS 解析
  ▼
目标 IP ── TCP 建连（或 QUIC）
  │ TLS ClientHello（含 SNI）
  ▼
服务端/负载均衡返回证书链并完成握手
  │ 加密 HTTP 请求
  ▼
网关/反向代理/应用
\`\`\`

链路上可能存在 CDN、WAF、企业代理、负载均衡和 Nginx。每个 TLS 终止点都可能使用不同证书；需要明确“客户端实际连接的是谁”。

## 2. 快速采集

将示例域名替换为已获授权检查的目标：

\`\`\`bash
# DNS
getent ahosts example.com

# TCP 端口
nc -vz example.com 443

# TLS 握手，显式指定 SNI
openssl s_client -connect example.com:443 \\
  -servername example.com -showcerts </dev/null

# HTTP 响应头与握手详情
curl -vI --connect-timeout 5 https://example.com/
\`\`\`

如果通过代理访问，记录代理配置；对比直连与代理路径时，必须确认两者都在授权范围内。

## 3. 检查证书字段

从证书文件查看主题、签发者、有效期和 SAN：

\`\`\`bash
openssl x509 -in server.crt -noout \\
  -subject -issuer -dates -ext subjectAltName
\`\`\`

需要关注：
- \`notBefore\` / \`notAfter\`：证书尚未生效或已过期。
- SAN：访问域名必须匹配 Subject Alternative Name。
- Issuer：签发者是否符合预期信任链。
- 中间证书：服务端是否提供完整链。
- 系统时间：客户端时间偏差可能导致有效期校验失败。

检查证书与私钥是否匹配时，应在安全环境中比较公钥摘要；不要把私钥内容贴到工单或聊天记录中。

## 4. 常见错误与判断

| 错误/现象 | 可能原因 | 下一步 |
|---|---|---|
| name mismatch | SAN 不包含访问域名 | 核对证书 SAN、访问域名和 SNI |
| unable to get local issuer | 中间证书缺失或客户端信任库问题 | 检查服务端链及客户端 CA |
| certificate has expired | 证书过期或系统时间错误 | 对照有效期和系统时间 |
| handshake failure | 协议、密码套件、客户端证书或策略不兼容 | 查看双方 TLS 配置和握手日志 |
| 连接超时 | DNS、路由、防火墙或服务监听 | 先验证解析和 TCP |
| TLS 正常但 HTTP 401/403 | 应用鉴权或网关策略 | 转查 Token、权限和路由策略 |

## 5. SNI 与多站点

同一 IP 可以承载多个 HTTPS 站点。客户端通过 SNI 告诉服务端期望访问的主机名。排查时要使用真实域名：

\`\`\`bash
openssl s_client -connect 203.0.113.10:443 \\
  -servername app.example.com </dev/null
\`\`\`

仅用 IP 访问可能得到默认站点证书，不能据此判断域名证书配置错误。

## 6. 证书更新发布流程

1. 核对域名、SAN、有效期、签发链和证书用途。
2. 在安全环境中确认证书与私钥匹配，保护私钥权限。
3. 在测试环境验证握手、完整链和业务请求。
4. 按变更流程部署，保留上一版本和回滚路径。
5. 从外部客户端验证实际证书指纹、有效期和 HTTP 健康状态。
6. 更新证书到期监控，提前告警并记录责任人。

不要通过长期使用 \`curl -k\`、关闭证书校验或信任未知 CA 来“修复”问题。这些操作会掩盖身份验证失败。
