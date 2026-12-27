# Alert Correlation：Python 告警关联最小项目

一个用于学习告警去重、事件关联和 API 接入的 Python 项目。核心关联引擎仅依赖标准库；HTTP 服务使用 FastAPI，接收记录使用 SQLite。项目不连接真实监控平台，也不会执行生产操作。

## 功能

- 规范化告警标签并生成稳定 SHA-256 指纹；
- 使用 source_id 实现重复投递幂等；
- 按时间窗口筛选候选事件；
- 根据应用、资源、告警指纹和时间接近程度计算可解释分数；
- 最高分并列时拒绝自动合并，避免随意选择；
- 提供 Alertmanager webhook 适配器，把 firing 告警映射为统一 Alert；
- 对 resolved 通知单独计数，不伪装成新告警，也不擅自关闭事件；
- 单条告警格式错误时保留同批次其他有效告警；
- 使用 unittest 验证核心逻辑、API 和 webhook 映射。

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
│   ├── engine.py
│   └── prometheus_webhook.py
└── tests/
    ├── test_engine.py
    ├── test_api.py
    └── test_prometheus_webhook.py
```

## 快速开始

在本目录执行：

```bash
python -m unittest discover -s tests -v
```

## 启动 HTTP API

安装依赖后执行：

```bash
uvicorn alert_correlation.app:app --reload
```

- `GET /health`：健康检查
- `POST /alerts`：接收一条标准化告警
- `GET /incidents`：查询事件列表
- `GET /incidents/{incident_id}`：查询事件详情
- `http://127.0.0.1:8000/docs`：交互式接口文档

默认数据库文件为当前目录下的 `alert-correlation.db`，可通过 `ALERT_DB_PATH` 指定路径。服务启动时会按数据库写入顺序重放告警，恢复内存关联状态。

## 接入 Prometheus Alertmanager

当前 API 的 `POST /alerts` 接收项目定义的统一 JSON，并不是 Alertmanager 原生 webhook。适配器已经独立实现，调用方可在 webhook 路由中先转换，再逐条交给关联引擎：

```python
from alert_correlation.prometheus_webhook import parse_alertmanager_webhook

batch = parse_alertmanager_webhook(request_json)
for alert in batch.alerts:
    result = engine.process(alert)

# batch.errors 应写入采集错误日志或死信队列
# batch.resolved_count 只表示收到的恢复通知数量
```

字段映射规则：

| Alertmanager 字段 | 统一模型字段 | 说明 |
|---|---|---|
| `alerts[].labels.appid` / `app_id` / `service` | `app_id` | 按顺序回退 |
| `labels.instance` / `pod` / `container` / `namespace` | `resource` | 资源定位字段 |
| `labels.alertname` | `alert_name` | 告警规则名称 |
| `startsAt` | `starts_at` | 必须带时区 |
| `fingerprint` + `startsAt` | `source_id` | 用于重复投递幂等 |

示例：

```python
batch = parse_alertmanager_webhook(payload)
print("有效告警：", len(batch.alerts))
print("恢复通知：", batch.resolved_count)
print("格式错误：", batch.errors)
```

### 为什么不直接把 resolved 当成新告警？

Alertmanager 的 resolved 表示同一告警实例已恢复。当前 `Alert` 模型和关联引擎只处理告警触发及事件归属，没有实现告警实例状态更新、事件关闭和迟到恢复通知处理。因此适配器只统计 resolved 数量，避免把恢复通知错误地创建成一条新的 firing 事件。生产接入必须补充 alert instance 状态表，并按 fingerprint 及生命周期时间更新状态。

### 接入前必须确认的标签

不同团队的 Prometheus 标签约定可能不同。若实际环境使用 `application`、`app` 或其他标签名，应显式修改映射表，不要静默猜测。没有应用标识或资源标识的告警会进入 errors，等待补充映射规则。

## 重要边界

这是单进程教学实现。SQLite 保存接收记录，但关联引擎仍在内存中，并在启动时通过重放恢复；多 worker 状态不共享，也没有完整的数据库事务一致性和并发协调。生产环境还需要数据库唯一约束、事务、并发控制、鉴权、限流、租户隔离、告警恢复状态、拓扑方向与有效期、规则版本、审计日志，以及人工合并/拆分能力。

本项目中的应用名和告警均为虚构示例。请勿直接接入生产环境。
