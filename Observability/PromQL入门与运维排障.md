# PromQL 入门：从指标查询到告警排障

## 1. PromQL 是什么

PromQL（Prometheus Query Language）是 Prometheus 的查询语言，用于选择时间序列、计算指标、聚合数据和构建告警表达式。

可以先记住一个概念：Prometheus 中的指标不是一张普通二维表，而是一组带有标签（Labels）的时间序列。每条时间序列由指标名和一组标签共同标识，并随着时间记录样本值。

例如：

```promql
http_requests_total{method="GET",status="200"}
```

这表示查询指标 `http_requests_total` 中，method 为 GET 且 status 为 200 的时间序列。

## 2. 指标选择器

### 2.1 只按指标名查询

```promql
up
```

通常用于查看 Prometheus 抓取目标是否可用。值为 1 表示最近一次抓取成功，0 表示失败。

### 2.2 使用标签过滤

```promql
http_requests_total{job="api"}
http_requests_total{status="500"}
http_requests_total{method!="GET"}
http_requests_total{path=~"/api/.*"}
```

常见匹配符：

| 运算符 | 含义 |
|---|---|
| = | 标签值完全相等 |
| != | 标签值不等于 |
| =~ | 正则表达式匹配 |
| !~ | 正则表达式不匹配 |

注意：正则匹配默认按整个标签值匹配，写表达式时应考虑起止边界和实际标签值。

## 3. 即时向量与范围向量

### 3.1 即时向量

```promql
up
```

返回当前查询时刻每条匹配时间序列的最新样本。

### 3.2 范围向量

```promql
http_requests_total[5m]
```

选择过去 5 分钟内的样本区间。范围向量通常作为 `rate()`、`increase()` 等函数的输入，不能简单地当成普通数值直接参与所有运算。

## 4. Counter 指标：用 rate 和 increase

Counter 是只增不减的累计计数器（进程重启等情况可能重置）。请求总数、异常总数通常适合使用 Counter。

### 4.1 计算每秒增长速率

```promql
rate(http_requests_total[5m])
```

含义：根据最近 5 分钟的样本估算每秒平均增长速率。Prometheus 的 rate 会处理计数器重置，并对区间边界进行外推估算。

### 4.2 计算区间增长量

```promql
increase(http_requests_total[1h])
```

含义：估算最近一小时内增加了多少。结果可能是小数，这是区间外推计算导致的，并不代表真实请求数出现了小数。

### 4.3 先 rate，再聚合

```promql
sum by (job) (rate(http_requests_total[5m]))
```

推荐对 Counter 先做 `rate()`，再做聚合。这样 Prometheus 才能在聚合之前识别每条时间序列的 Counter 重置。

## 5. Gauge 指标：看当前值或变化

Gauge 可以升高也可以降低，例如 CPU 使用率、内存使用量、队列长度。

```promql
process_resident_memory_bytes
max_over_time(queue_depth[10m])
avg_over_time(cpu_usage_ratio[5m])
```

- 直接查询：观察当前值。
- `max_over_time`：观察时间窗口内最大值。
- `avg_over_time`：观察时间窗口内平均值。

不要对 Gauge 机械地使用 `rate()`；应先确认指标类型和业务含义。

## 6. 聚合操作

常见聚合函数：

```promql
sum by (job) (rate(http_requests_total[5m]))
avg by (instance) (cpu_usage_ratio)
max by (cluster) (queue_depth)
count by (status) (up)
```

- `sum`：求和。
- `avg`：求平均。
- `max` / `min`：最大值 / 最小值。
- `count`：统计时间序列数量。

`by` 保留指定标签；`without` 则表示聚合时排除指定标签。例如：

```promql
sum without (instance) (rate(http_requests_total[5m]))
```

聚合前要想清楚：实例维度是否需要保留？不同业务、集群或环境能否直接相加？

## 7. 常见运维查询示例

以下示例中的指标名和标签名是示意值，实际使用前应在 Prometheus 中确认。

### 7.1 目标存活情况

```promql
up{job="node-exporter"}
```

### 7.2 每个实例的请求速率

```promql
sum by (instance) (rate(http_requests_total[5m]))
```

### 7.3 HTTP 5xx 比例

```promql
sum(rate(http_requests_total{status=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))
```

如果总请求速率为 0，需要处理分母为 0 的情况；同时应确认 status 标签存在且口径一致。

### 7.4 CPU 使用率（Linux / node_exporter 常见指标）

```promql
100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))
```

该表达式假设每个实例的 CPU 核心时间序列标签完整，并对 idle 比例取平均后换算为使用率百分比。

### 7.5 内存使用率（node_exporter 常见指标）

```promql
100 * (1 -
  node_memory_MemAvailable_bytes
  /
  node_memory_MemTotal_bytes
)
```

这里使用 MemAvailable 估算 Linux 可用内存，比简单用 free 字段更适合观察系统内存压力。

## 8. 告警规则示例

```yaml
groups:
  - name: service-availability
    rules:
      - alert: TargetDown
        expr: up{job="api"} == 0
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "API 监控目标不可用"
          description: "实例 {{ $labels.instance }} 连续 3 分钟抓取失败"
```

关键字段：

- `expr`：PromQL 表达式，结果满足条件时产生告警候选。
- `for`：条件持续满足指定时间后才触发告警，降低瞬时抖动影响。
- `labels`：告警分类标签，可用于路由和分组。
- `annotations`：面向人的描述信息。

生产环境还应考虑告警标签基数、缺失数据、维护窗口和告警恢复语义。

## 9. PromQL 排障的常见误区

1. **对 Counter 直接求和再 rate**：可能掩盖单条序列重置。通常先 rate，再聚合。
2. **把平均值当成峰值**：平均值可能掩盖短时尖峰，必要时观察 max_over_time 或分位数。
3. **忽略标签维度**：跨环境、集群或业务聚合，可能把不同对象混在一起。
4. **使用不存在的指标名**：不同 exporter、应用和版本暴露的指标不同，先用指标浏览器确认。
5. **把无数据当成 0**：查询没有返回序列，不等于数值为零。要区分采集失败、标签不匹配和真实零值。
6. **窗口太短**：抓取间隔较长时，过短窗口可能没有足够样本供 rate 计算。

## 10. 推荐排查顺序

1. 先查询 `up`，确认目标是否被成功抓取。
2. 查询原始指标名，确认指标是否存在。
3. 增加标签过滤，缩小到具体 job、instance 或业务对象。
4. 确认指标类型，再选择 rate、increase 或时间窗口函数。
5. 使用聚合表达式查看整体趋势，再保留实例维度定位异常对象。
6. 对照 Grafana 图表、应用日志和变更记录验证原因。

## 参考资料

- [Prometheus Querying basics](https://prometheus.io/docs/prometheus/latest/querying/basics/)
- [Prometheus Query functions](https://prometheus.io/docs/prometheus/latest/querying/functions/)
- [Prometheus Operators](https://prometheus.io/docs/prometheus/latest/querying/operators/)
- [Prometheus Alerting rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)
