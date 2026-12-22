# Prometheus 高基数问题定位与治理实战

## 1. 什么是时间序列基数

Prometheus 中，一条时间序列由指标名和完整标签集合共同确定。

例如：

```text
http_requests_total{service="order",method="GET",status="200"}
http_requests_total{service="order",method="POST",status="200"}
http_requests_total{service="payment",method="GET",status="500"}
```

它们是三条不同的时间序列。即使指标名相同，只要标签集合不同，就是不同序列。

**基数（Cardinality）**通常指某个指标或标签组合可能产生、或实际产生的不同取值/时间序列数量。排障时必须说清楚统计口径：

- 指标时间序列数：某个指标当前或某个快照中有多少条不同的标签组合。
- 标签取值数：某个标签名在统计范围内出现多少种不同值。
- 全局活动序列数：Prometheus TSDB 当前维护的活动序列规模，不能简单用单份抓取文本快照代替。

## 2. 为什么高基数会成为问题

Prometheus 需要为每条时间序列维护索引、标签和样本相关的数据结构。序列数量持续增长，可能带来：

1. **内存压力**：活动序列及其索引需要内存，可能推高 Prometheus RSS。
2. **写入压力**：新序列不断出现时，创建序列和写入样本的成本增加。
3. **查询变慢**：选择器匹配大量序列、聚合大量数据，会增加查询开销。
4. **磁盘增长**：序列多、采样频繁、保留时间长，都会增加存储需求。
5. **故障放大**：某个 exporter 或应用突然生成大量动态标签，可能在短时间内造成资源压力。

高基数不是单独的故障结论。实际影响还取决于样本写入速率、标签长度、查询模式、保留策略、硬件资源和 Prometheus 配置。

## 3. 最常见的高风险标签

以下标签尤其需要审查：

| 标签示例 | 风险原因 | 更合适的处理 |
|---|---|---|
| `request_id` | 每个请求通常都不同 | 放到日志或 Trace |
| `trace_id` | 几乎每条链路都不同 | 使用分布式追踪系统 |
| `user_id` | 用户规模可能很大 | 在日志/业务分析系统中保存 |
| `订单号` | 业务对象持续增长 | 不作为常规指标标签 |
| 完整 URL | 路径参数导致值无限扩张 | 归一化为路由模板 |
| 动态异常文本 | 文本内容组合不可控 | 使用有限错误类型标签 |

例如，不建议：

```text
api_requests_total{path="/order/100001"}
api_requests_total{path="/order/100002"}
api_requests_total{path="/order/100003"}
```

更合适的方式是：

```text
api_requests_total{route="/order/{order_id}"}
```

这样可以把大量不同订单路径归并到一个有限的路由标签值。

## 4. 第一步：从 Prometheus 自身指标观察规模

先确认 Prometheus 版本和可用指标，再查询。常见的自监控指标包括：

```promql
prometheus_tsdb_head_series
```

观察 Head 中活动序列数量的变化趋势：

```promql
deriv(prometheus_tsdb_head_series[30m])
```

也可以观察当前序列规模：

```promql
prometheus_tsdb_head_series
```

注意：不同版本和发行方式暴露的自监控指标可能有差异。若查询无结果，先在 Prometheus 的指标页面确认指标是否存在，不要直接认定序列数量为零。

还可以结合以下指标观察资源压力（具体指标需以部署版本为准）：

```promql
process_resident_memory_bytes
rate(prometheus_tsdb_head_samples_appended_total[5m])
```

建议同时看：

- Head 活动序列数量是否持续增长。
- 样本追加速率是否同步增长。
- Prometheus 进程内存是否明显上升。
- 查询延迟和抓取失败是否恶化。
- 增长是否集中在某个 job、业务或 exporter。

单独看到序列数量高，并不能证明已经发生故障；应结合增长速度和资源指标判断。

## 5. 第二步：定位问题来自哪个指标或标签

### 5.1 使用 TSDB Status 页面

Prometheus 通常提供 TSDB Status 页面，可查看 Head 中的序列统计、标签统计和高频标签组合等信息。不同版本页面字段可能不同。

可通过 Prometheus Web UI 的 Status 菜单进入 TSDB Status。也可以查看官方 API 文档，确认当前版本支持的接口和返回结构。

### 5.2 使用分析工具检查文本快照

仓库配套脚本：

```bash
python "Python自动化运维/Prometheus指标基数分析.py" metrics.txt
```

从标准输入读取：

```bash
cat metrics.txt | python "Python自动化运维/Prometheus指标基数分析.py" --json
```

限制输出数量：

```bash
python "Python自动化运维/Prometheus指标基数分析.py" metrics.txt --top 10
```

工具可以帮助检查：

- 样本行数和指标名数量。
- 快照中不同标签组合对应的唯一序列数。
- 全局标签名的不同取值数。
- 每个指标内部各标签名的不同取值数。

**重要限制：**该脚本是针对常见 Prometheus 文本 exposition 样本行的轻量解析器，不是完整 Prometheus/OpenMetrics 解析器。它分析的是输入快照，不是 Prometheus TSDB 的实时活动序列；全局标签取值数也不能直接等同于某个标签对总序列数的贡献。

### 5.3 用 PromQL 辅助观察

查询某个指标当前返回多少条序列：

```promql
count(http_requests_total)
```

按业务维度统计：

```promql
count by (service) (http_requests_total)
```

按实例观察：

```promql
count by (instance) (http_requests_total)
```

这些查询统计的是查询时刻匹配到的序列数。它们有助于缩小范围，但不能自动找出所有高基数标签组合，也不应在已经严重过载的 Prometheus 上反复执行昂贵的全量查询。

## 6. 第三步：判断基数增长的来源

建议按以下顺序检查：

1. **确认时间范围**：对比问题发生前后的序列规模，判断是长期缓慢增长还是突然跳升。
2. **按 job 或业务分组**：找出贡献最大的采集目标。
3. **检查指标名**：确认哪些指标的序列数量增长最快。
4. **检查标签值**：重点检查 ID、完整 URL、异常文本、临时实例标识等动态字段。
5. **核对发布和配置变更**：检查 exporter 升级、埋点改造、服务扩容和标签规则变更。
6. **检查重复采集**：确认是否因抓取配置变化导致同一目标被重复发现或重复采集。

一个常见案例：

- 发布前：某接口指标每个服务只有几十条序列。
- 发布后：指标序列数量快速增长。
- 检查标签：发现新增了原始 URL 标签，URL 中包含订单 ID。
- 结论：动态路径把每个订单都变成了新的标签值。

这是一个示意案例，不代表真实生产环境的测试结果。

## 7. 第四步：治理方案

### 7.1 优先从埋点源头治理

最有效的方式通常是避免把高变化、高唯一性的字段设计成指标标签。

- 将原始 URL 改成路由模板。
- 将异常消息归类为有限的错误类型。
- 将用户 ID、订单 ID、请求 ID 移到日志或 Trace。
- 对标签值集合设置明确的业务边界。
- 在代码评审中检查新增指标和标签。

### 7.2 使用 relabel 限制不需要的标签

在确认业务语义后，可以通过 metric relabeling 丢弃不需要的标签：

```yaml
scrape_configs:
  - job_name: "example"
    static_configs:
      - targets: ["example-exporter:9100"]
    metric_relabel_configs:
      - action: labeldrop
        regex: "request_id|trace_id"
```

注意：

- 这会从采集到的样本中删除匹配的标签，可能导致原本不同的序列合并。
- 删除标签前必须确认不会造成不同业务对象的数据混淆。
- 这不能减少 exporter 在采集前已经产生的全部开销，也不能替代源头埋点治理。
- 不要直接复制到生产环境；先在测试环境验证查询、告警和仪表盘语义。

### 7.3 谨慎使用 labelkeep 和 drop

`labelkeep`、`labeldrop`、`drop` 等动作可以控制采集数据，但规则过宽可能误删必要维度，导致监控失去定位能力。

建议先盘点依赖该标签的：

- Grafana Dashboard。
- Prometheus 告警规则。
- 录制规则。
- 下游远程写入和数据消费。
- 运维排障查询。

治理前后应对比序列数量、告警行为和关键查询结果。

### 7.4 不要把所有问题都交给采样或缩短保留期

缩短 retention 主要影响历史数据保留和磁盘占用，不会自动解决 Head 中活动序列过多的问题。降低 scrape interval 会减少样本写入频率，但不会消除由动态标签导致的序列数量膨胀。

要区分三个维度：

- 序列数量：标签组合有多少。
- 样本写入速率：单位时间写入多少样本。
- 历史存储量：数据保留多久、占用多少磁盘。

三者相关，但不是同一个问题。

## 8. 变更前后验证清单

| 检查项 | 变更前 | 变更后 |
|---|---|---|
| 活动序列规模 | 记录基线 | 对比趋势 |
| 重点指标序列数 | 记录高值指标 | 确认是否下降 |
| 关键标签维度 | 确认业务语义 | 确认未误删 |
| 告警规则 | 检查匹配条件 | 检查触发和恢复 |
| Grafana 面板 | 记录关键查询 | 检查是否缺数据 |
| 内存和写入速率 | 记录基线 | 观察变化 |
| 抓取成功率 | 记录基线 | 确认没有恶化 |

不要只看序列数量下降就宣布治理成功。如果关键告警和业务维度也被删掉，监控质量反而可能下降。

## 9. 一个可执行的排障流程

```text
发现 Prometheus 内存或查询压力
            |
            v
查看活动序列数量和增长趋势
            |
            v
按 job / 指标定位主要贡献者
            |
            v
检查动态标签和值域
            |
            v
关联近期发布、埋点和采集配置变更
            |
            v
优先修复源头标签设计
            |
            v
必要时制定 relabel 规则并灰度
            |
            v
验证序列、告警、仪表盘和资源指标
            |
            v
记录治理结果并持续观察
```

## 10. 生产环境操作注意事项

- 不要在生产 Prometheus 过载时连续运行高成本全量查询。
- 不要未经评估就删除标签，避免告警和仪表盘失效。
- 不要把包含内部地址、敏感标签值或业务数据的 exposition 快照上传到公共仓库。
- 分析文件前先脱敏；离线脚本不会自动识别和清除敏感信息。
- 变更采集规则应经过评审、灰度、回滚准备和变更记录。
- 将序列增长趋势纳入容量观察，而不是只在故障时临时排查。

## 参考资料

- [Prometheus TSDB documentation](https://prometheus.io/docs/prometheus/latest/storage/)
- [Prometheus Configuration: metric_relabel_configs](https://prometheus.io/docs/prometheus/latest/configuration/configuration/)
- [Prometheus instrumentation practices](https://prometheus.io/docs/practices/instrumentation/)
- [Prometheus naming practices](https://prometheus.io/docs/practices/naming/)
- [Prometheus HTTP API](https://prometheus.io/docs/prometheus/latest/querying/api/)
