# Alert Correlation：Python 告警关联最小项目

一个用于学习告警去重、事件关联和 API 接入的 Python 项目。核心关联引擎仅依赖标准库；HTTP 服务使用 FastAPI，接收记录使用 SQLite。项目不连接真实监控平台，也不会执行生产操作。

## 功能

- 规范化告警标签并生成稳定 SHA-256 指纹；
- 使用 source_id 实现重复投递幂等；
- 按时间窗口筛选候选事件；
- 根据应用、资源、告警指纹和时间接近程度计算可解释分数；
- 最高分并列时拒绝自动合并，避免随意选择；
- 使用 unittest 验证关键行为。

## 环境

- Python 3.10+
- 核心引擎：仅 Python 标准库
- HTTP API：FastAPI + Uvicorn
- 持久化：SQLite（Python 内置 sqlite3）

安装 API 依赖：

```bash
pip install -r requirements.txt
```

## 目录

```text
alert-correlation/
├── README.md
├── requirements.txt
├── alert_correlation/
│   ├── app.py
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

## 启动 HTTP API

在本目录安装依赖后执行：

```bash
uvicorn alert_correlation.app:app --reload
```

- `GET /health`：健康检查
- `POST /alerts`：接收一条标准化告警
- `GET /incidents`：查询事件列表
- `GET /incidents/{incident_id}`：查询事件详情
- `http://127.0.0.1:8000/docs`：交互式接口文档

默认数据库文件为当前目录下的 `alert-correlation.db`，可通过 `ALERT_DB_PATH` 指定路径。服务启动时会按数据库写入顺序重放告警，恢复内存关联状态。Prometheus 原生 webhook 尚未适配，需要单独做字段映射。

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

这是单进程教学实现。SQLite 保存接收记录，但关联引擎仍在内存中，并在启动时通过重放恢复；多 worker 状态不共享，也没有完整的数据库事务一致性和并发协调。生产环境还需要数据库唯一约束、事务、并发控制、鉴权、限流、拓扑方向与有效期、规则版本、审计日志，以及人工合并/拆分能力。

本项目中的应用名和告警均为虚构示例。请勿直接接入生产环境。
