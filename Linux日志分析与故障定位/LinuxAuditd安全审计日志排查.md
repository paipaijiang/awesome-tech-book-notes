# Linux auditd 安全审计日志排查

## auditd 的用途
auditd 可记录系统调用、账户活动和安全策略相关事件，帮助追踪敏感文件访问、权限变更和身份行为。

## 检查命令
```bash
systemctl status auditd
auditctl -s
ausearch -m USER_LOGIN --start recent
aureport --summary
```
命令选项与日志后端因发行版版本而异。

## 排查步骤
1. 确认 auditd 服务运行和 backlog 状态。
2. 按时间、事件类型、用户和 key 查询。
3. 通过事件序列号关联同一事件的多条记录。
4. 检查规则是否覆盖目标文件或系统调用。
5. 对照 sudo、SSH、PAM 和应用日志建立时间线。

## 治理
审计规则应聚焦高价值行为，避免规则过多导致日志洪泛。日志需集中保存、限制修改权限并设置保留策略。

## 验收
执行受控测试操作，确认审计事件完整、字段可解释、告警触发准确且不会泄露敏感内容。