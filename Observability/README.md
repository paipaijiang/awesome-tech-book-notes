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

## 本目录文章索引（15 篇）

- [Alertmanager告警分组抑制与通知路由](Observability/Alertmanager%E5%91%8A%E8%AD%A6%E5%88%86%E7%BB%84%E6%8A%91%E5%88%B6%E4%B8%8E%E9%80%9A%E7%9F%A5%E8%B7%AF%E7%94%B1.md)
- [Grafana仪表盘与Prometheus告警实践](Observability/Grafana%E4%BB%AA%E8%A1%A8%E7%9B%98%E4%B8%8EPrometheus%E5%91%8A%E8%AD%A6%E5%AE%9E%E8%B7%B5.md)
- [OpenTelemetryTrace上下文传播排障](Observability/OpenTelemetryTrace%E4%B8%8A%E4%B8%8B%E6%96%87%E4%BC%A0%E6%92%AD%E6%8E%92%E9%9A%9C.md)
- [OpenTelemetry入门与三类可观测性信号](Observability/OpenTelemetry%E5%85%A5%E9%97%A8%E4%B8%8E%E4%B8%89%E7%B1%BB%E5%8F%AF%E8%A7%82%E6%B5%8B%E6%80%A7%E4%BF%A1%E5%8F%B7.md)
- [PromQL入门与运维排障](Observability/PromQL%E5%85%A5%E9%97%A8%E4%B8%8E%E8%BF%90%E7%BB%B4%E6%8E%92%E9%9A%9C.md)
- [PrometheusRecordingRule与告警规则治理](Observability/PrometheusRecordingRule%E4%B8%8E%E5%91%8A%E8%AD%A6%E8%A7%84%E5%88%99%E6%B2%BB%E7%90%86.md)
- [Prometheus指标类型CounterGaugeHistogramSummary](Observability/Prometheus%E6%8C%87%E6%A0%87%E7%B1%BB%E5%9E%8BCounterGaugeHistogramSummary.md)
- [Prometheus直方图分位数与延迟分析](Observability/Prometheus%E7%9B%B4%E6%96%B9%E5%9B%BE%E5%88%86%E4%BD%8D%E6%95%B0%E4%B8%8E%E5%BB%B6%E8%BF%9F%E5%88%86%E6%9E%90.md)
- [Prometheus采集链路与Target排障](Observability/Prometheus%E9%87%87%E9%9B%86%E9%93%BE%E8%B7%AF%E4%B8%8ETarget%E6%8E%92%E9%9A%9C.md)
- [Prometheus高基数问题定位与治理实战](Observability/Prometheus%E9%AB%98%E5%9F%BA%E6%95%B0%E9%97%AE%E9%A2%98%E5%AE%9A%E4%BD%8D%E4%B8%8E%E6%B2%BB%E7%90%86%E5%AE%9E%E6%88%98.md)
- [RED与USE方法的监控指标设计](Observability/RED%E4%B8%8EUSE%E6%96%B9%E6%B3%95%E7%9A%84%E7%9B%91%E6%8E%A7%E6%8C%87%E6%A0%87%E8%AE%BE%E8%AE%A1.md)
- [SLO错误预算与告警优先级设计](Observability/SLO%E9%94%99%E8%AF%AF%E9%A2%84%E7%AE%97%E4%B8%8E%E5%91%8A%E8%AD%A6%E4%BC%98%E5%85%88%E7%BA%A7%E8%AE%BE%E8%AE%A1.md)
- [SLO错误预算与燃烧率实战](Observability/SLO%E9%94%99%E8%AF%AF%E9%A2%84%E7%AE%97%E4%B8%8E%E7%87%83%E7%83%A7%E7%8E%87%E5%AE%9E%E6%88%98.md)
- [告警阈值动态基线与异常检测实践](Observability/%E5%91%8A%E8%AD%A6%E9%98%88%E5%80%BC%E5%8A%A8%E6%80%81%E5%9F%BA%E7%BA%BF%E4%B8%8E%E5%BC%82%E5%B8%B8%E6%A3%80%E6%B5%8B%E5%AE%9E%E8%B7%B5.md)
- [监控数据基数爆炸与标签治理](Observability/%E7%9B%91%E6%8E%A7%E6%95%B0%E6%8D%AE%E5%9F%BA%E6%95%B0%E7%88%86%E7%82%B8%E4%B8%8E%E6%A0%87%E7%AD%BE%E6%B2%BB%E7%90%86.md)
