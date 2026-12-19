# 告警关联算法实战：使用 Python 实现告警指纹、时间窗口和拓扑关联

> 本文目标：从零实现一个小型告警关联引擎。它不依赖大模型，先用明确、可解释的规则，把可能属于同一次故障的告警归并到同一个事件（Incident）中。
>
> 示例中的应用、告警和拓扑全部是虚构数据，仅用于教学，不代表任何真实生产环境。

## 一、先理解：为什么需要告警关联？

假设某个系统出现了一次故障，监控平台陆续产生了这些告警：

| 时间 | 应用 | 告警 |
|---|---|---|
| 10:00:01 | order-api | CPU 使用率超过 90% |
| 10:00:08 | order-api | 请求响应时间超过阈值 |
| 10:00:15 | payment-api | 调用 order-api 超时 |
| 10:00:22 | order-api | 接口错误率升高 |
| 10:30:00 | login-api | 登录失败率升高 |

如果每条告警都单独通知运维人员，前四条可能让人误以为发生了四次故障。实际上，它们很可能是同一次故障在不同位置产生的表现。最后一条则可能是完全独立的问题。

告警关联要解决的就是：

- 哪些告警可能属于同一次故障？
- 哪些告警应该组成一个事件？
- 新告警应该加入已有事件，还是创建新事件？
- 为什么系统认为它们有关联？

先记住三个概念：

- **告警（Alert）**：监控系统发现某个指标或条件异常后产生的一条记录。
- **事件（Incident）**：把一组可能属于同一次故障的告警组织起来形成的故障上下文。
- **根因（Root Cause）**：导致故障发生的原因。告警关联只能帮助缩小范围，不能直接证明根因。

因此，不能把“关联到同一个事件”理解成“已经找到了根因”。

## 二、整体实现思路

第一版只做四件事：

1. 生成告警指纹：识别告警是不是同一种问题。
2. 判断时间窗口：两条告警是否发生得足够接近。
3. 判断资源和应用关系：是否来自同一个应用，或者存在已知拓扑关系。
4. 计算关联分数：综合证据决定加入事件还是新建事件。

处理流程：

```mermaid
flowchart TD
    A[收到一条新告警] --> B[标准化告警字段]
    B --> C[生成告警指纹]
    C --> D[查找时间窗口内的活动事件]
    D --> E[计算同应用/同资源/拓扑关系]
    E --> F[计算可解释关联分数]
    F --> G{是否达到关联阈值?}
    G -- 是 --> H[加入得分最高的事件]
    G -- 否 --> I[创建新事件]
    H --> J[记录关联理由和分数]
    I --> J
```

这里有一个重要原则：**先用规则产生可解释结果，再考虑是否需要模型辅助。** 第一版不需要让 LLM 自己猜哪些告警有关。

## 三、准备项目目录

创建一个目录，例如：

```text
alert-correlation-demo/
├── correlation.py
├── test_correlation.py
└── README.md
```

需要 Python 3.10 或更高版本。本文只使用 Python 标准库，不需要安装第三方依赖。

在终端进入目录后运行：

```bash
python --version
```

确认 Python 版本后，再创建下面的代码文件。

## 四、第一步：定义统一的告警结构

不同监控系统的告警字段可能不同。有的叫 appid，有的叫 service，有的叫 instance。不要让关联算法直接依赖每一种监控平台的原始格式。

先把数据转换成统一结构。

在 `correlation.py` 中写入：

```python
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Optional
from collections import defaultdict
import hashlib
import json


@dataclass
class Alert:
    alert_id: str
    app: str
    resource: str
    alert_name: str
    description: str
    severity: str
    starts_at: datetime
    fingerprint: str = ""


@dataclass
class Incident:
    incident_id: str
    app_set: set[str] = field(default_factory=set)
    alerts: list[Alert] = field(default_factory=list)
    created_at: Optional[datetime] = None
    last_seen_at: Optional[datetime] = None
    status: str = "OPEN"
    relations: list[dict] = field(default_factory=list)
```

逐个解释：

- `alert_id`：告警唯一编号，用于区分每一条告警。
- `app`：应用标识，例如 order-api。
- `resource`：具体资源，例如某台主机、某个容器或某个实例。
- `alert_name`：标准化后的告警名称。
- `description`：告警描述，主要用于展示和辅助判断。
- `severity`：告警级别，例如 warning、critical。
- `starts_at`：告警开始时间。
- `fingerprint`：告警指纹，后面生成。
- `Incident`：事件对象，保存事件包含的应用、告警、时间和关联理由。

为什么用统一结构？因为以后接 Prometheus、CAT 或其他监控平台时，只需要分别编写数据适配器，把原始数据转换成 Alert，关联算法本身不必跟着每个接口变化。

## 五、第二步：生成告警指纹

### 5.1 指纹是什么？

可以把告警指纹理解为告警的“身份证特征”。

例如：

- order-api 的 CPU 使用率超过 90%
- order-api 的 CPU 使用率超过 95%

如果我们希望识别它们属于同一种告警类型，就不能把具体数值直接放进指纹。

再看两个例子：

- order-api 的 CPU 使用率过高
- login-api 的 CPU 使用率过高

它们属于同一种告警类型，但来自不同应用。到底要不要把应用放入指纹，取决于业务设计。

本例采用两个层次：

- **类型指纹**：告警名称 + 资源类型，不包含应用，用于识别相同类型。
- **实例指纹**：应用 + 资源 + 告警名称，用于识别同一对象上的重复告警。

本例约定资源字段采用 `资源类型:资源标识` 格式，例如 `host:server-01`、`pod:payment-01`。如果实际资源标识没有稳定的类型前缀（例如只有 IP、Pod 名或 `namespace/pod`），不要从字符串中猜类型，应在标准化模型中单独增加 `resource_type` 字段。

### 5.2 编写指纹函数

继续在 `correlation.py` 中添加：

```python
def make_fingerprint(alert: Alert) -> str:
    parts = [
        alert.app.strip().lower(),
        alert.resource.strip().lower(),
        alert.alert_name.strip().lower(),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def make_type_fingerprint(alert: Alert) -> str:
    parts = [
        alert.resource.split(":")[0].strip().lower(),
        alert.alert_name.strip().lower(),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
```

调用方式：

```python
alert = Alert(
    alert_id="A001",
    app="order-api",
    resource="host:server-01",
    alert_name="CPU_HIGH",
    description="CPU 使用率超过 90%",
    severity="critical",
    starts_at=datetime.fromisoformat("2026-12-17T10:00:00+00:00"),
)

print(make_fingerprint(alert))
print(make_type_fingerprint(alert))
```

注意：指纹不是越复杂越好。第一版应优先选稳定字段。不要把告警发生时间、当前 CPU 数值、动态错误文本等容易变化的字段直接放进指纹，否则同一种告警每次都会得到不同指纹。

生产环境还要考虑：
- 标签顺序是否固定；
- 空字段如何处理；
- 告警名称是否有统一规范；
- 同一指标的不同阈值是否需要区分；
- 资源重建后实例标识是否会变化。

## 六、第三步：判断时间窗口

时间是告警关联中最基础的证据之一。

例如，10:00 发生 CPU 告警，10:01 发生接口超时，时间上比较接近；如果另一个告警发生在第二天，就不能仅凭时间认为它们属于同一次故障。

定义一个时间窗口，例如 10 分钟：

```python
def within_time_window(
    alert_time: datetime,
    incident_last_seen: datetime,
    window_minutes: int = 10,
) -> bool:
    delta = abs(alert_time - incident_last_seen)
    return delta <= timedelta(minutes=window_minutes)
```

这里使用绝对时间差，是为了兼容迟到告警：某条告警可能由于采集或传输延迟，在另一条告警之后才到达，但它的实际发生时间更早。

不过，生产环境要区分两个时间：

- **事件发生时间**：监控系统认为异常实际开始的时间。
- **平台接收时间**：我们的告警平台真正收到这条数据的时间。

不能只保存一个时间字段。否则排查“告警为什么晚到”时会缺少证据。

## 七、第四步：建立应用拓扑关系

时间接近不代表一定有关联。还需要知道应用之间是否存在调用关系。

假设虚构的调用关系如下：

```text
web-portal
    |
    v
order-api
    |
    v
payment-api
```

如果 order-api 异常，调用它的 web-portal 可能出现请求失败；它调用的 payment-api 也可能出现超时或异常。具体方向要结合真实调用链判断，不能只因为两个应用在一张拓扑图上相邻就认定存在因果关系。

第一版先用无向邻接关系做候选筛选：

```python
class Topology:
    def __init__(self, edges: list[tuple[str, str]]):
        self.neighbors = defaultdict(set)
        for left, right in edges:
            self.neighbors[left].add(right)
            self.neighbors[right].add(left)

    def related(self, app_a: str, app_b: str) -> bool:
        return (
            app_a == app_b
            or app_b in self.neighbors.get(app_a, set())
        )
```

初始化：

```python
topology = Topology([
    ("web-portal", "order-api"),
    ("order-api", "payment-api"),
    ("order-api", "inventory-api"),
])
```

验证：

```python
print(topology.related("order-api", "payment-api"))  # True
print(topology.related("order-api", "login-api"))    # False
```

这里是简化版拓扑。真实系统通常需要保存调用方向、调用类型、环境、集群、有效时间和数据来源。拓扑数据过期或不完整时，应把“没有查到关系”视为未知，而不是证明两个应用没有关系。

## 八、第五步：计算可解释的关联分数

现在我们有三类证据：

1. 同一个应用；
2. 同一个资源；
3. 应用之间存在拓扑关系；
4. 告警时间接近；
5. 告警指纹相同。

为每种证据设置一个分值。下面的分值只是教学示例，不是通用行业标准。

| 证据 | 示例分值 |
|---|---:|
| 同一个应用 | 30 |
| 同一个资源 | 25 |
| 拓扑直接相邻 | 20 |
| 告警指纹相同 | 15 |
| 时间在 2 分钟内 | 10 |
| 时间在 10 分钟内 | 5 |

同一个资源通常也意味着同一个应用，因此这两个特征可能高度相关。下面的教学代码仍将它们分别计分，以展示多特征评分的写法；这会带来重复加权风险，不能直接照搬到生产。生产实现应通过历史样本校准，或设置互斥/封顶规则，避免同一事实被重复加分。

添加评分函数：

```python
def score_alert_to_incident(
    alert: Alert,
    incident: Incident,
    topology: Topology,
) -> tuple[int, list[str]]:
    if not incident.alerts:
        return 0, []

    score = 0
    reasons = []
    latest_alert = max(incident.alerts, key=lambda item: item.starts_at)

    if alert.app in incident.app_set:
        score += 30
        reasons.append("同一个应用")

    if any(
        alert.resource == old.resource
        for old in incident.alerts
    ):
        score += 25
        reasons.append("同一个资源")

    if any(
        topology.related(alert.app, old.app)
        for old in incident.alerts
    ):
        score += 20
        reasons.append("应用之间存在拓扑邻接关系")

    if any(
        alert.fingerprint == old.fingerprint
        for old in incident.alerts
    ):
        score += 15
        reasons.append("告警指纹相同")

    delta = abs(alert.starts_at - latest_alert.starts_at)
    if delta <= timedelta(minutes=2):
        score += 10
        reasons.append("时间间隔不超过 2 分钟")
    elif delta <= timedelta(minutes=10):
        score += 5
        reasons.append("时间间隔不超过 10 分钟")

    return score, reasons
```

为什么要返回 `reasons`？

因为运维人员不能只看到“关联分数 80”，还应该知道为什么是 80。可解释性可以帮助判断规则是否合理，也方便后续审计和调参。

注意：这里的分数不是概率。80 分不代表有 80% 的概率属于同一故障。它只是按当前规则计算出的证据分。

## 九、第六步：把告警加入事件，或创建新事件

现在实现主流程。

```python
class AlertCorrelationEngine:
    def __init__(
        self,
        topology: Topology,
        time_window_minutes: int = 10,
        threshold: int = 45,
    ):
        self.topology = topology
        self.time_window_minutes = time_window_minutes
        self.threshold = threshold
        self.incidents: list[Incident] = []
        self.counter = 0

    def process(self, alert: Alert) -> tuple[Incident, str, int, list[str]]:
        alert.fingerprint = make_fingerprint(alert)

        candidates = []
        for incident in self.incidents:
            if incident.status != "OPEN":
                continue

            if incident.last_seen_at is None:
                continue

            if not within_time_window(
                alert.starts_at,
                incident.last_seen_at,
                self.time_window_minutes,
            ):
                continue

            score, reasons = score_alert_to_incident(
                alert,
                incident,
                self.topology,
            )
            candidates.append((score, incident, reasons))

        if candidates:
            candidates.sort(key=lambda item: item[0], reverse=True)
            best_score = candidates[0][0]
            best_candidates = [item for item in candidates if item[0] == best_score]
            if best_score >= self.threshold and len(best_candidates) > 1:
                self.counter += 1
                incident = Incident(
                    incident_id=f"INC-{self.counter:04d}",
                    app_set={alert.app},
                    alerts=[alert],
                    created_at=alert.starts_at,
                    last_seen_at=alert.starts_at,
                )
                reasons = ["多个候选事件最高分并列，拒绝自动合并"]
                incident.relations.append({"alert_id": alert.alert_id, "score": best_score, "reasons": reasons})
                self.incidents.append(incident)
                return incident, "AMBIGUOUS", best_score, reasons

            if best_score >= self.threshold:
                _, best_incident, best_reasons = best_candidates[0]
                best_incident.alerts.append(alert)
                best_incident.app_set.add(alert.app)
                best_incident.last_seen_at = max(best_incident.last_seen_at, alert.starts_at)
                best_incident.relations.append({
                    "alert_id": alert.alert_id,
                    "score": best_score,
                    "reasons": best_reasons,
                })
                return best_incident, "JOINED", best_score, best_reasons

        self.counter += 1
        incident = Incident(
            incident_id=f"INC-{self.counter:04d}",
            app_set={alert.app},
            alerts=[alert],
            created_at=alert.starts_at,
            last_seen_at=alert.starts_at,
        )
        incident.relations.append({
            "alert_id": alert.alert_id,
            "score": 0,
            "reasons": ["没有找到达到阈值的已有事件，创建新事件"],
        })
        self.incidents.append(incident)
        return incident, "CREATED", 0, ["创建新事件"]
```

主流程做了什么？

- 只检查 OPEN 状态的事件；
- 只检查时间窗口内的候选事件；
- 对候选事件计算关联分数；
- 选择分数最高的事件；
- 达到阈值就加入；
- 没有达到阈值就创建新事件。

这里必须处理最高分并列：当前示例代码在最高分并列且达到阈值时返回 `AMBIGUOUS`，新建独立事件并等待人工确认，不会随意选择列表中的第一个事件。生产环境还可以把最高分与第二名分差过小纳入拒判条件。

## 十、完整运行示例

在 `correlation.py` 最后添加：

```python
def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value)


def demo():
    topology = Topology([
        ("web-portal", "order-api"),
        ("order-api", "payment-api"),
        ("order-api", "inventory-api"),
    ])

    engine = AlertCorrelationEngine(
        topology=topology,
        time_window_minutes=10,
        threshold=45,
    )

    samples = [
        Alert(
            "A001", "order-api", "host:server-01",
            "CPU_HIGH", "CPU 使用率超过 90%", "critical",
            parse_time("2026-12-17T10:00:00"),
        ),
        Alert(
            "A002", "order-api", "host:server-01",
            "LATENCY_HIGH", "接口响应时间升高", "warning",
            parse_time("2026-12-17T10:01:00"),
        ),
        Alert(
            "A003", "payment-api", "pod:payment-01",
            "REQUEST_TIMEOUT", "调用超时", "critical",
            parse_time("2026-12-17T10:02:00"),
        ),
        Alert(
            "A004", "login-api", "host:login-01",
            "LOGIN_ERROR", "登录失败率升高", "warning",
            parse_time("2026-12-17T10:30:00"),
        ),
    ]

    for alert in samples:
        incident, action, score, reasons = engine.process(alert)
        print(
            f"{alert.alert_id} -> {incident.incident_id} | "
            f"{action} | score={score} | reasons={reasons}"
        )

    print("\\n事件汇总：")
    for incident in engine.incidents:
        alert_ids = [item.alert_id for item in incident.alerts]
        print(
            f"{incident.incident_id}: "
            f"apps={sorted(incident.app_set)}, "
            f"alerts={alert_ids}"
        )


if __name__ == "__main__":
    demo()
```

运行：

```bash
python correlation.py
```

你应该能看到类似这样的结果：

```text
A001 -> INC-0001 | CREATED | score=0 | reasons=['创建新事件']
A002 -> INC-0001 | JOINED | score=65 | reasons=[...]
A003 -> INC-0002 | CREATED | score=0 | reasons=['创建新事件']
A004 -> INC-0003 | CREATED | score=0 | reasons=['创建新事件']

事件汇总：
INC-0001: apps=['order-api'], alerts=['A001', 'A002']
INC-0002: apps=['payment-api'], alerts=['A003']
INC-0003: apps=['login-api'], alerts=['A004']
```

说明：以上输出用于展示预期行为。按照本文当前代码，A003 与 order-api 有拓扑关系且发生时间相差 1 分钟，得分为 30（拓扑 20 + 2 分钟内 10），低于阈值 45，因此它会创建新事件，而不是加入 INC-0001。为了避免示例输出与代码不一致，真正运行时应以程序打印结果为准。这个差异也提醒我们：阈值必须结合实际样本校准，不能为了让演示结果好看而随意改写输出。

## 十一、增加单元测试

算法不能只靠“跑起来看着正常”。至少要测试关键边界。

在 `test_correlation.py` 中写入：

```python
import unittest
from datetime import datetime, timedelta, timezone

from correlation import (
    Alert,
    AlertCorrelationEngine,
    Incident,
    Topology,
    make_fingerprint,
    within_time_window,
    score_alert_to_incident,
)


class CorrelationTests(unittest.TestCase):
    def make_alert(self, alert_id, app, resource, name, minute):
        return Alert(
            alert_id=alert_id,
            app=app,
            resource=resource,
            alert_name=name,
            description="demo",
            severity="warning",
            starts_at=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc) + timedelta(minutes=minute),
        )

    def test_same_alert_has_same_fingerprint(self):
        a = self.make_alert("A1", "order-api", "host:01", "CPU_HIGH", 0)
        b = self.make_alert("A2", "order-api", "host:01", "CPU_HIGH", 1)
        self.assertEqual(make_fingerprint(a), make_fingerprint(b))

    def test_time_window(self):
        base = datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc)
        self.assertTrue(within_time_window(base, base + timedelta(minutes=5), 10))
        self.assertFalse(within_time_window(base, base + timedelta(minutes=11), 10))

    def test_tied_best_incidents_are_not_merged(self):
        topology = Topology([("app-a", "app-c"), ("app-b", "app-c")])
        engine = AlertCorrelationEngine(topology=topology, time_window_minutes=10, threshold=25)
        engine.process(self.make_alert("A1", "app-a", "host:a", "CPU_HIGH", 0))
        engine.process(self.make_alert("A2", "app-b", "host:b", "CPU_HIGH", 0))

        incident, action, score, reasons = engine.process(
            self.make_alert("A3", "app-c", "host:c", "TIMEOUT", 1)
        )
        self.assertEqual(action, "AMBIGUOUS")
        self.assertEqual(score, 30)
        self.assertIn("多个候选事件最高分并列，拒绝自动合并", reasons)
        self.assertEqual(len(incident.alerts), 1)
        self.assertEqual(len(engine.incidents), 3)

    def test_topology_score_is_explainable(self):
        topology = Topology([("order-api", "payment-api")])
        old = self.make_alert("A1", "order-api", "host:01", "CPU_HIGH", 0)
        old.fingerprint = make_fingerprint(old)
        incident = Incident(
            incident_id="INC-1",
            app_set={"order-api"},
            alerts=[old],
            created_at=old.starts_at,
            last_seen_at=old.starts_at,
        )
        new = self.make_alert("A2", "payment-api", "pod:02", "TIMEOUT", 1)
        new.fingerprint = make_fingerprint(new)

        score, reasons = score_alert_to_incident(new, incident, topology)
        self.assertGreater(score, 0)
        self.assertIn("应用之间存在拓扑邻接关系", reasons)


if __name__ == "__main__":
    unittest.main()
```

运行：

```bash
python -m unittest -v
```

这三个测试分别验证：
- 相同应用、资源和告警名称能够生成相同指纹；
- 时间窗口边界是否生效；
- 拓扑关系是否能产生分数，并留下可读理由。

后续还应补充：空字段、重复告警、迟到告警、事件已关闭、多个候选事件同分、拓扑数据缺失等测试。

## 十二、这只是教学版，生产环境还缺什么？

不要把上面的内存版代码直接部署到生产环境。它用于理解算法，不具备生产级可靠性。

| 问题 | 教学版 | 生产环境建议 |
|---|---|---|
| 事件存储 | Python 列表 | 数据库持久化 |
| 并发处理 | 单进程顺序执行 | 消息队列、幂等和并发控制 |
| 重复告警 | 未完整处理 | 指纹去重、重复计数和时间更新 |
| 事件关闭 | 仅有状态字段 | 恢复条件、超时和人工关闭 |
| 拓扑 | 简单无向图 | 带方向、环境、版本和有效期的关系 |
| 评分 | 固定权重 | 历史故障样本校准 |
| 误关联 | 自动加入 | 低置信度待确认、支持拆分 |
| 审计 | 内存理由 | 保存每次评分的证据和规则版本 |

### 12.1 一定要做幂等

同一条告警可能被轮询接口重复拉取。如果每次拉取都创建一条新记录，就会产生大量重复数据。

可以把告警来源 ID、指纹和发生时间组合起来做幂等判断。更稳妥的方式是由数据库建立唯一约束，并在重复写入时更新最后观察时间和重复次数。

### 12.2 事件合并和拆分必须支持

关联算法不是永远正确的。

- **误合并**：两个独立故障被合并成一个事件，需要拆分。
- **误拆分**：同一次故障被分成多个事件，需要合并。

因此事件中心应保留关联历史、操作人、操作时间和操作理由。不能只保存最终结果，否则出错后无法解释。

### 12.3 不能把拓扑邻接当成因果关系

A 调用 B，只说明它们存在调用关系。A 的告警和 B 的告警同时出现，也不代表 A 一定是 B 的根因。

如果要推断根因，还需要结合：
- 调用链错误率和耗时；
- 资源指标变化；
- 变更、发布记录；
- 日志和 CAT 证据；
- 故障发生的先后顺序；
- SOP 中记录的排查步骤。

### 12.4 评分规则要版本化

例如今天阈值是 45，明天调整为 55。必须记录当时使用的规则版本、阈值和证据，否则历史事件无法复现。

## 十三、如何接入现有 AIOps 告警分析流程？

可以把这套算法放在“告警接入”和“SOP/RCA 分析”之间：

```mermaid
flowchart TD
    A[Prometheus/告警接口] --> B[告警标准化]
    B --> C[去重与指纹]
    C --> D[告警关联引擎]
    D --> E[事件中心]
    E --> F[SOP 匹配]
    E --> G[拓扑与监控证据采集]
    E --> H[变更/发布/CAT/日志]
    F --> I[RCA 根因分析]
    G --> I
    H --> I
    I --> J[证据链与运维报告]
```

这意味着：
- 告警关联负责回答“哪些告警可能属于同一次故障”；
- 事件中心负责保存故障上下文和生命周期；
- SOP 负责指导排查；
- RCA 负责综合证据判断根因；
- Agent/Skills 负责按流程调用工具和组织结果。

不要让告警关联算法直接承担根因判定，也不要让大模型凭空补齐监控数据。

### 建议的第一版落地顺序

1. 先统一告警字段，明确 appid、资源、告警名称、发生时间和来源 ID。
2. 实现指纹和幂等去重。
3. 实现同应用、同资源和时间窗口关联。
4. 接入可信的应用拓扑关系。
5. 保存评分、理由和规则版本。
6. 用历史告警回放，人工检查误合并和误拆分。
7. 最后再考虑模型辅助：例如从告警描述中提取标准化特征，或给低置信度事件提供解释建议。

## 十四、练习题

建议按顺序完成，不要一次把所有功能都加上。

**练习 1：调整时间窗口**

把默认 10 分钟改成 5 分钟，观察迟到告警和跨时间窗口告警的处理变化。

**练习 2：增加环境字段**

给 Alert 增加 `environment`，例如 test、uat、prod。要求不同环境的告警不能直接关联。

**练习 3：增加恢复告警**

新增 `status` 或 `ends_at` 字段。告警恢复后更新事件状态，但不要因为单条告警恢复就立即关闭整个事件。

**练习 4：输出 JSON**

把事件和关联理由输出为 JSON，方便后续通过 API 提供给前端。

**练习 5：历史数据回放**

准备一批脱敏历史告警，统计：
- 事件数量；
- 平均每个事件包含多少条告警；
- 人工确认的误合并数量；
- 人工确认的误拆分数量；
- 从第一条告警到事件形成的耗时。

## 十五、最后总结

这一篇最重要的不是记住某个评分数字，而是理解告警关联的证据链：

- 指纹：告警是不是同一类、同一对象上的重复问题？
- 时间：它们是不是在相近时间发生？
- 资源：它们是不是影响同一台主机、容器或实例？
- 拓扑：它们涉及的应用之间是否存在真实关系？
- 评分：系统依据哪些证据作出关联决定？
- 事件：把相关告警组织起来，供后续 SOP 和 RCA 使用。

第一版规则引擎的价值，是让每一次关联都有迹可循、能够解释、能够复盘。等规则和数据质量稳定后，再引入模型辅助处理复杂描述和低置信度场景，才更容易做出可靠的 AIOps 系统。
