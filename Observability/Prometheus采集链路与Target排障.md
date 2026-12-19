# Prometheus 采集链路与 Target 排障

> 从运维视角拆解 Prometheus 如何发现目标、抓取指标和保存时间序列。配置示例用于理解，实际字段应结合 Prometheus 版本与部署方式验证。

## 1. 指标如何进入 Prometheus

~~~text
应用 / Exporter
      |
      | HTTP /metrics
      v
Service Discovery
      |
Relabeling（目标与标签处理）
      |
Scrape（定时抓取）
      |
样本校验与 TSDB
      |
PromQL / Alerting Rules
~~~

Prometheus 通常主动拉取目标的指标端点。目标暴露 /metrics，Prometheus 按 scrape_interval 定时请求并解析样本。Pushgateway 是短生命周期任务的补充方案，不应理解为所有业务都改成推送指标的通用入口。

## 2. Target 页面重点字段

- UP：最近一次抓取成功。
- DOWN：抓取失败，页面通常展示错误信息。
- Last Scrape：最近一次抓取时间。
- Scrape Duration：本次抓取耗时。
- Labels：目标最终保留的标签。
- Last Scrape Error：最近抓取错误。

PromQL 示例：

~~~promql
up
up{job="node-exporter"}
sum by (job) (up == 0)
~~~

up=0 表示抓取失败，不一定代表被监控应用进程退出。网络不通、认证失败或指标端点超时也会造成 DOWN。

## 3. 静态配置示例

~~~yaml
global:
  scrape_interval: 30s
  scrape_timeout: 10s
  evaluation_interval: 30s

scrape_configs:
  - job_name: "node-exporter"
    static_configs:
      - targets:
          - "10.0.0.11:9100"
          - "10.0.0.12:9100"
~~~

scrape_timeout 不能大于 scrape_interval；目标地址必须从 Prometheus 运行环境可达。生产环境通常结合服务发现，而不是长期手工维护大量静态 IP。

## 4. Target DOWN 分层排查

| 错误线索 | 可能原因 |
|---|---|
| connection refused | 目标端口未监听或主动拒绝 |
| i/o timeout / deadline exceeded | 网络丢包、目标过载、抓取超时 |
| no such host | DNS 解析失败 |
| HTTP 401/403 | 认证或授权配置 |
| HTTP 404 | metrics path 配错 |
| HTTP 5xx | Exporter 或代理服务异常 |

先查看 Targets 页面 Last Scrape Error，再从 Prometheus 所在网络环境复现：

~~~bash
getent hosts <target-host>
nc -vz <target-host> <port>
curl -v --max-time 5 http://<target-host>:<port>/metrics
~~~

若 Prometheus 跑在容器或 Kubernetes 中，应从对应 Pod / 网络命名空间验证，不能只在运维笔记本上 curl 成功就认定链路正常。

随后检查 Exporter 进程、监听端口、/metrics 返回、权限、日志和指标生成耗时。

## 5. 配置检查与抓取指标

~~~bash
promtool check config prometheus.yml
~~~

配置重载方式取决于部署参数与平台能力，不能默认所有环境都开放 HTTP reload 接口。

常见自监控指标（名称和可用性以版本为准）：

~~~promql
scrape_duration_seconds
scrape_samples_scraped
scrape_samples_post_metric_relabeling
scrape_series_added
~~~

观察抓取耗时是否接近 timeout、单目标样本数是否异常增长、relabeling 后样本数是否骤降、新增时间序列是否突然增多。

## 6. 标签基数与数据量治理

把 user_id、订单号、请求 UUID 放入 Prometheus label，可能让每个不同值都创建新的时间序列，增加内存、索引和查询成本。

通常不应把用户 ID、订单 ID、请求唯一 ID、完整动态 URL、任意错误堆栈作为指标标签。可使用有限枚举的业务类型、路由模板、状态码类别等低基数维度。详细请求信息更适合放在日志或 Trace 中。

## 7. 抓取正常但查询没有数据

1. 指标名是否正确，是否发生重命名？
2. 标签过滤条件是否过于严格？
3. 指标是否在目标端实际暴露？
4. 是否被 metric_relabel_configs 丢弃？
5. 查询时间范围是否覆盖抓取时间？
6. 是否混淆多个 Prometheus、租户或数据源？
7. recording rule 或远程写入链路是否异常？

up=1 只能说明抓取成功，不代表每个预期业务指标都存在。

## 8. 值班排障记录模板

~~~text
故障时间：
受影响 Prometheus / 集群：
Job / Instance：
Target 状态：
Last Scrape Error：
Scrape Duration：
Prometheus 所在网络环境：
目标 /metrics 检查结果：
配置或发布变更：
是否存在样本数 / 基数异常：
恢复动作：
恢复验证：
根因与后续措施：
~~~

## 参考资料

- Prometheus Configuration：https://prometheus.io/docs/prometheus/latest/configuration/configuration/
- Jobs and instances：https://prometheus.io/docs/concepts/jobs_instances/
- Instrumentation practices：https://prometheus.io/docs/practices/instrumentation/
- promtool：https://prometheus.io/docs/prometheus/latest/command-line/promtool/
