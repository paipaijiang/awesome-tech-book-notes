# SSH 批量巡检与安全执行

批量 SSH 可以减少重复登录，但也会放大误操作影响。本文只演示对明确列出的授权主机执行只读命令，并强调主机密钥校验、并发上限、超时和失败隔离。

## 1. 安全原则

- 目标主机来自明确维护清单，不扫描网段、不猜测地址。
- 使用专用低权限账号和 SSH Key，不在脚本中硬编码密码或私钥。
- 必须验证主机密钥，不能使用自动接受未知主机密钥的配置。
- 命令使用固定白名单，不直接拼接不可信输入。
- 限制并发和连接超时，避免集中登录冲击 SSH 服务。
- 先在测试环境验证，再按变更制度用于生产。

## 2. 安装依赖

示例使用 Paramiko：

```bash
python -m pip install "paramiko>=3,<5"
```

生产环境应锁定经过验证的依赖版本，并按组织要求使用可信软件源。

## 3. 主机清单

创建 `hosts.json`：

```json
[
  {"host": "192.0.2.10", "port": 22, "username": "ops"},
  {"host": "192.0.2.11", "port": 22, "username": "ops"}
]
```

示例 IP 属于文档保留地址，实际执行前请替换为授权主机。

## 4. 只读巡检脚本

保存为 `ssh_readonly_check.py`：

```python
from __future__ import annotations

import argparse
import json
import os
import shlex
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import paramiko

# 固定只读命令集合，不接受用户任意 shell 命令
COMMANDS = {
    "uptime": "uptime",
    "memory": "free -h",
    "disk": "df -h",
}


def check_host(item: dict, command_name: str, timeout: float) -> dict:
    host = item["host"]
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    # 未知主机密钥直接拒绝，要求管理员先通过可信渠道登记主机密钥
    client.set_missing_host_key_policy(paramiko.RejectPolicy())

    try:
        key_path = os.path.expanduser("~/.ssh/id_ed25519")
        client.connect(
            hostname=host,
            port=int(item.get("port", 22)),
            username=item["username"],
            key_filename=key_path,
            timeout=timeout,
            banner_timeout=timeout,
            auth_timeout=timeout,
            look_for_keys=False,
            allow_agent=True,
        )
        stdin, stdout, stderr = client.exec_command(
            COMMANDS[command_name], timeout=timeout
        )
        exit_code = stdout.channel.recv_exit_status()
        output = stdout.read().decode("utf-8", errors="replace").strip()
        error = stderr.read().decode("utf-8", errors="replace").strip()
        return {
            "host": host,
            "command": command_name,
            "exit_code": exit_code,
            "ok": exit_code == 0,
            "output": output,
            "error": error,
        }
    except Exception as exc:
        return {
            "host": host,
            "command": command_name,
            "exit_code": None,
            "ok": False,
            "output": "",
            "error": f"{type(exc).__name__}: {exc}",
        }
    finally:
        client.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", default="hosts.json")
    parser.add_argument("--command", choices=sorted(COMMANDS), default="uptime")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--timeout", type=float, default=5)
    args = parser.parse_args()

    if not 1 <= args.workers <= 10:
        parser.error("--workers 必须在 1 到 10 之间")
    if not 1 <= args.timeout <= 30:
        parser.error("--timeout 必须在 1 到 30 秒之间")

    inventory = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
    if not isinstance(inventory, list) or not inventory:
        parser.error("主机清单必须是非空 JSON 数组")
    if len(inventory) > 100:
        parser.error("单次最多允许 100 台主机，请拆分批次")

    required = {"host", "username"}
    for index, item in enumerate(inventory):
        if not isinstance(item, dict) or not required.issubset(item):
            parser.error(f"第 {index + 1} 条主机记录缺少 host/username")

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(check_host, item, args.command, args.timeout)
            for item in inventory
        ]
        for future in as_completed(futures):
            results.append(future.result())

    for result in sorted(results, key=lambda row: row["host"]):
        print(json.dumps(result, ensure_ascii=False))

    return 1 if any(not row["ok"] for row in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

运行：

```bash
python ssh_readonly_check.py --inventory hosts.json --command uptime --workers 3
```

## 5. 主机密钥准备

脚本调用 `load_system_host_keys()` 并拒绝未知主机。应由管理员通过可信渠道核对服务器指纹后，将主机公钥写入当前执行账号的 known_hosts。不要为了省事改成 AutoAddPolicy，否则可能失去对中间人攻击的防护。

示例脚本默认使用 `~/.ssh/id_ed25519`。若组织使用其他密钥路径，应通过安全配置调整，不要把密钥提交到仓库。

## 6. 生产化前还要补充

- 清单字段类型、端口范围、主机名格式和重复目标校验；
- 主机分组、维护窗口、审批记录和操作审计；
- 连接超时、命令超时和整批任务截止时间；
- 输出脱敏、结果落盘权限和日志保留策略；
- 跳板机、代理、密钥轮换和账号权限管理；
- 失败重试策略（只对可重试错误，且要限次、退避）；
- 单元测试和本地 SSH 测试环境。

Paramiko 的线程安全边界不应被假定为“一个 SSHClient 可被多个线程共享”。本例每个目标单独创建并关闭客户端。

## 7. 重要限制

SSH exec_command 通常通过远端 shell 执行命令。虽然本例命令来自固定白名单，仍应保持命令固定，不要将外部输入拼接进命令字符串。批量执行会放大影响，生产环境应先只读、少量、低并发验证。
