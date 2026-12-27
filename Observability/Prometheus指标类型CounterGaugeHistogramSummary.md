# Prometheus 指标类型：Counter、Gauge、Histogram、Summary

## Counter
Counter 只增不减，适合请求总数、错误总数和处理事件数。计算速率时使用 rate/increase，避免直接把累计值当作当前速率。

## Gauge
Gauge 可增可减，适合当前连接数、队列长度、内存占用和温度。对 Gauge 使用 rate 通常不符合指标语义。

## Histogram
Histogram 将观测值分桶，适合延迟和请求大小分布。多个实例的 bucket 可聚合，适合计算集群分位数。

## Summary
Summary 在客户端计算分位数，跨实例通常无法直接聚合成全局分位数。是否使用要结合采集端实现和分析需求。

## 常见错误
指标名称和单位不清、Counter 未做 rate、Histogram bucket 不合理、把高基数字段作为 label。

## 验收
每个指标明确类型、单位、标签集合和业务含义；仪表盘聚合结果与指标类型匹配。