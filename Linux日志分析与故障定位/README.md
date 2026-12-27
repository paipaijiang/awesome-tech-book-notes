# Linux 日志分析与故障定位

本专题面向应用运维，使用 Python 标准库分析常见文本日志，帮助值班人员快速回答：什么时候开始报错、哪些错误最多、请求是否集中失败、异常前后发生了什么。

## 文件说明

| 文件 | 用途 |
|---|---|
| [Java异常日志分析.py](Java异常日志分析.py) | 统计 Java 日志中的 ERROR、异常堆栈和常见异常类型 |
| [Nginx访问日志分析.py](Nginx访问日志分析.py) | 分析常见 Nginx combined 访问日志的状态码、请求路径和来源 IP |
| [日志时间线提取.py](日志时间线提取.py) | 按时间窗口提取关键字命中行，辅助还原故障过程 |
| [日志分析实战案例.md](日志分析实战案例.md) | 从现象、证据、判断到报告的完整示例 |
| [Java线程栈与GC日志排查.md](Java线程栈与GC日志排查.md) | jcmd、线程状态、CPU 线程关联、GC 日志和常见故障线索 |

## 快速开始

要求 Python 3.9+，无需安装第三方依赖。

```bash
python3 Java异常日志分析.py /var/log/myapp/application.log
python3 Nginx访问日志分析.py /var/log/nginx/access.log
python3 日志时间线提取.py /var/log/myapp/application.log --keyword ERROR --keyword timeout
```

Windows PowerShell 可将 `python3` 替换为 `python`，并传入实际日志文件路径。

## 使用边界

- 工具只读取指定文件，不修改、不删除日志。
- 默认逐行读取，避免一次性把大文件全部载入内存。
- 日志可能包含账号、手机号、令牌、请求参数等敏感信息；分析前应脱敏，输出报告不要直接粘贴原始敏感内容。
- 日志格式并不统一。Nginx 分析脚本针对常见 combined 格式；自定义 log_format 需要调整解析规则。
- 统计结果只是排障线索，不能单凭某个 ERROR 或 HTTP 5xx 就断定根因。

## 推荐排障顺序

1. 确认故障时间范围和受影响应用。
2. 先看错误数量、异常类型和 HTTP 状态码分布。
3. 抽取故障前后时间线，关联发布、变更、监控指标和上下游调用。
4. 对照应用拓扑与 SOP 验证假设。
5. 形成包含证据、影响范围、根因判断和后续动作的报告。


## 补充专题
- [Linux 日志轮转与 journald 排查](./Linux日志轮转与journald排查.md)：logrotate、日志句柄、journal 容量和保留策略。


## 新增专题
- [结构化日志与 TraceID 关联排障](./结构化日志与TraceID关联排障.md)：使用统一字段、TraceID、SpanID 和时间线串联分布式请求。
