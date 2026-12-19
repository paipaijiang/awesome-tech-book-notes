# Grafana 仪表盘与 Prometheus 告警实践

仪表盘的目标是帮助值班人员快速回答“哪里异常、影响多大、从何时开始、下一步看什么”。告警的目标是提醒人处理用户可感知或需要及时介入的问题，而不是把所有指标都变成通知。

## 1. 先定义使用场景

设计面板前先明确：
- 谁使用：值班人员、应用负责人还是平台团队；
- 关注对象：业务服务、主机、容器还是数据库；
- 需要做什么决策：扩容、回滚、切流还是联系依赖团队；
- 时间范围：最近 15 分钟、1 小时还是 24 小时；
- 数据源和标签：服务名、环境、集群、实例等。

不要把几十个无关指标堆在一页。按“业务体验 → 服务 → 依赖 → 基础设施”组织视图更利于排障。

## 2. 推荐的服务概览面板

对于 HTTP 服务，可从以下指标开始：

| 面板 | 常见指标 | 说明 |
|---|---|---|
| 请求速率 | `rate(http_requests_total[5m])` | 每秒请求数 |
| 错误比例 | 5xx 请求数 / 总请求数 | 需要防止分母为零 |
| 延迟分位数 | Histogram 的 bucket 计算 | 关注 P95/P99 |
| 实例健康 | up 或健康检查指标 | 只能反映探测定义的健康 |
| CPU/内存 | 容器或进程指标 | 与 limit、requests 一起看 |
| 依赖耗时 | 数据库/HTTP client 指标 | 定位下游瓶颈 |

指标名称取决于应用埋点和 exporter。复制 PromQL 前先在 Prometheus 的表达式页面确认实际指标名和标签。

## 3. Histogram 分位数示例

如果应用暴露标准 Prometheus Histogram：

```promql
histogram_quantile(
  0.95,
  sum by (le, service) (
    rate(http_request_duration_seconds_bucket[5m])
  )
)
```

这里按 service 聚合后计算 P95。Histogram 的 bucket 边界决定估算精度；没有 `_bucket` 序列就不能直接使用该表达式。

## 4. 错误比例示例

```promql
sum by (service) (rate(http_requests_total{status=~"5.."}[5m]))
/
sum by (service) (rate(http_requests_total[5m]))
```

当分母为 0 时结果可能没有有效值。生产表达式应结合业务流量特征处理无流量场景，并确认 status 标签的真实取值。

## 5. Prometheus 告警规则示例

```yaml
groups:
  - name: service-availability
    rules:
      - alert: ServiceTargetDown
        expr: up{job="my-service"} == 0
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "服务采集目标不可用"
          description: "目标 {{ $labels.instance }} 已连续 3 分钟无法抓取。"
```

这条规则告警的是 Prometheus 无法抓取目标，不一定等同于业务服务对用户不可用。业务可用性应通过合适的黑盒探测或业务指标补充。

## 6. 告警设计原则

- **症状优先**：优先告警用户可感知的错误率、延迟、可用性。
- **持续时间**：用 `for` 抑制短暂抖动，但不要设置得过长导致发现延迟。
- **分级**：严重级别应对应明确响应时限和处理人。
- **可行动**：告警描述应包含对象、现象、阈值、持续时间和 Runbook。
- **去重与聚合**：避免每个实例各发一条造成通知风暴。
- **避免高基数标签**：不要把 user_id、request_id 等高变化字段作为指标标签。

## 7. Grafana 面板设计建议

- 每个 Dashboard 有清晰标题、用途、负责人和环境变量。
- 使用变量选择 cluster、namespace、service，但控制变量查询范围。
- 统一单位、时间窗口和 legend 命名。
- 对关键图表添加阈值说明和 Runbook 链接。
- 同一页面保持时间范围一致，便于关联变化。
- 对关键指标提供 drill-down：从服务概览进入实例、Pod、依赖或日志。

## 8. 告警规则验证

配置上线前使用 Prometheus 规则测试工具验证语法和表达式：

```bash
promtool check rules alert_rules.yml
```

有测试文件时可使用 `promtool test rules` 验证触发与恢复行为。上线后还要验证 Alertmanager 路由、抑制、静默和通知渠道，而不只是规则文件通过语法检查。

## 9. 值班闭环

收到告警后：
1. 判断告警是症状还是采集故障。
2. 确认影响范围、开始时间和持续时间。
3. 对照发布、变更、流量和依赖指标。
4. 沿 Dashboard drill-down 到实例或依赖。
5. 按 Runbook 处置并验证用户体验恢复。
6. 复盘误报、漏报、重复告警和无行动价值的面板。

## 10. 常见反模式

- 把 CPU > 80% 直接当成业务故障；
- 所有指标都设置告警；
- 没有 `for` 导致瞬时尖峰通知；
- 告警没有负责人或 Runbook；
- 用实例 IP 等高变化标签做过度聚合；
- 只验证 YAML 语法，不验证通知链路；
- Dashboard 面板很多，但无法帮助值班人员做决策。

阈值必须结合服务基线、容量、SLO 和业务特征确定，不应照抄本文示例。
