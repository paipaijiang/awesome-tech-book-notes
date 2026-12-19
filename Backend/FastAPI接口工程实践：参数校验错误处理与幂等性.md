# FastAPI 接口工程实践：参数校验、错误处理与幂等性

> 本文以小型 HTTP API 为例，介绍接口工程中几个容易被忽略的基本问题。示例用于学习，生产环境还需补充认证授权、审计、限流和监控。

## 1. 一个接口不只是一个函数

一个可维护的 API 通常需要明确：

- 输入格式和字段约束；
- 成功响应的数据结构；
- 错误响应及 HTTP 状态码；
- 身份认证与权限校验；
- 重复请求如何处理；
- 日志、指标和追踪信息。

接口契约越明确，调用方越容易集成，问题也越容易定位。

## 2. 用 Pydantic 定义输入模型

```python
from pydantic import BaseModel, Field, ConfigDict

class CreateAlertRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1, max_length=128)
    app_id: str = Field(min_length=1, max_length=128)
    severity: str = Field(pattern=r"^(critical|warning|info)$")
    description: str = Field(min_length=1, max_length=2000)
```

这里做了几件事：

- 必填字段由模型声明；
- 限制字符串长度；
- 使用 pattern 限定严重级别；
- `extra="forbid"` 拒绝未声明字段，避免调用方误传字段被静默忽略。

校验失败通常返回 HTTP 422。不要把所有错误都转换成 200，否则调用方无法可靠判断请求是否成功。

## 3. 一个最小 FastAPI 示例

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

class ItemIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    quantity: int = Field(gt=0, le=10000)

@app.post("/items", status_code=201)
def create_item(item: ItemIn):
    # 教学示例：真实项目应写入数据库，并处理并发与幂等。
    return {"name": item.name, "quantity": item.quantity}

@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id <= 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"item_id": item_id}
```

启动：

```bash
uvicorn main:app --reload
```

开发环境可通过自动生成的 OpenAPI 文档检查接口契约。生产环境不应默认开启不必要的调试能力。

## 4. 错误处理要区分责任边界

| 场景 | 常见状态码 | 说明 |
|---|---:|---|
| 请求格式或字段校验失败 | 422 | 请求内容不符合接口约束 |
| 未认证 | 401 | 缺少或无效身份凭据 |
| 无权限 | 403 | 身份有效但无权执行 |
| 资源不存在 | 404 | 指定资源不存在 |
| 业务状态冲突 | 409 | 当前状态不允许该操作 |
| 服务内部异常 | 500 | 未预期的服务端错误 |
| 依赖暂时不可用 | 503 | 服务暂时无法处理请求 |

不要把数据库密码、堆栈、内部主机名等敏感信息直接返回给客户端。详细异常应记录在受控日志中，并通过请求 ID 关联。

## 5. 幂等性：重复请求不能重复产生副作用

网络超时不代表服务端一定没有处理成功。客户端可能因为没有收到响应而重试。

例如创建告警事件时，可以让调用方提供唯一的 `source_id`：

- 第一次收到该 ID：创建事件。
- 再次收到相同 ID：返回已有事件或明确的重复请求结果。
- 同一个 ID 对应不同内容：按接口契约返回冲突，不能悄悄覆盖。

仅在 Python 内存中用字典去重不够：进程重启、多个 worker 或多副本部署都会破坏这种保证。生产系统通常需要数据库唯一约束或其他具备原子性的持久化机制。

## 6. 数据库事务与并发

一个典型错误是先更新内存状态，再写数据库；如果数据库提交失败，内存和持久化状态就会不一致。

更稳妥的原则是：

1. 在事务中执行必要的数据变更。
2. 由数据库约束处理关键唯一性。
3. 事务提交成功后，再发布对应的内存缓存或通知状态。
4. 失败时回滚，并返回可识别的错误。

多实例部署时，进程内锁只能保护当前进程，不能替代数据库事务、唯一约束或分布式协调机制。

## 7. 接口测试至少覆盖什么

建议至少包含：

- 正常请求返回预期状态码和字段；
- 缺少必填字段；
- 字段越界或格式错误；
- 资源不存在；
- 重复请求不会重复创建；
- 数据库异常时不会发布半成功状态；
- 并发请求不会破坏唯一性约束。

测试应验证可观察行为，不要只验证内部函数被调用了几次。

## 8. 运维视角的接口观测

建议记录但不要泄露敏感数据：

- 请求 ID / trace ID；
- 路由模板，而不是高基数的完整 URL；
- HTTP 状态码；
- 请求耗时；
- 依赖调用耗时；
- 超时、重试和限流次数；
- 业务结果类别。

密码、Token、完整身份证号、银行卡号和敏感业务报文不应直接写入日志。

## 总结

接口工程的核心不是“能返回 JSON”，而是让输入可校验、错误可理解、重复请求可控制、数据变更可恢复、运行状态可观测。把这些基础能力做好，FastAPI 项目才更容易从教学示例走向可靠服务。