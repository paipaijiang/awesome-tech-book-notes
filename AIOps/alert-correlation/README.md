# Alert Correlation：Python 告警关联最小项目

一个仅依赖 Python 标准库的告警去重与关联教学项目。用于理解告警进入事件中心前的基础处理，不连接真实监控平台，也不会执行生产操作。

## 功能

- 规范化告警标签并生成稳定 SHA-256 指纹；
- 使用 source_id 实现重复投递幂等；
- 按时间窗口筛选候选事件；
- 根据应用、资源、告警指纹和时间接近程度计算可解释分数；
- 最高分并列时拒绝自动合并，避免随意选择；
- 使用 unittest 验证关键行为。

## 环境

- Python 3.10+
- 无第三方依赖

## 目录

```text
alert-correlation/
├── README.md
├── alert_correlation/
│   ├── __init__.py
│   ├── models.py
│   ├── fingerprint.py
│   └── engine.py
└── tests/
    └── test_engine.py
```

## 快速开始

在本目录执行：

```bash
python -m unittest discover -s tests -v
```

## 最小使用示例

```python
from datetime import datetime, timezone

from alert_correlation.engine import CorrelationEngine
from alert_correlation.models import Alert

engine = CorrelationEngine(window_seconds=600, threshold=45)

alert = Alert(
    source_id="prometheus-alert-001",
    app_id="order-api",
    resource="pod/order-api-7d9",
    alert_name="CPU_HIGH",
    starts_at=datetime.now(timezone.utc),
    labels={"severity": "critical", "cluster": "prod-a"},
)

result = engine.process(alert)
print(result.action, result.incident.incident_id, result.reasons)
```

## 结果动作

- `CREATED`：创建新事件；
- `JOINED`：关联到已有事件；
- `DUPLICATE`：相同 source_id 的重复投递，返回原事件；
- `AMBIGUOUS`：多个候选事件最高分并列，不自动合并。

## 重要边界

这是单进程、内存版教学实现。生产环境需要数据库唯一约束、事务或分布式锁、事件持久化、并发控制、拓扑方向与有效期、规则版本、审计日志，以及人工合并/拆分能力。内存字典不能替代数据库幂等。

本项目中的应用名和告警均为虚构示例。请勿直接接入生产环境。
