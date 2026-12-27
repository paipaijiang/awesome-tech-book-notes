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

## 本目录文章索引（15 篇）

- [Java线程栈与CPU高占用定位](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/Java%E7%BA%BF%E7%A8%8B%E6%A0%88%E4%B8%8ECPU%E9%AB%98%E5%8D%A0%E7%94%A8%E5%AE%9A%E4%BD%8D.md)
- [Java线程栈与GC日志排查](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/Java%E7%BA%BF%E7%A8%8B%E6%A0%88%E4%B8%8EGC%E6%97%A5%E5%BF%97%E6%8E%92%E6%9F%A5.md)
- [LinuxAuditd安全审计日志排查](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/LinuxAuditd%E5%AE%89%E5%85%A8%E5%AE%A1%E8%AE%A1%E6%97%A5%E5%BF%97%E6%8E%92%E6%9F%A5.md)
- [Linux内核日志Oops与CallTrace分析](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/Linux%E5%86%85%E6%A0%B8%E6%97%A5%E5%BF%97Oops%E4%B8%8ECallTrace%E5%88%86%E6%9E%90.md)
- [Linux应用日志时间戳与时区问题](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/Linux%E5%BA%94%E7%94%A8%E6%97%A5%E5%BF%97%E6%97%B6%E9%97%B4%E6%88%B3%E4%B8%8E%E6%97%B6%E5%8C%BA%E9%97%AE%E9%A2%98.md)
- [Linux日志轮转与journald排查](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/Linux%E6%97%A5%E5%BF%97%E8%BD%AE%E8%BD%AC%E4%B8%8Ejournald%E6%8E%92%E6%9F%A5.md)
- [多服务日志关联与故障时间线](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E5%A4%9A%E6%9C%8D%E5%8A%A1%E6%97%A5%E5%BF%97%E5%85%B3%E8%81%94%E4%B8%8E%E6%95%85%E9%9A%9C%E6%97%B6%E9%97%B4%E7%BA%BF.md)
- [容器标准输出日志丢失排查](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E5%AE%B9%E5%99%A8%E6%A0%87%E5%87%86%E8%BE%93%E5%87%BA%E6%97%A5%E5%BF%97%E4%B8%A2%E5%A4%B1%E6%8E%92%E6%9F%A5.md)
- [应用启动失败日志排查清单](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E5%BA%94%E7%94%A8%E5%90%AF%E5%8A%A8%E5%A4%B1%E8%B4%A5%E6%97%A5%E5%BF%97%E6%8E%92%E6%9F%A5%E6%B8%85%E5%8D%95.md)
- [日志分析实战案例](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E5%AE%9E%E6%88%98%E6%A1%88%E4%BE%8B.md)
- [日志字段规范与Schema演进管理](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E6%97%A5%E5%BF%97%E5%AD%97%E6%AE%B5%E8%A7%84%E8%8C%83%E4%B8%8ESchema%E6%BC%94%E8%BF%9B%E7%AE%A1%E7%90%86.md)
- [日志级别设计与噪声治理](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E6%97%A5%E5%BF%97%E7%BA%A7%E5%88%AB%E8%AE%BE%E8%AE%A1%E4%B8%8E%E5%99%AA%E5%A3%B0%E6%B2%BB%E7%90%86.md)
- [日志脱敏与敏感信息泄露治理](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E6%97%A5%E5%BF%97%E8%84%B1%E6%95%8F%E4%B8%8E%E6%95%8F%E6%84%9F%E4%BF%A1%E6%81%AF%E6%B3%84%E9%9C%B2%E6%B2%BB%E7%90%86.md)
- [日志采集Agent积压与丢弃排查](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E6%97%A5%E5%BF%97%E9%87%87%E9%9B%86Agent%E7%A7%AF%E5%8E%8B%E4%B8%8E%E4%B8%A2%E5%BC%83%E6%8E%92%E6%9F%A5.md)
- [结构化日志与TraceID关联排障](Linux%E6%97%A5%E5%BF%97%E5%88%86%E6%9E%90%E4%B8%8E%E6%95%85%E9%9A%9C%E5%AE%9A%E4%BD%8D/%E7%BB%93%E6%9E%84%E5%8C%96%E6%97%A5%E5%BF%97%E4%B8%8ETraceID%E5%85%B3%E8%81%94%E6%8E%92%E9%9A%9C.md)
