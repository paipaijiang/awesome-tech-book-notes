# Alertmanager 告警分组、抑制与通知路由

## 1. 职责边界

Prometheus 根据规则计算告警状态；Alertmanager 接收告警后负责去重、分组、抑制、静默和通知路由。告警规则回答“什么情况算异常”，Alertmanager 策略回答“哪些异常应该如何通知”。

## 2. 三个核心机制

- **Grouping**：把同一故障域的多条告警合并成通知，减少消息风暴。
- **Inhibition**：当上层故障告警存在时，抑制由它引发的下游告警通知。
- **Silence**：在明确时间范围内静默匹配标签的告警，常用于维护窗口。

降噪不等于少发消息。必须同时关注漏通知、通知延迟和故障发现时间。

## 3. 路由配置示例

下面是结构示意，接收器名称、标签和凭据需要替换为实际环境配置：

\`\`\`yaml
route:
  receiver: default
  group_by: ["alertname", "cluster", "service"]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers:
        - severity="critical"
      receiver: oncall-critical
      continue: false

receivers:
  - name: default
    # 配置实际通知集成
  - name: oncall-critical
    # 配置实际值班通知集成
\`\`\`

关键参数：
- \`group_by\`：定义哪些标签共同决定一个通知组。
- \`group_wait\`：新组首次通知前等待时间，便于合并短时间内到达的告警。
- \`group_interval\`：同一组新增告警后，距离下一次通知的等待时间。
- \`repeat_interval\`：未恢复告警重复提醒的间隔。

标签过少可能把无关告警合并；标签过多则难以聚合。是否把 instance 放进 group_by，取决于值班人员希望按服务聚合还是逐实例通知。

## 4. 抑制规则示例

节点不可达时，可以抑制同一节点上的应用探测告警：

\`\`\`yaml
inhibit_rules:
  - source_matchers:
      - alertname="NodeDown"
    target_matchers:
      - alertname="InstanceProbeFailed"
    equal: ["cluster", "instance"]
\`\`\`

source 和 target 必须通过 equal 标签落在同一故障域。若标签缺失或不一致，抑制可能不生效；若 equal 维度过宽，也可能错误隐藏其他节点的真实故障。

## 5. 静默的治理要求

静默应有明确的匹配条件、开始和结束时间、原因、申请人和变更/维护单关联。避免长期静默通配标签。维护结束后检查静默是否过期，避免告警永久失声。

## 6. 验证与演练

1. 使用 Alertmanager 对应版本的配置检查命令验证 YAML。
2. 在测试环境发送同组多条告警，确认分组效果。
3. 模拟 source 告警触发，确认 target 告警是否被抑制。
4. 恢复 source，确认 target 告警按预期重新通知。
5. 创建短时静默，验证匹配范围、到期时间和恢复通知。
6. 检查通知接收端失败、超时和重试行为。

不要只验证配置能加载，还要验证通知实际到达。

## 7. 运营指标

建议观察：
- 通知总量、重复通知率和每组告警数量。
- 抑制数量、静默数量及长期静默比例。
- 通知发送成功率、失败率和端到端延迟。
- 告警触发到首次通知的耗时。
- 值班人员反馈的误报、漏报和错误聚合数量。

分组和抑制策略应结合真实告警样本定期复盘，并保留变更记录。
