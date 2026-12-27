# Observability 可观测性

记录 Metrics、Logs、Traces 的基础概念、采集链路、存储查询和故障定位。

## 已有文章

- [OpenTelemetry 入门：Metrics、Logs、Traces 如何协同定位问题](./OpenTelemetry入门与三类可观测性信号.md)：信号模型、Collector 和关联排障。
- [PromQL 入门：从指标查询到告警排障](./PromQL入门与运维排障.md)：时间序列、函数、聚合和告警表达式。
- [Prometheus 采集链路与 Target 排障](./Prometheus采集链路与Target排障.md)：服务发现、抓取、Target 状态、标签基数和采集故障。
- [Prometheus 高基数问题定位与治理实战](./Prometheus高基数问题定位与治理实战.md)：从 TSDB 序列规模、动态标签、离线快照分析到 relabel 治理和变更验证。
- [Grafana 仪表盘与 Prometheus 告警实践](./Grafana仪表盘与Prometheus告警实践.md)：服务概览面板、PromQL、告警规则验证和告警设计原则。
- [SLO 错误预算与燃烧率实战](./SLO错误预算与燃烧率实战.md)：理解错误预算、燃烧率、多窗口告警，并使用 Python 离线计算。

- [Prometheus 直方图分位数与延迟分析](./Prometheus直方图分位数与延迟分析.md)：Histogram、P95/P99、PromQL 聚合和桶边界设计。

## 后续学习方向

- Trace 上下文传播、采样和性能排查
- Prometheus 高可用、远程写入和容量管理
- 日志结构化、索引策略和成本治理
- SLI、SLO、错误预算与告警降噪


## 补充专题
- [Alertmanager 告警分组、抑制与通知路由](./Alertmanager告警分组抑制与通知路由.md)：Grouping、Inhibition、Silence、路由验证和降噪指标。
