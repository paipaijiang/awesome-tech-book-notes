# Prometheus 直方图分位数与延迟分析

## 1. 为什么平均延迟不够

平均值会掩盖少量慢请求。例如绝大多数请求很快，但少数请求卡住数秒，平均值可能仍然看起来正常。P95/P99 用于观察尾延迟，但必须理解指标类型和统计口径。

## 2. Histogram 的数据结构

Prometheus Histogram 通常暴露：
- _bucket：不同上界的累计观测数量。
- _sum：观测值总和。
- _count：观测总数。

bucket 是累计桶。例如 le="0.5" 表示观测值小于等于 0.5 秒的累计数量。Histogram 的桶边界由埋点配置决定，桶边界过粗会降低分位数估算精度。

## 3. 常见 PromQL

过去 5 分钟内请求延迟 P95（指标单位为秒，标签按服务聚合）：

    histogram_quantile(
      0.95,
      sum by (le, service) (
        rate(http_request_duration_seconds_bucket[5m])
      )
    )

P99：

    histogram_quantile(
      0.99,
      sum by (le, service) (
        rate(http_request_duration_seconds_bucket[5m])
      )
    )

平均延迟：

    sum by (service) (rate(http_request_duration_seconds_sum[5m]))
    /
    sum by (service) (rate(http_request_duration_seconds_count[5m]))

请求速率：

    sum by (service) (rate(http_request_duration_seconds_count[5m]))

使用 histogram_quantile 前必须保留 le 标签；如果先把 le 聚合掉，分位数就无法正确计算。

## 4. 分位数的解释边界

- Histogram 的分位数是根据桶分布估算，不是保存每个请求的精确分位数。
- 不要把不同实例各自算出的 P99 再简单求平均。
- 应先合并桶计数，再计算总体分位数。
- 不同服务的请求类型、超时策略和单位要保持一致。
- 低流量窗口样本少，分位数波动可能很大。

## 5. Histogram 与 Summary

Histogram 可在查询时按任意分组重新计算分位数，适合服务端聚合。Summary 通常在客户端计算分位数，不适合跨实例合并。选型需结合 Prometheus 客户端实现、指标规模和查询需求。

## 6. 桶边界设计

桶边界应覆盖业务常见延迟区间，并在 SLO 阈值附近提供足够分辨率。过多桶会增加时间序列数量和存储成本。不要把用户 ID、请求 ID 等高基数字段作为标签。

## 7. 排障时的组合视角

同时观察请求量、错误率、P50/P95/P99、实例分布、下游耗时、队列长度和资源使用率。P99 上升但 P50 正常，常提示长尾问题；全体分位数同步上升，则需排查整体容量或下游性能。

## 8. 验证清单

确认指标单位、桶边界、标签维度、rate 窗口、聚合维度和采样周期。通过已知测试数据验证查询结果，再将面板和告警规则投入使用。
