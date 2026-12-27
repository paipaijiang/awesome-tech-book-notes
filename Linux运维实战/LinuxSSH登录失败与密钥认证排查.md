# Linux SSH 登录失败与密钥认证排查

## 排查前提
确认目标主机、用户名、来源 IP 和失败时间，避免在未确认身份的情况下修改 sshd 配置。

## 客户端诊断
```bash
ssh -vvv user@host
ssh-keygen -lf ~/.ssh/id_ed25519.pub
```

## 服务端检查
```bash
sshd -T
journalctl -u sshd --since "15 min ago"
ls -ld ~/.ssh
ls -l ~/.ssh/authorized_keys
```

## 常见原因
用户名错误、私钥与公钥不匹配、目录权限过宽、文件属主错误、算法策略不兼容、PAM/账户锁定或防火墙拦截。

## 安全注意
不要关闭密码认证或修改 PermitRootLogin 后立即断开唯一管理会话。先验证新会话可用，保留回滚通道；不要把私钥贴入工单。

## 验收
使用目标账户从批准来源登录成功，未授权来源仍被拒绝，审计日志记录完整。