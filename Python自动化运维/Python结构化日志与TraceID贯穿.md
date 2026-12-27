# Python 结构化日志与 Trace ID 贯穿

> 适用场景：Python 定时任务、巡检脚本、FastAPI 服务、异步采集器和后台 Worker。目标不是“把日志改成 JSON”这么简单，而是让一次任务从入口到下游都能被关联、检索和复盘。

## 1. 为什么要做结构化日志

普通日志通常长这样：

```text
任务开始
接口调用失败
任务结束
```

问题是：当多个任务并发运行时，很难判断哪条“接口调用失败”属于哪个任务。结构化日志把信息放进稳定字段，日志平台就能按字段过滤、聚合和统计。

建议最少包含：

| 字段 | 用途 | 示例 |
|---|---|---|
| timestamp | 事件发生时间，建议统一时区 | 2026-12-27T10:00:00Z |
| level | 日志级别 | INFO / ERROR |
| service | 服务或脚本名称 | asset-poller |
| event | 稳定事件名，便于统计 | http_request_failed |
| trace_id | 一次端到端任务标识 | 8f2... |
| request_id | 单次请求标识 | req-1024 |
| duration_ms | 耗时 | 235 |
| error_type | 异常类型 | TimeoutError |

不要把整段自然语言当作唯一检索条件。message 可以变化，event 和字段名应尽量稳定。

## 2. 一份可以直接运行的最小示例

下面示例只依赖 Python 标准库，适用于 Python 3.9+。保存为 `structured_log_demo.py` 后直接运行：

```python
import contextvars
import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone


# 当前执行上下文中的 Trace ID。
# asyncio 的任务上下文会自然隔离；跨线程/进程/消息队列时要显式传递。
trace_id_var = contextvars.ContextVar("trace_id", default="-")


class JsonFormatter(logging.Formatter):
    """把 LogRecord 转成一行 JSON，方便日志平台解析。"""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "service": "asset-poller",
            "event": getattr(record, "event", "application_log"),
            "trace_id": trace_id_var.get(),
            "message": record.getMessage(),
        }

        # 只输出明确允许的业务字段，不要把整个对象或请求体塞进日志。
        for key in ("request_id", "duration_ms", "error_type"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value

        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(payload, ensure_ascii=False)


def build_logger() -> logging.Logger:
    logger = logging.getLogger("ops")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # 避免模块被重复导入或重复初始化时重复打印。
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)

    return logger


logger = build_logger()


def poll_one_app(app_id: str) -> None:
    started = time.perf_counter()
    logger.info(
        "开始采集应用指标",
        extra={"event": "poll_started", "request_id": f"req-{app_id}"},
    )

    try:
        # 这里用 sleep 模拟一次外部接口调用。
        time.sleep(0.02)
        if app_id == "app-error":
            raise TimeoutError("模拟接口超时")

        logger.info(
            "采集完成",
            extra={
                "event": "poll_succeeded",
                "request_id": f"req-{app_id}",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
    except Exception as exc:
        logger.exception(
            "采集失败",
            extra={
                "event": "poll_failed",
                "request_id": f"req-{app_id}",
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                "error_type": type(exc).__name__,
            },
        )


def run_task(app_id: str) -> None:
    # 每个任务入口创建自己的 Trace ID。
    trace_id = uuid.uuid4().hex
    token = trace_id_var.set(trace_id)
    try:
        poll_one_app(app_id)
    finally:
        # 恢复调用前的上下文，避免复用当前执行上下文时串号。
        trace_id_var.reset(token)


if __name__ == "__main__":
    run_task("app-001")
    run_task("app-error")
```

运行：

```bash
python structured_log_demo.py
```

输出为一行一条 JSON（时间和 Trace ID 每次运行会变化），结构类似：

```json
{"timestamp":"2026-12-27T10:00:00.000+00:00","level":"INFO","logger":"ops","service":"asset-poller","event":"poll_started","trace_id":"...","message":"开始采集应用指标","request_id":"req-app-001"}
{"timestamp":"2026-12-27T10:00:00.020+00:00","level":"INFO","logger":"ops","service":"asset-poller","event":"poll_succeeded","trace_id":"...","message":"采集完成","request_id":"req-app-001","duration_ms":20.1}
```

同一个任务的多条日志应使用相同 trace_id；不同任务应使用不同 trace_id。生产环境中应由入口生成或接收 trace_id，并在可信边界校验其格式和长度。

## 3. contextvars 为什么比全局变量合适

不建议这样写：

```python
CURRENT_TRACE_ID = ""
```

多个线程或协程可能同时修改这个变量，任务 A 的日志就可能错误地带上任务 B 的 ID。

`contextvars` 的作用是把变量绑定到当前执行上下文。对于 asyncio，创建的任务会获得自己的上下文副本，适合异步请求链路。

异步示意：

```python
import asyncio
import contextvars
import uuid

trace_id_var = contextvars.ContextVar("trace_id", default="-")

async def handle(name: str) -> None:
    token = trace_id_var.set(uuid.uuid4().hex)
    try:
        print(name, trace_id_var.get())
        await asyncio.sleep(0.1)
        print(name, trace_id_var.get())
    finally:
        trace_id_var.reset(token)

async def main() -> None:
    await asyncio.gather(handle("task-A"), handle("task-B"))

asyncio.run(main())
```

两个任务在交错执行时，仍应读到各自的 Trace ID。

## 4. 线程池、进程池和消息队列的边界

不要认为 Trace ID 会自动跨越所有执行边界：

- **asyncio 任务**：通常会复制创建任务时的上下文。
- **线程池**：使用 `contextvars.copy_context()` 显式复制上下文，再在线程中执行。
- **进程池**：进程有独立内存空间，应把 trace_id 作为普通参数传入。
- **消息队列**：把 trace_id 放入消息 header 或 envelope，消费者取出后设置上下文。
- **HTTP/RPC 调用**：通过约定的请求头传播，例如 `traceparent`（采用 W3C Trace Context 时）。

线程池示例：

```python
import contextvars
from concurrent.futures import ThreadPoolExecutor

def submit_with_context(pool, func, *args, **kwargs):
    ctx = contextvars.copy_context()
    return pool.submit(ctx.run, func, *args, **kwargs)

with ThreadPoolExecutor(max_workers=4) as pool:
    token = trace_id_var.set("trace-demo-001")
    try:
        future = submit_with_context(
            pool, lambda: logger.info("在线程池中执行",
                                      extra={"event": "worker_started"})
        )
        future.result()
    finally:
        trace_id_var.reset(token)
```

注意：一个 `Context` 不能被多个线程同时并发进入。上面的辅助函数为每次提交创建独立副本。

## 5. HTTP 调用时记录什么

一次外部接口调用至少记录：

1. 目标服务名称，而不是带密钥的完整 URL。
2. HTTP 方法、状态码和耗时。
3. 重试次数、超时类型。
4. trace_id 和本地 request_id。
5. 失败时的异常类型和必要堆栈。

建议把连接超时、读取超时分开设置；不要无限重试。日志应记录“重试了几次”和“最终是否成功”，而不是每次重试都输出完整响应体。

## 6. 日志级别与事件命名

| 级别 | 使用场景 | 例子 |
|---|---|---|
| DEBUG | 开发诊断细节 | 解析后的非敏感参数 |
| INFO | 正常业务里程碑 | poll_started / poll_succeeded |
| WARNING | 可恢复异常或风险 | retry_scheduled |
| ERROR | 当前操作失败 | poll_failed |
| CRITICAL | 服务整体无法继续 | worker_unavailable |

事件名推荐使用稳定的英文 snake_case，例如 `poll_failed`、`http_timeout`、`job_skipped`。不要把动态 appid、错误描述拼进 event 字段；动态信息放到独立字段。

## 7. 生产环境常见坑

### 7.1 重复日志

重复初始化 handler 会导致同一条日志打印多次。封装 logger 初始化时应保证幂等，并明确是否向 root logger 传播。

### 7.2 Trace ID 串号或丢失

- 任务入口创建 ID。
- 任务退出时 reset token。
- 线程池、进程池、队列和 RPC 边界显式传递。
- 不要把 trace_id 存在可变全局变量中。

### 7.3 异常信息不足

只写 `logger.error(str(exc))` 会丢失堆栈。需要堆栈时使用 `logger.exception(...)`，但应先确认异常消息不包含密码、令牌或敏感数据。

### 7.4 日志量过大

不要对每条轮询数据都输出完整 JSON。建议记录任务开始、结束、失败、重试和关键状态变化；高频明细使用采样或 DEBUG 级别，并设置保留周期。

### 7.5 时间不统一

统一使用 UTC 或明确记录时区偏移。跨主机排查还要关注 NTP/chrony 时间同步，否则不同机器的时间线可能无法准确对齐。

## 8. 安全与脱敏

日志是数据出口，不能因为“只有运维能看”就忽略安全：

- 禁止记录密码、Access Token、Cookie、私钥和完整认证头。
- 手机号、身份证号、账号等字段按内部规范掩码或删除。
- 不要默认记录完整 HTTP 请求体、响应体和 SQL 参数。
- 外部传入的 trace_id 需要限制长度和字符集，避免日志注入。
- 日志平台应配置访问控制、保留周期和审计。

推荐采用字段白名单，而不是先记录整个对象再尝试删除敏感字段。

## 9. 验收清单

上线前至少验证：

- [ ] 每次任务都有 trace_id。
- [ ] 同一任务跨函数调用的 trace_id 不变。
- [ ] 并发任务之间不会串号。
- [ ] 线程池、进程池、消息队列等边界有明确传播策略。
- [ ] JSON 每行都能被日志平台解析。
- [ ] 时间戳包含时区，耗时使用单调时钟计算。
- [ ] 异常日志包含必要堆栈，但没有敏感信息。
- [ ] 重复初始化不会产生重复 handler。
- [ ] 日志级别、采样和保留周期经过评估。

## 10. 下一步：从 Trace ID 走向分布式追踪

Trace ID 是关联日志的起点，不等于完整链路追踪。需要观察服务间调用关系、Span 耗时和父子关系时，可以进一步采用 OpenTelemetry：

- Trace：一次端到端请求或任务。
- Span：Trace 中的一个操作片段。
- Span Context：跨服务传播所需的上下文。
- Baggage：跨服务传递的附加键值信息，应谨慎控制内容。

建议先把日志字段和上下文传播做好，再接入 OpenTelemetry SDK 与 Collector，避免日志、指标、Trace 三套标识互不关联。

## 总结

结构化日志解决“日志能不能被机器稳定检索”，Trace ID 解决“多条日志是不是同一次任务”。真正容易出问题的地方不在 JSON 序列化，而在异步、线程池、进程池和消息队列等边界。

**落地顺序：统一字段 → 入口生成 Trace ID → 上下文贯穿 → 跨边界传播 → 脱敏与保留策略 → 接入日志平台和分布式追踪。**
