# Python 结构化日志与 Trace ID 贯穿

## 结构化日志
日志使用稳定字段表达事件，便于检索和统计。推荐 timestamp、level、service、event、trace_id、request_id 和 error_code。

## logging 示例
```python
import json
import logging

class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "level": record.levelname,
            "message": record.getMessage(),
            "service": "ops-worker",
            "trace_id": getattr(record, "trace_id", None),
        }, ensure_ascii=False)

logger = logging.getLogger("ops")
handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)
logger.setLevel(logging.INFO)
```

## Trace 上下文
通过 contextvars 保存当前任务的 trace_id；在线程池、异步任务和消息队列边界显式传递上下文，不能假设所有执行模型都会自动继承。

## 安全
禁止记录密码、token、私钥和完整敏感业务字段。异常日志保留错误类型和必要堆栈，避免把完整请求体写入日志。

## 验收
同一任务日志可通过 trace_id 关联，异步边界不丢上下文，日志字段稳定且脱敏有效。