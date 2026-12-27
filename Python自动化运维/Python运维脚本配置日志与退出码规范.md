# Python 运维脚本配置、日志与退出码规范

## 1. 为什么要统一约定

脚本被 cron、systemd timer、流水线或自动化平台调用时，调用方通常只看到标准输出、标准错误和退出码。没有统一约定，就容易出现“脚本报错但任务显示成功”或“部分目标失败导致全部结果丢失”。

本文定义一套项目级约定，不是 Unix 全局标准：

| 退出码 | 含义 | 调度建议 |
|---|---|---|
| 0 | 执行完成且无异常 | 成功 |
| 1 | 检查完成，但发现目标告警 | 按业务决定是否告警 |
| 2 | 参数或配置错误 | 不自动重试 |
| 3 | 外部依赖不可用/采集失败 | 可按策略有限重试 |
| 4 | 未预期的内部错误 | 告警并保留堆栈 |

必须让脚本、运行手册和调度平台采用同一套语义。

## 2. 可运行的最小模板

\`\`\`python
import argparse
import logging
import sys
from typing import Sequence

EXIT_OK = 0
EXIT_ALERT = 1
EXIT_CONFIG = 2
EXIT_DEPENDENCY = 3
EXIT_INTERNAL = 4

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="只读运维检查示例")
    parser.add_argument("--target", required=True, help="检查目标")
    parser.add_argument("--timeout", type=float, default=5.0)
    return parser

def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.timeout <= 0 or args.timeout > 60:
        parser.error("--timeout 必须在 (0, 60] 范围内")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger = logging.getLogger("ops-check")

    try:
        logger.info("check_started target=%s timeout=%.1f", args.target, args.timeout)
        # 在此调用真实的只读检查逻辑；所有网络请求都必须设置超时。
        healthy = True
        if not healthy:
            logger.warning("check_alert target=%s", args.target)
            return EXIT_ALERT
        logger.info("check_finished target=%s status=ok", args.target)
        return EXIT_OK
    except TimeoutError:
        logger.exception("dependency_timeout target=%s", args.target)
        return EXIT_DEPENDENCY
    except Exception:
        logger.exception("unexpected_error target=%s", args.target)
        return EXIT_INTERNAL

if __name__ == "__main__":
    sys.exit(main())
\`\`\`

Python 3.10+ 支持上述联合类型写法；旧版本应调整类型注解。真实代码还应将外部依赖异常映射到明确的错误类型，不要把所有异常都误判为超时。

## 3. 参数与配置治理

- 用 \`argparse\` 声明必填项、默认值和帮助信息。
- 对超时、并发数、批次大小、阈值和目标数量做范围校验。
- 环境差异通过配置文件或环境变量注入，避免在代码中硬编码环境地址。
- 凭据使用受控密钥管理或运行环境注入，不放进命令行参数、仓库和日志。
- 对目标清单设置白名单，默认只读，避免脚本误操作非授权系统。

## 4. 日志字段建议

建议包含时间、级别、任务名、目标标识、耗时、结果状态和错误类型。批量任务应按目标记录结果，并在末尾汇总成功、告警、失败、跳过数量。

不要记录密码、Token、完整请求头或敏感业务参数。不要把 request_id、用户 ID 等高基数字段直接作为 Prometheus 标签；它们更适合留在日志或 Trace 中。

## 5. 部分失败处理

例如 100 个目标中 3 个超时，不应让前 97 个结果丢失。建议：
1. 每个目标独立捕获可预期异常。
2. 记录目标、错误类型和耗时。
3. 将失败目标写入结果汇总，必要时进入有限重试队列。
4. 任务结束时根据失败比例和业务等级决定退出码。
5. 保证重复执行不会重复产生副作用。

## 6. 测试清单

- 参数缺失、非法值和未知参数。
- 单个目标超时、全部目标超时。
- 部分目标失败，成功结果仍被保留。
- 凭据缺失或过期。
- 日志脱敏检查。
- Ctrl+C 中断后的清理行为。
- 每种退出码都能被调度平台正确识别。

建议使用单元测试验证业务函数，再用 CLI 集成测试验证真实退出码：

\`\`\`bash
python ops_check.py --target demo
echo $?
\`\`\`

Windows PowerShell 可用 \`$LASTEXITCODE\` 查看外部 Python 进程退出码。
