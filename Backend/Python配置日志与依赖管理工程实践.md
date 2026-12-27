# Python 配置、日志与依赖管理工程实践

## 1. 项目结构

脚本增长到多个模块时，应把配置、业务逻辑、外部调用和输出分开。小型运维项目可采用：

\`\`\`text
ops_tool/
├── app.py
├── config.py
├── checks.py
├── clients/
│   └── http_client.py
├── requirements.txt
└── tests/
    └── test_checks.py
\`\`\`

避免把所有逻辑堆进一个入口文件，也不必一开始就引入复杂框架。

## 2. 配置管理

推荐优先级：命令行参数覆盖环境变量，环境变量覆盖配置文件默认值。启动时校验超时、阈值、目标地址和并发数，发现配置错误应尽早失败。

- 环境差异通过配置文件或环境变量注入。
- 敏感凭据通过受控密钥管理或运行环境注入。
- 不提交 \`.env\`、密码、Token 或生产配置。
- 对目标地址设置白名单，避免误访问非授权系统。

## 3. 日志规范

使用标准库 \`logging\`，不要依赖大量 \`print\`。日志至少包含时间、级别、模块和消息；批量任务还应包含目标标识、耗时和结果状态。

\`\`\`python
import logging

logger = logging.getLogger(__name__)

def check_target(target: str) -> bool:
    logger.info("check_started target=%s", target)
    try:
        # 在此执行带超时的只读检查
        result = True
        logger.info("check_finished target=%s status=%s", target,
                    "ok" if result else "alert")
        return result
    except TimeoutError:
        logger.exception("check_timeout target=%s", target)
        raise
\`\`\`

不要记录密码、Token、完整请求头或未经脱敏的业务数据。异常日志保留堆栈，面向用户的错误信息避免泄露内部细节。

## 4. 依赖管理

- 使用虚拟环境隔离项目依赖。
- \`requirements.txt\` 记录直接依赖及合理版本范围。
- 生产部署使用经过测试的锁定版本或锁文件。
- 定期升级依赖并运行测试和安全扫描。
- 标准库能满足需求时，不必增加第三方包。

常用操作：

\`\`\`bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m pip freeze
\`\`\`

\`pip freeze\` 是当前环境的完整安装快照，不一定等于项目直接依赖清单。更新依赖前应在隔离环境验证。

## 5. 异常、退出码与测试

区分参数错误、目标异常和程序内部错误。批量任务即使部分目标失败，也应汇总结果，并按约定返回非零状态码。测试正常输入、边界值、超时、权限不足、文件不存在和外部依赖异常。

上线前确认运行用户权限、配置来源、日志位置、超时、并发上限、退出码、依赖版本和回滚方式。脚本默认只读；写操作必须有授权、审批和审计。
