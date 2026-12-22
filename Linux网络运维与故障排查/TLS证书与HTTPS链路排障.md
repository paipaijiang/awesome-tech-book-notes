# TLS 证书与 HTTPS 链路排障

## HTTPS 链路
HTTPS 在 TCP（或特定场景下的 QUIC）之上建立 TLS 安全通道，再承载 HTTP。访问失败可能来自 DNS、路由、防火墙、SNI、证书链、协议版本、代理或应用层。

## 基础检查
可使用 openssl s_client -connect example.com:443 -servername example.com -showcerts 查看握手和证书链；使用 openssl x509 查看 subject、issuer 和有效期；使用 curl -vI 检查 HTTP 响应。目标应替换为授权检查的域名。

## 常见证书问题
- 证书过期或尚未生效：检查系统时间和有效期。
- 域名不匹配：检查 SAN，不要只看 Common Name。
- 证书链不完整：服务端需提供正确的中间证书链。
- SNI 不匹配：多站点场景需发送正确 server name。
- 客户端信任库过旧：确认根证书和企业代理证书策略。
- 主机时间错误：可能导致有效期校验失败。

## 分层定位
依次检查 DNS 解析、TCP 连通、TLS 握手、HTTP 状态码和应用鉴权。客户端代理、企业 TLS 检查设备、负载均衡和 Nginx 可能分别终止 TLS。明确每一段连接的证书由谁提供、在哪一跳校验、上游是否重新加密。

证书更新前确认 SAN、私钥匹配和完整链，并在测试环境验证。不要通过关闭证书校验或长期使用 curl -k 掩盖身份验证问题。