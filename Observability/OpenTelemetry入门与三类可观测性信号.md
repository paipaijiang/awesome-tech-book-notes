# OpenTelemetry 入门：Metrics、Logs、Traces 如何协同定位问题

## 1. 可观测性解决什么问题？

系统出现故障时，运维人员通常需要回答三个问题：

1. **发生了什么？** 例如接口错误率突然升高。
2. **哪里出了问题？** 例如某个服务、实例或数据库调用异常。
3. **为什么发生？** 例如一次发布引入了慢 SQL，导致下游请求堆积。

可观测性（Observability）不是简单地把日志、监控和链路追踪堆在一起，而是通过系统对外暴露的信号，帮助我们推断系统内部状态。

## 2. 三类核心信号

| 信号 | 通俗理解 | 擅长回答 | 常见数据 |
|---|---|---|---|
| Metrics（指标） | 仪表盘上的数字 | 是否异常、趋势如何 | QPS、延迟、CPU、错误率 |
| Logs（日志） | 某个时间点发生的事件记录 | 具体发生了什么 | 异常堆栈、业务错误、访问记录 |
| Traces（链路追踪） | 一次请求经过系统的路线图 | 请求卡在哪个环节 | Span、耗时、服务调用关系 |

三者不是互相替代的关系，而是互相补充。

## 3. 用一个接口变慢的例子理解

假设用户访问订单查询接口，响应时间从 100ms 上升到 3s。

### 第一步：先看 Metrics

监控发现：
- 接口 P95 延迟明显升高；
- 错误率暂时没有明显变化；
- 某个服务实例 CPU 使用率持续偏高。

指标告诉我们“异常存在”和“大致范围”，但通常不能单独说明根因。

### 第二步：再看 Traces

打开一条慢请求的 Trace，发现总耗时约 3s，其中订单服务调用库存服务耗时 2.6s。

这把排查范围从整个系统缩小到一次具体的下游调用。

### 第三步：最后看 Logs

根据 Trace 中的 trace_id、服务名和时间范围查询日志，发现库存服务访问数据库时出现连接池等待。

此时可以继续检查数据库连接池、慢 SQL、连接数和数据库负载。

这个过程可以概括为：

`Metrics 发现异常 → Traces 缩小范围 → Logs 提供细节`

实际排障不一定严格按这个顺序，也可能从告警或日志开始。

## 4. OpenTelemetry 是什么？

OpenTelemetry（简称 OTel）是一个开源的可观测性框架和工具集，提供生成、采集、处理和导出遥测数据的标准化能力。

它不是一个完整的监控后端，也不等于 Grafana、Prometheus 或 Jaeger。可以把它理解为数据采集与传输的标准化层。

核心组成通常包括：

- **API**：定义应用如何产生遥测数据。
- **SDK**：实现采样、处理和导出等行为。
- **Instrumentation**：为应用或库添加埋点。
- **Collector**：接收、处理并转发遥测数据。
- **Exporter**：将数据发送到后端系统。

## 5. 一个常见的数据流

```text
业务应用
  │
  ├── Metrics
  ├── Logs
  └── Traces
       │
       ▼
OpenTelemetry SDK / Instrumentation
       │
       ▼
OpenTelemetry Collector
       │
       ├── Metrics ──> Prometheus 等指标后端
       ├── Logs ─────> 日志平台
       └── Traces ───> Jaeger / Tempo 等追踪后端
```

这是常见架构示意，不是唯一部署方式。应用也可以直接导出到后端；Collector 可以部署为 Agent、Gateway，或两者组合。

## 6. 为什么需要 OpenTelemetry Collector？

如果每个业务应用都直接对接多个后端，应用配置会和具体监控产品耦合。Collector 可以承担统一接入和处理工作：

1. 接收多种协议的数据；
2. 批处理、过滤、属性处理；
3. 配置采样或数据转换（具体能力取决于组件）；
4. 将数据导出到一个或多个后端；
5. 集中管理采集管道和出口。

Collector 不是“自动知道根因”的智能分析引擎，它负责遥测数据管道，根因判断仍需要查询、规则、分析或其他系统完成。

## 7. Trace、Span 与关联字段

一次请求的 Trace 通常由多个 Span 组成：
- Trace：一次完整请求的追踪记录；
- Span：其中一个操作或调用片段；
- Parent Span：调用关系中的上游片段；
- trace_id：标识一次完整 Trace；
- span_id：标识一个 Span。

如果日志中带有 trace_id 和 span_id，就可以从链路跳转到对应日志，反过来也可以从日志定位链路。这种关联能明显减少跨系统排查时的上下文切换。

## 8. 运维落地检查清单

部署或接手 OTel 时，可以按以下顺序检查：

- [ ] 应用是否真的产生了 Metrics、Logs 或 Traces？
- [ ] SDK / Agent 的配置是否生效？
- [ ] Collector 是否健康，接收端口是否可达？
- [ ] Receiver、Processor、Exporter 是否正确配置？
- [ ] 导出端是否有拒绝、超时或队列积压？
- [ ] 关键服务是否统一设置 service.name 等资源属性？
- [ ] Trace 与 Logs 是否通过 trace_id 等字段关联？
- [ ] 是否设置采样策略，避免高流量场景产生过量数据？
- [ ] 是否监控 Collector 自身的资源消耗和丢弃数据情况？

排查数据缺失时，不要一开始就认定后端故障。应沿着“应用埋点 → SDK → Collector 接收 → Processor → Exporter → 后端存储”逐段验证。

## 9. 常见误区

- **OpenTelemetry 就是 Prometheus**：不是。Prometheus 是常见的指标采集与存储系统，OTel 的范围更广。
- **装了 Collector 就自动有链路追踪**：不是。应用仍需产生或接入遥测数据。
- **有 Trace 就能直接找到根因**：不一定。Trace 展示调用路径和耗时，仍需结合日志、指标和变更信息。
- **采集越多越好**：不是。高基数标签、过量日志和全量 Trace 都可能增加成本。
- **Collector 一定要部署在每台机器上**：不是。可以采用 Agent、Gateway 或混合架构。

## 10. 参考资料

- OpenTelemetry 官方文档: https://opentelemetry.io/docs/
- OpenTelemetry Collector 文档: https://opentelemetry.io/docs/collector/
- Prometheus 文档: https://prometheus.io/docs/

## 11. 小结

Metrics 帮助发现异常，Traces 帮助理解请求经过了哪里，Logs 帮助查看具体事件细节。OpenTelemetry 则为这些遥测数据提供统一的生成、采集和传输方式。把三类信号关联起来，才能形成更完整的故障排查证据链。
