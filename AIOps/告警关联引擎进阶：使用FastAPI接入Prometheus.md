# 告警关联引擎进阶：使用 FastAPI 接入 Prometheus

> 本文承接告警关联算法实战，把 Python 规则引擎包装成 HTTP 服务，增加 SQLite 持久化，并演示如何读取 Prometheus 当前活动告警。所有应用和数据均为虚构示例。

> **版本说明：** 本文是一份独立的单文件教学 PoC，包含 Prometheus 活动告警拉取示例；它与仓库中的模块化项目 `AIOps/alert-correlation/` 不是同一份代码。模块化项目目前提供标准化告警接收、SQLite 重放恢复和事件查询，尚未实现本文的 `/prometheus/import` 适配器。请按所选版本的目录结构和接口使用，不要混合复制代码。

## 一、这一篇要做什么？

上一章的关联算法只能在脚本中调用。真实平台通常通过 HTTP API 交换数据。本章实现一个本地服务：

\`\`\`mermaid
flowchart TD
 A[Prometheus] --> B[Prometheus 适配器]
 C[其他告警来源] --> D[FastAPI 接口]
 B --> D
 D --> E[字段校验与标准化]
 E --> F[幂等与告警关联]
 F --> G[(SQLite)]
 G --> H[事件列表 API]
 G --> I[事件详情 API]
\`\`\`

接口清单：

| 接口 | 用途 |
|---|---|
| GET / | 健康检查 |
| POST /alerts | 接收一条标准化告警 |
| GET /incidents | 查询事件列表 |
| GET /incidents/{incident_id} | 查询事件详情 |
| POST /prometheus/import | 拉取 Prometheus 当前活动告警 |

这是单机教学 PoC，不是生产级高可用服务。

## 二、先理解 API、FastAPI 和数据库

**API** 可以理解为服务窗口：调用方按约定提交数据，服务处理后返回结果。

**FastAPI** 是 Python Web 框架，负责定义 HTTP 接口、校验请求格式和生成接口文档。

**数据库** 负责保存处理结果。上一章把事件放在 Python 列表中，程序重启后数据就消失了。本章用 Python 自带的 SQLite 保存事件和告警。

## 三、创建项目

目录结构：

\`\`\`text
aiops-alert-api/
├── app.py
└── requirements.txt
\`\`\`

建议 Python 3.10 或更高版本。

Windows PowerShell：

\`\`\`powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
\`\`\`

Linux：

\`\`\`bash
python3 -m venv .venv
source .venv/bin/activate
\`\`\`

在 requirements.txt 中写入：

\`\`\`text
fastapi
uvicorn[standard]
requests
\`\`\`

安装依赖：

\`\`\`bash
python -m pip install -r requirements.txt
\`\`\`

- FastAPI：定义接口；
- Uvicorn：启动 Web 服务；
- Requests：访问 Prometheus HTTP API；
- sqlite3：Python 标准库，保存数据。

## 四、统一告警数据格式

不要让关联算法直接理解 Prometheus、CAT 或其他监控平台的全部原始字段。先统一成一种内部格式：

\`\`\`json
{
  "alert_id": "demo-alert-001",
  "app": "order-api",
  "resource": "host:server-01",
  "alert_name": "CPU_HIGH",
  "description": "CPU 使用率超过 90%",
  "severity": "critical",
  "starts_at": "2026-12-17T10:00:00Z"
}
\`\`\`

| 字段 | 含义 |
|---|---|
| alert_id | 来源告警的稳定唯一编号 |
| app | 应用标识，后续可映射为 appid |
| resource | 主机、容器、Pod 等资源 |
| alert_name | 标准化告警名称 |
| description | 告警描述 |
| severity | 告警级别 |
| starts_at | 告警实际发生时间 |

alert_id 必须稳定。轮询接口可能重复返回同一条活动告警，如果每次生成随机编号，就无法识别重复数据。优先使用来源系统 ID；没有时再根据规则名、标签、资源和开始时间生成确定性 ID。

## 五、编写 FastAPI 服务

下面把接口、关联逻辑和 SQLite 放在一个文件里，先理解完整链路。项目变大后再拆分模块。

将下面代码保存为 app.py：

\`\`\`python
from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import closing
from typing import Optional
import hashlib
import json
import os
import sqlite3

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).resolve().parent / "aiops_demo.db"
TIME_WINDOW_MINUTES = 10
ASSOCIATION_THRESHOLD = 45

# 虚构拓扑，仅用于本地演示。
TOPOLOGY = {
    "web-portal": {"order-api"},
    "order-api": {"web-portal", "payment-api", "inventory-api"},
    "payment-api": {"order-api"},
    "inventory-api": {"order-api"},
}

app = FastAPI(title="AIOps Alert Correlation Demo", version="1.0.0")


class AlertIn(BaseModel):
    alert_id: str = Field(min_length=1, max_length=200)
    app: str = Field(min_length=1, max_length=200)
    resource: str = Field(min_length=1, max_length=300)
    alert_name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    severity: str = Field(default="warning", max_length=30)
    starts_at: datetime


def to_utc(value: datetime) -> datetime:
    # 教学约定：没有时区的时间按 UTC 处理。
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def make_fingerprint(alert: AlertIn) -> str:
    raw = "|".join([
        alert.app.strip().lower(),
        alert.resource.strip().lower(),
        alert.alert_name.strip().lower(),
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def topology_related(app_a: str, app_b: str) -> bool:
    return (
        app_a == app_b
        or app_b in TOPOLOGY.get(app_a, set())
        or app_a in TOPOLOGY.get(app_b, set())
    )


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with closing(get_db()) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS incidents (
            incident_id TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS alerts (
            alert_id TEXT PRIMARY KEY,
            incident_id TEXT NOT NULL,
            app TEXT NOT NULL,
            resource TEXT NOT NULL,
            alert_name TEXT NOT NULL,
            description TEXT NOT NULL,
            severity TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            starts_at TEXT NOT NULL,
            received_at TEXT NOT NULL,
            association_score INTEGER NOT NULL,
            association_reasons TEXT NOT NULL,
            FOREIGN KEY (incident_id) REFERENCES incidents(incident_id)
        );
        CREATE INDEX IF NOT EXISTS idx_alerts_incident
        ON alerts(incident_id);
        CREATE INDEX IF NOT EXISTS idx_incidents_status_time
        ON incidents(status, last_seen_at);
        """)
        conn.commit()


@app.on_event("startup")
def startup():
    init_db()


def calculate_score(alert, fingerprint, old_alerts):
    if not old_alerts:
        return 0, []

    score = 0
    reasons = []
    old_apps = {row["app"] for row in old_alerts}
    old_resources = {row["resource"] for row in old_alerts}
    old_fingerprints = {row["fingerprint"] for row in old_alerts}

    if alert.app in old_apps:
        score += 30
        reasons.append("同一个应用")

    if alert.resource in old_resources:
        score += 25
        reasons.append("同一个资源")

    if any(topology_related(alert.app, name) for name in old_apps):
        score += 20
        reasons.append("应用之间存在拓扑邻接关系")

    if fingerprint in old_fingerprints:
        score += 15
        reasons.append("告警指纹相同")

    new_time = to_utc(alert.starts_at)
    latest_time = max(datetime.fromisoformat(row["starts_at"]) for row in old_alerts)
    delta = abs(new_time - to_utc(latest_time))

    if delta <= timedelta(minutes=2):
        score += 10
        reasons.append("时间间隔不超过 2 分钟")
    elif delta <= timedelta(minutes=TIME_WINDOW_MINUTES):
        score += 5
        reasons.append(f"时间间隔不超过 {TIME_WINDOW_MINUTES} 分钟")

    return score, reasons


def process_alert(alert: AlertIn):
    starts_at = to_utc(alert.starts_at).isoformat()
    received_at = datetime.now(timezone.utc).isoformat()
    fingerprint = make_fingerprint(alert)

    with closing(get_db()) as conn:
        try:
            # 先取得 SQLite 写锁，减少并发请求同时创建事件的竞争。
            conn.execute("BEGIN IMMEDIATE")

            duplicate = conn.execute(
                "SELECT incident_id FROM alerts WHERE alert_id = ?",
                (alert.alert_id,),
            ).fetchone()

            if duplicate:
                conn.commit()
                return {
                    "alert_id": alert.alert_id,
                    "incident_id": duplicate["incident_id"],
                    "action": "DUPLICATE",
                    "score": None,
                    "reasons": ["alert_id 已处理，本次按幂等请求返回"],
                }

            event_time = datetime.fromisoformat(starts_at)
            lower = (event_time - timedelta(minutes=TIME_WINDOW_MINUTES)).isoformat()
            upper = (event_time + timedelta(minutes=TIME_WINDOW_MINUTES)).isoformat()

            candidates = conn.execute(
                """
                SELECT incident_id FROM incidents
                WHERE status = 'OPEN'
                  AND last_seen_at >= ?
                  AND last_seen_at <= ?
                ORDER BY last_seen_at DESC
                """,
                (lower, upper),
            ).fetchall()

            best = None
            for candidate in candidates:
                old_alerts = conn.execute(
                    """
                    SELECT app, resource, fingerprint, starts_at
                    FROM alerts WHERE incident_id = ?
                    """,
                    (candidate["incident_id"],),
                ).fetchall()

                score, reasons = calculate_score(alert, fingerprint, old_alerts)
                if best is None or score > best["score"]:
                    best = {
                        "incident_id": candidate["incident_id"],
                        "score": score,
                        "reasons": reasons,
                    }

            if best and best["score"] >= ASSOCIATION_THRESHOLD:
                incident_id = best["incident_id"]
                action = "JOINED"
                score = best["score"]
                reasons = best["reasons"]
                conn.execute(
                    """
                    UPDATE incidents
                    SET last_seen_at = CASE
                        WHEN last_seen_at < ? THEN ?
                        ELSE last_seen_at
                    END
                    WHERE incident_id = ?
                    """,
                    (starts_at, starts_at, incident_id),
                )
            else:
                total = conn.execute(
                    "SELECT COUNT(*) AS total FROM incidents"
                ).fetchone()["total"]
                incident_id = f"INC-{total + 1:06d}"
                action = "CREATED"
                score = 0
                reasons = ["没有达到关联阈值的活动事件，创建新事件"]
                conn.execute(
                    """
                    INSERT INTO incidents(
                        incident_id, status, created_at, last_seen_at
                    ) VALUES (?, 'OPEN', ?, ?)
                    """,
                    (incident_id, starts_at, starts_at),
                )

            conn.execute(
                """
                INSERT INTO alerts(
                    alert_id, incident_id, app, resource, alert_name,
                    description, severity, fingerprint, starts_at,
                    received_at, association_score, association_reasons
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alert.alert_id, incident_id, alert.app, alert.resource,
                    alert.alert_name, alert.description, alert.severity,
                    fingerprint, starts_at, received_at, score,
                    json.dumps(reasons, ensure_ascii=False),
                ),
            )
            conn.commit()

            return {
                "alert_id": alert.alert_id,
                "incident_id": incident_id,
                "action": action,
                "score": score,
                "reasons": reasons,
            }
        except Exception:
            conn.rollback()
            raise


@app.get("/")
def health():
    return {"service": "AIOps Alert Correlation Demo", "status": "ok"}


@app.post("/alerts")
def receive_alert(alert: AlertIn):
    try:
        return process_alert(alert)
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail=f"数据库处理失败：{exc}")


@app.get("/incidents")
def list_incidents(status: Optional[str] = "OPEN", limit: int = 50):
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit 必须在 1 到 200 之间")

    with closing(get_db()) as conn:
        if status:
            rows = conn.execute(
                """
                SELECT i.incident_id, i.status, i.created_at, i.last_seen_at,
                       COUNT(a.alert_id) AS alert_count
                FROM incidents i
                LEFT JOIN alerts a ON a.incident_id = i.incident_id
                WHERE i.status = ?
                GROUP BY i.incident_id
                ORDER BY i.last_seen_at DESC
                LIMIT ?
                """,
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT i.incident_id, i.status, i.created_at, i.last_seen_at,
                       COUNT(a.alert_id) AS alert_count
                FROM incidents i
                LEFT JOIN alerts a ON a.incident_id = i.incident_id
                GROUP BY i.incident_id
                ORDER BY i.last_seen_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

    return {"items": [dict(row) for row in rows]}


@app.get("/incidents/{incident_id}")
def incident_detail(incident_id: str):
    with closing(get_db()) as conn:
        incident = conn.execute(
            "SELECT * FROM incidents WHERE incident_id = ?",
            (incident_id,),
        ).fetchone()

        if not incident:
            raise HTTPException(status_code=404, detail="事件不存在")

        alerts = conn.execute(
            """
            SELECT alert_id, app, resource, alert_name, description,
                   severity, fingerprint, starts_at, received_at,
                   association_score, association_reasons
            FROM alerts WHERE incident_id = ?
            ORDER BY starts_at
            """,
            (incident_id,),
        ).fetchall()

    return {
        "incident": dict(incident),
        "alerts": [
            {
                **dict(row),
                "association_reasons": json.loads(row["association_reasons"]),
            }
            for row in alerts
        ],
    }


@app.post("/prometheus/import")
def import_prometheus_alerts():
    prometheus_url = os.getenv("PROMETHEUS_URL", "").rstrip("/")
    if not prometheus_url:
        raise HTTPException(
            status_code=400,
            detail="未设置 PROMETHEUS_URL，请先配置测试 Prometheus 地址",
        )

    try:
        response = requests.get(
            f"{prometheus_url}/api/v1/alerts",
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail=f"Prometheus 请求失败：{exc}")
    except ValueError:
        raise HTTPException(status_code=502, detail="Prometheus 返回的不是合法 JSON")

    if payload.get("status") != "success":
        raise HTTPException(status_code=502, detail="Prometheus API 返回非 success 状态")

    imported = []
    skipped = []

    for item in payload.get("data", {}).get("alerts", []):
        if item.get("state") != "firing":
            continue

        labels = item.get("labels", {})
        annotations = item.get("annotations", {})
        app_name = labels.get("app") or labels.get("service")
        alert_name = labels.get("alertname")
        resource = labels.get("instance") or labels.get("pod") or labels.get("container")
        active_at = item.get("activeAt")

        if not all([app_name, alert_name, resource, active_at]):
            skipped.append({
                "labels": labels,
                "reason": "缺少 app/service、alertname、资源标识或 activeAt",
            })
            continue

        identity = json.dumps(
            [alert_name, labels, active_at],
            sort_keys=True,
            ensure_ascii=False,
        )
        alert_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:32]

        alert = AlertIn(
            alert_id=alert_id,
            app=app_name,
            resource=resource,
            alert_name=alert_name,
            description=annotations.get("summary") or annotations.get("description", ""),
            severity=labels.get("severity", "warning"),
            starts_at=datetime.fromisoformat(active_at.replace("Z", "+00:00")),
        )
        imported.append(process_alert(alert))

    return {
        "imported_count": len(imported),
        "skipped_count": len(skipped),
        "results": imported,
        "skipped": skipped,
    }
\`\`\`

代码分成四块理解：

1. AlertIn：定义 API 请求格式；
2. process_alert：执行去重、关联评分和数据库保存；
3. /alerts、/incidents：对外提供告警接收和事件查询；
4. /prometheus/import：把 Prometheus 原始告警转换成统一格式。

## 六、启动服务

在项目目录运行：

\`\`\`bash
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
\`\`\`

参数解释：
- uvicorn：启动 Web 服务；
- app:app：前一个 app 是 app.py 文件名，后一个 app 是 FastAPI 对象；
- 127.0.0.1：只允许本机访问；
- 8000：服务端口；
- --reload：开发时修改代码自动重启，生产环境不要使用。

打开：

\`\`\`text
http://127.0.0.1:8000/
http://127.0.0.1:8000/docs
\`\`\`

第一个地址用于健康检查，第二个地址是 FastAPI 自动生成的交互式 API 文档。

## 七、手动提交一条告警

在 PowerShell 中执行：

\`\`\`powershell
$body = @{
  alert_id = "demo-alert-001"
  app = "order-api"
  resource = "host:server-01"
  alert_name = "CPU_HIGH"
  description = "CPU 使用率超过 90%"
  severity = "critical"
  starts_at = "2026-12-17T10:00:00Z"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/alerts" -Method Post -ContentType "application/json" -Body $body
\`\`\`

预期返回类似：

\`\`\`json
{
  "alert_id": "demo-alert-001",
  "incident_id": "INC-000001",
  "action": "CREATED",
  "score": 0,
  "reasons": ["没有达到关联阈值的活动事件，创建新事件"]
}
\`\`\`

再提交第二条告警，保持相同应用和资源，但使用不同告警 ID：

\`\`\`powershell
$body = @{
  alert_id = "demo-alert-002"
  app = "order-api"
  resource = "host:server-01"
  alert_name = "LATENCY_HIGH"
  description = "接口响应时间升高"
  severity = "warning"
  starts_at = "2026-12-17T10:01:00Z"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/alerts" -Method Post -ContentType "application/json" -Body $body
\`\`\`

第二条告警应加入同一事件。得分为 65：同应用 30 + 同资源 25 + 2 分钟内 10。

如果重复提交相同 alert_id，应返回 DUPLICATE，而不是再次插入一条告警。这就是幂等：同一个请求重复到达，不会重复产生业务结果。

## 八、查询事件

查询活动事件：

\`\`\`text
GET http://127.0.0.1:8000/incidents
\`\`\`

查询所有状态：

\`\`\`text
GET http://127.0.0.1:8000/incidents?status=
\`\`\`

查询事件详情：

\`\`\`text
GET http://127.0.0.1:8000/incidents/INC-000001
\`\`\`

详情包含事件信息、告警列表、每条告警的关联分数和理由。以后前端可以直接调用这些接口展示事件列表和详情页面。

## 九、接入 Prometheus

Prometheus 提供当前活动告警接口：

\`\`\`text
GET /api/v1/alerts
\`\`\`

本章适配器只处理 firing 状态，并假设标签中有以下信息：

| 字段 | 示例 | 用途 |
|---|---|---|
| app 或 service | order-api | 应用标识 |
| alertname | CPUHigh | 告警名称 |
| instance、pod 或 container | server-01 | 资源标识 |
| severity | critical | 告警级别 |
| activeAt | ISO 时间 | 开始时间 |
| annotations.summary | CPU 使用率过高 | 描述 |

注意：Prometheus 规则标签不一定包含 app 或 service。真实接入前，必须确认能否通过 job、namespace、pod、instance 等字段映射到内部 appid。不要未经验证就把 job 名称当成 appid。

设置测试 Prometheus 地址：

Windows PowerShell：

\`\`\`powershell
$env:PROMETHEUS_URL = "http://127.0.0.1:9090"
\`\`\`

Linux：

\`\`\`bash
export PROMETHEUS_URL="http://127.0.0.1:9090"
\`\`\`

地址仅为本地示例，请替换成你有权限访问的测试环境地址。

调用导入接口：

\`\`\`bash
curl -X POST http://127.0.0.1:8000/prometheus/import
\`\`\`

处理步骤：
1. 请求 Prometheus 当前活动告警；
2. 过滤 firing 状态；
3. 检查应用、告警名称、资源和开始时间；
4. 生成稳定告警 ID；
5. 转换成统一 AlertIn；
6. 复用同一套关联和持久化逻辑；
7. 返回导入成功和跳过的数据。

## 十、教学版与生产环境的差别

| 当前 PoC | 生产环境需要 |
|---|---|
| SQLite 单机文件 | PostgreSQL 等可靠数据库、备份和高可用 |
| 单进程处理 | 多实例并发控制和幂等约束 |
| 固定拓扑字典 | 从 CMDB、服务目录或拓扑平台读取 |
| 固定评分权重 | 使用历史故障样本校准 |
| 简单告警 ID | 与来源系统 ID 和生命周期对齐 |
| 只拉取当前活动告警 | 处理恢复、迟到、消失和历史数据 |
| 无身份认证 | API 鉴权、授权和网络隔离 |
| 无流量保护 | 限流、超时、重试和熔断 |
| 简单日志 | 审计、规则版本和证据留存 |

### 10.1 轮询没有看到告警，不代表告警恢复

一次轮询没有查到某条告警，可能是接口失败、网络抖动、数据延迟或查询范围变化。不能直接把“本轮没有查到”当作恢复。恢复状态应依赖明确的恢复信号或经过验证的生命周期规则。

### 10.2 SQLite 并发能力有限

代码使用事务和 BEGIN IMMEDIATE 减少并发请求同时创建事件的竞争，但 SQLite 仍是单机文件数据库。生产环境需要设计唯一约束、幂等键、事务边界、事件编号生成和失败重试。

### 10.3 服务安全

本例绑定 127.0.0.1，只用于本机学习。如果改成 0.0.0.0 让其他机器访问，必须先增加认证授权、HTTPS 或可信内网传输、请求大小限制、网络隔离和审计。不要把无认证接口暴露到公网或生产网络。

## 十一、接入现有 AIOps 流程

\`\`\`mermaid
flowchart TD
 A[Prometheus / CAT / 告警平台] --> B[FastAPI 接入层]
 B --> C[标准化与幂等去重]
 C --> D[告警关联引擎]
 D --> E[(事件中心)]
 E --> F[SOP 匹配]
 E --> G[拓扑与监控指标]
 E --> H[变更/发布/CAT/日志]
 F --> I[RCA 分析工作流]
 G --> I
 H --> I
 I --> J[证据链与运维报告]
\`\`\`

各层职责：
- 接入层：接收不同系统的数据；
- 标准化层：统一字段、时间和应用标识；
- 关联层：判断告警是否可能属于同一事件；
- 事件中心：保存事件、告警和生命周期；
- 证据采集：收集指标、变更、发布、日志和 CAT；
- RCA：根据 SOP 和证据判断根因。

这与 SOP-centric 设计兼容：先整理故障上下文，再让 SOP/RCA 工作流分析。无需让一个大 Agent 包办所有事情。

## 十二、建议动手顺序

不要一上来就连接公司 Prometheus，先在本地完成闭环：

1. 创建目录和虚拟环境；
2. 安装依赖；
3. 保存 app.py；
4. 启动服务并打开 /docs；
5. 手动提交两条告警，确认是否进入同一事件；
6. 重复提交相同 alert_id，验证幂等；
7. 查询事件列表和详情；
8. 最后再配置有权限访问的测试 Prometheus。

每完成一步就检查结果，再继续下一步。

## 十三、后续演进方向

- 补全事件状态机：OPEN、ACKNOWLEDGED、RESOLVED、CLOSED；
- 增加告警恢复接口；
- 支持事件合并和拆分；
- 将静态拓扑改成可更新的数据源；
- 将 SQLite 替换为 PostgreSQL；
- 增加定时轮询任务和采集水位；
- 增加关联规则配置；
- 为前端提供分页、过滤和时间范围查询。

## 十四、总结

这一章最重要的是区分四个层次：

- Python 关联算法：负责计算告警之间的关系；
- FastAPI：负责让其他系统通过 HTTP 调用算法；
- 数据库：负责让事件和告警在程序重启后仍然保存；
- Prometheus 适配器：负责把监控系统数据转换成统一格式。

先把告警接收、去重、关联、保存和查询跑通，再逐步替换为企业级组件。不要一开始就追求复杂架构。
