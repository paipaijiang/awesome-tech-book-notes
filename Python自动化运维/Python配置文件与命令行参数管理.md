# Python 配置文件与命令行参数管理

## 配置优先级
推荐默认值 → 配置文件 → 环境变量 → 命令行参数，优先级越高越能覆盖低优先级。密钥应来自环境变量或专用密钥管理服务，不应写入仓库。

## argparse 示例
```python
import argparse

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    if args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
```

## 设计建议
- 启动时校验必填项和数值范围。
- 输出脱敏后的有效配置，便于审计。
- 区分开发、测试和生产配置。
- 提供 dry-run，先展示计划动作。
- 失败时使用明确退出码。

## 排障
配置文件不存在、格式错误、环境变量未注入和相对路径错误是常见原因。建议启动日志记录配置来源与文件绝对路径，但不得打印密码或令牌。

## 验收
分别测试默认配置、覆盖优先级、非法值、缺失文件和敏感字段脱敏。