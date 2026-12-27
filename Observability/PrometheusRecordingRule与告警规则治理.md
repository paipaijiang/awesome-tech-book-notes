# Prometheus Recording Rule 与告警规则治理

## Recording Rule
Recording Rule 将复杂或高频 PromQL 预计算为新时间序列，降低仪表盘和告警查询成本。规则命名应体现对象、指标和聚合维度。

## 告警规则
告警需包含 expr、持续时间、严重级别、责任团队、摘要和处置说明。阈值应与 SLO、容量和业务影响关联。

## 规则验证
```bash
promtool check rules rules.yml
promtool test rules test.yml
```

## 常见问题
标签维度不一致导致 join 失败；聚合丢失必要维度；短暂尖峰引发告警抖动；规则过多导致查询负载高。

## 发布治理
代码评审、版本控制、测试环境验证和灰度发布。删除规则前检查仪表盘和下游告警依赖。

## 验收
规则语法通过，测试用例覆盖正常/异常边界，告警触发与恢复符合预期。