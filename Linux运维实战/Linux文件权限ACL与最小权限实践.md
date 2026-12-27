# Linux 文件权限、ACL 与最小权限实践

## 基础权限
传统权限由 owner、group 和 other 的读写执行位组成。目录的 x 表示可遍历，文件的 x 表示可执行；不能把目录和普通文件的权限含义混为一谈。

## 检查命令
```bash
id <user>
namei -l /path/to/file
getfacl /path/to/file
ls -ld /path/to/dir
```

## ACL 场景
当单一属组模型无法满足多个用户访问需求时，可使用 POSIX ACL。设置前先检查现有 ACL，修改后再次读取确认；注意默认 ACL 会影响新建子项。

## 最小权限
服务账户只授予所需目录和命令权限；密钥文件限制读取者；避免使用 777 或长期 root 运行应用。sudo 规则应限定命令和参数边界。

## 故障排查
Permission denied 时，从路径每一级目录、文件属主、ACL、挂载参数和 SELinux/AppArmor 策略逐层检查。不要仅凭 chmod 递归放宽权限。

## 验收
用服务实际运行账户执行最小读写测试，确认正常操作可用且越权访问被拒绝。