# Linux 用户账户与 sudo 审计实践

## 账户治理
服务账户应与人员账户分离，遵循最小权限。定期检查离职账户、过期账户、共享账户和长期未使用的 SSH key。

## 检查命令
```bash
getent passwd
getent group
lastlog
sudo -l -U <user>
grep -R '^[^#]' /etc/sudoers /etc/sudoers.d 2>/dev/null
```
查看 sudoers 时注意文件权限和敏感信息，修改应使用 visudo 校验语法。

## sudo 设计
优先授予明确命令，不使用宽泛的 ALL 规则。对脚本命令还要评估用户是否能修改脚本、参数是否可控，以及是否存在 shell escape。

## 审计
记录 sudo 调用、登录成功/失败、SSH key 变更和账户生命周期。审计日志应集中保存并限制篡改权限。

## 排障
权限不足时先确认实际用户、组、sudo 规则和 PAM 策略，不要直接切换 root 或扩大权限。

## 验收
用目标账户执行允许操作和禁止操作各一例，确认权限边界真实生效。