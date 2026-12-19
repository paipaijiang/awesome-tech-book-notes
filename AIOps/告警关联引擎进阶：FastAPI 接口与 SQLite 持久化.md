# 告警关联引擎进阶：FastAPI 接口与 SQLite 持久化

本文把告警关联算法包装成一个可运行的 HTTP 服务。目标是理解“告警怎么进来、怎么去重关联、事件怎么查”，不是直接建设生产级事件中心。

## 一、整体结构

```text
Prometheus / 调用方
       |
       | HTTP POST /alerts（统一告警 JSON）
       v
    FastAPI
       |
       +--> Alert 数据校验
       |
       +--> CorrelationEngine
       |       去重、候选筛选、评分、事件归属
       |
       +--> SQLite
               保存已接收告警
               服务重启时按写入顺序重放
```

当前接口接收的是项目定义的统一告警 JSON，并非 Prometheus 原生 webhook 的完整 payload。真实接入时应增加一个独立的 webhook 适配层，把 Prometheus 的 `alerts[]`、labels、annotations、startsAt 等字段映射成统一模型。

## 二、启动服务

进入 `AIOps/alert-correlation` 目录：

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell
# .venv\\Scripts\\Activate.ps1

pip install -r requirements.txt
uvicorn alert_correlation.app:app --reload
```

默认 SQLite 文件为当前目录下的 `alert-correlation.db`。可以通过 `ALERT_DB_PATH` 环境变量指定数据库位置。

## 三、接口说明

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/health` | 健康检查 |
| POST | `/alerts` | 接收一条标准化告警 |
| GET | `/incidents` | 查询事件列表 |
| GET | `/incidents/{incident_id}` | 查询事件详情 |

### 接收告警示例

```bash
curl -X POST http://127.0.0.1:8000/alerts \
  -H "Content-Type: application/json" \
  -d '{
    "source_id": "prometheus-demo-001",
    "app_id": "order-api",
    "resource": "pod/order-api-7d9",
    "alert_name": "CPU_HIGH",
    "starts_at": "2026-12-19T10:00:00+00:00",
    "labels": {
      "severity": "critical",
      "cluster": "demo"
    }
  }'
```

返回动作包括：

- `CREATED`：新建事件；
- `JOINED`：关联到已有事件；
- `DUPLICATE`：相同 source_id 重复投递；
- `AMBIGUOUS`：多个候选事件最高分并列，暂不自动合并。

### 查询事件

```bash
curl http://127.0.0.1:8000/incidents
curl http://127.0.0.1:8000/incidents/INC-000001
```

也可以打开 `http://127.0.0.1:8000/docs` 查看交互式 API 文档。

## 四、运行测试

```bash
python -m unittest discover -s tests -v
```

API 测试使用 FastAPI TestClient；依赖由 `requirements.txt` 安装。

## 五、当前实现的边界

1. SQLite 保存接收记录，服务启动时重放记录以恢复内存关联状态。
2. 这是单进程教学实现；多 worker 部署时，各 worker 的内存引擎状态并不共享，不能直接横向扩容。
3. SQLite 写入和内存引擎之间尚未实现完整事务一致性与并发协调。
4. 尚未实现 Prometheus 原生 webhook 适配、鉴权、限流、租户隔离、告警恢复状态、事件关闭、拓扑方向和审计。
5. 示例不连接真实监控系统，不执行生产变更。

下一步适合增加 Prometheus webhook adapter，并设计数据库事务、唯一约束和事件状态流转，再考虑多实例部署。
