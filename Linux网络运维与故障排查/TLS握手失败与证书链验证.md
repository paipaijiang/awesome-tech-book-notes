# TLS 握手失败与证书链验证

## 常见失败点
证书过期、域名不匹配、缺少中间证书、客户端不信任 CA、协议/密码套件不兼容、SNI 配置错误或系统时间偏差。

## 检查命令
```bash
openssl s_client -connect example.com:443 -servername example.com -showcerts
openssl x509 -in cert.pem -noout -subject -issuer -dates
curl -Iv https://example.com/
```

## 排查顺序
1. 验证 DNS 和 TCP 443 连通性。
2. 检查证书 SAN、有效期和系统时间。
3. 查看服务端发送的完整证书链。
4. 指定 SNI 对比不同虚拟主机响应。
5. 检查客户端 TLS 版本和信任库。

## 证书轮换
采用新旧证书重叠窗口；先部署服务端链，再更新客户端信任；监控握手成功率。私钥不得上传到日志或工单。

## 验收
从实际客户端网络验证域名、证书链、协议协商和业务请求，而不只在服务器本机测试。