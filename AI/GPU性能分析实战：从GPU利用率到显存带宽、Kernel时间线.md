# GPU 性能分析实战：从 GPU 利用率到显存带宽、Kernel 时间线

> 目标：面对“模型推理变慢、GPU 利用率不高、显存快满了”等现象，建立从业务指标到 GPU 内核的分层排查方法。本文以运维视角组织，不假设一定拥有 GPU 节点管理员权限，也不把监控面板上的单个百分比当作结论。

## 1. 先分清：用户感受到的慢，和 GPU 忙不忙不是一回事

大模型在线推理至少要同时观察服务层和 GPU 层。

### 1.1 服务层指标

| 指标 | 含义 | 主要反映什么 |
|---|---|---|
| 请求延迟 | 请求进入服务到完成的耗时 | 用户整体体验 |
| TTFT | Time To First Token，首 Token 延迟 | 排队、Prefill、首 Token 生成等 |
| TPOT / ITL | 每个输出 Token 平均耗时 / 相邻 Token 间隔 | Decode 阶段的持续生成速度 |
| Output tokens/s | 输出 Token 吞吐 | 生成能力，需说明统计口径 |
| Requests/s | 每秒处理请求数 | 服务吞吐 |
| Queue time | 请求在队列中等待的时间 | 调度与容量压力 |

不同推理框架对 TPOT、ITL、吞吐的定义和统计窗口可能不同。比较数据前先确认口径、是否包含排队时间、是否按请求或按 Token 聚合。

### 1.2 GPU 层指标

| 指标 | 能说明什么 | 不能直接说明什么 |
|---|---|---|
| GPU 利用率 | 采样窗口内 GPU 是否有工作在执行 | 不能等同于 Tensor Core 利用率或算力效率 |
| 显存使用量 | 已分配/已占用显存规模（具体口径看工具） | 不能单独说明显存带宽是否饱和 |
| 显存带宽 | 数据传输速率或估算值 | 不能仅凭显存容量推断 |
| 功耗、温度、频率 | 设备运行状态和可能的功耗/温度限制 | 不能单独定位某个 Kernel |
| SM/CU 活跃度、占用率 | 计算单元活动和资源占用情况 | 不同厂商指标定义不可直接画等号 |

**GPU 利用率 95% 不代表算力已经达到峰值；GPU 利用率 20% 也不必然代表性能浪费。** 请求很少、Kernel 很短、CPU 正在准备下一批数据时，GPU 利用率可能不高，但系统可能已经满足当前负载。

## 2. 排查前先固定测试条件

性能数据只有在条件可比较时才有意义。至少记录：

- GPU 型号、数量、驱动、CUDA 或 ROCm 版本。
- 模型名称、模型版本、权重精度/量化方式。
- 输入 Token 长度、输出 Token 长度及其分布。
- 并发数、Batch size、请求速率、是否启用连续批处理。
- 是否启用 Prefix Cache、KV Cache、张量并行等功能。
- 测试持续时间、预热方式、统计窗口。
- 服务实例数、Router/Worker 调度策略、请求是否经过排队。

不要拿“短输入、短输出、低并发”的测试结果和“长上下文、高并发”的生产流量直接比较。

## 3. 建立一条从请求到 GPU 的链路

一次推理请求可以粗略拆成：

```
客户端
  |
  v
网关 / Router
  |
  +--> 排队、限流、负载均衡
  |
  v
推理 Worker
  |
  +--> Tokenization / 请求准备
  +--> Prefill：处理输入 Token
  +--> Decode：逐步生成输出 Token
  |
  v
GPU Kernel <--> HBM 显存
  |
  v
结果返回
```

排查时按层确认，而不是一看到 GPU 指标就直接调 GPU 参数：

1. 请求是否在网关或 Router 排队？
2. Worker 是否繁忙、线程阻塞或 CPU 饱和？
3. Tokenization、数据准备、网络传输是否拖慢请求？
4. GPU 是否有足够工作量，还是频繁等待 CPU/数据？
5. GPU 正在计算，还是受显存带宽、显存容量或资源占用限制？
6. 哪些 Kernel 消耗了主要时间？

## 4. 第一层：用设备工具确认 GPU 当前状态

### 4.1 NVIDIA：nvidia-smi

查看设备、利用率、显存、功耗和温度：

```bash
nvidia-smi
nvidia-smi -L
nvidia-smi --query-gpu=index,name,utilization.gpu,utilization.memory,memory.total,memory.used,power.draw,temperature.gpu,clocks.sm,clocks.mem --format=csv
```

持续观察：

```bash
nvidia-smi --query-gpu=timestamp,index,utilization.gpu,memory.used,power.draw,temperature.gpu --format=csv -l 1
```

注意：
- utilization.gpu 是设备忙碌程度的采样指标，不是 FLOPS 利用率。
- utilization.memory 在常见 nvidia-smi 输出中表示显存接口活动的利用率采样，不等于“显存已使用百分比”，也不一定等同于精确的 GB/s 带宽。
- memory.used 是显存占用量，不是显存读写速率。
- 某些查询字段会因 GPU、驱动版本或虚拟化环境而不可用；先用 nvidia-smi --help-query-gpu 查看支持字段。

### 4.2 AMD：ROCm 设备观察

常见入口：

```bash
rocminfo
amd-smi
amd-smi monitor
```

不同 ROCm / AMD SMI 版本的子命令、字段和权限要求可能不同。先查看：

```bash
amd-smi --help
amd-smi monitor --help
```

rocminfo 主要用于查看运行时可见的 GPU Agent、架构和设备信息；它不是持续性能分析器。AMD SMI 用于设备状态监控，具体指标以当前版本帮助信息为准。

**不要把 NVIDIA 的 SM 指标与 AMD 的 CU 指标简单一一对应，也不要假设两家的利用率采样口径完全相同。**

## 5. 第二层：判断是不是显存容量或带宽瓶颈

### 5.1 显存容量不足的常见信号

- 显存占用持续接近设备可用容量。
- 服务启动或请求执行时出现显存分配失败、OOM。
- 为避免 OOM，系统被迫减小 Batch、缩短上下文或降低并发。
- KV Cache 增长后，可容纳的并发请求数下降。

大模型推理中的显存通常由模型权重、KV Cache、激活值、临时工作区和框架/运行时开销共同占用。显存容量高不代表带宽一定高，也不代表 GPU 算力一定繁忙。

### 5.2 显存带宽的基本计算

带宽描述单位时间内传输的数据量：

[
	ext{Bandwidth} = rac{	ext{Transferred Bytes}}{	ext{Elapsed Seconds}}
]

例如，假设某段工作在 0.2 秒内实际传输了 40 GB 数据，则平均带宽为：

[
40 	ext{GB} div 0.2 	ext{s} = 200 	ext{GB/s}
]

这里的 40 GB 必须是实际传输量或可靠估算，不是显存容量，也不是显存使用量。厂商标称带宽通常是理论峰值；实测有效带宽会受访问模式、缓存、并发和 Kernel 实现影响。

### 5.3 Arithmetic Intensity：计算强度

计算强度表示每传输一个字节数据，执行多少次计算：

[
	ext{Arithmetic Intensity} =
rac{	ext{Floating-point Operations}}{	ext{Bytes Transferred}}
]

- 计算强度低：可能更容易受内存数据搬运限制。
- 计算强度高：可能更容易受计算吞吐限制。
- 这只是分析模型，实际还受缓存命中、访存合并、并行度、指令效率等因素影响。

Roofline 模型把可达到的性能上限近似表示为：

[
	ext{Attainable Performance}
leq
min(	ext{Peak Compute}, 	ext{Peak Bandwidth}	imes	ext{Arithmetic Intensity})
]

它帮助提出“更像算力受限还是带宽受限”的假设，不能代替 Profiling。

## 6. 第三层：区分 Prefill 与 Decode

大模型推理的两个阶段，性能特征可能明显不同：

| 阶段 | 主要工作 | 常见关注点 |
|---|---|---|
| Prefill | 并行处理输入上下文 | 大矩阵计算、输入长度、Batch、算力利用 |
| Decode | 逐步生成 Token | KV Cache 读取、访存、调度开销、单步延迟 |

这不是绝对规律。模型结构、Batch、上下文长度、并行策略和 Kernel 实现都会改变瓶颈。

实战判断：
- TTFT 明显变差：先看排队、Router、Prefill、输入长度和 Worker 资源。
- TPOT / ITL 变差：重点看 Decode、KV Cache、Batch 变化、GPU 访存和调度。
- 请求吞吐下降但单请求延迟变化不大：检查并发、批处理效率和 Worker 数量。
- 显存接近上限后吞吐下降：检查 KV Cache 容量管理、并发上限和是否发生频繁资源回收。

## 7. 第四层：用 Profiler 找到真正耗时的 Kernel

设备监控告诉你“设备大概在做什么”，Profiler 才能进一步回答“时间具体花在哪里”。

### 7.1 NVIDIA 工具

**Nsight Systems（nsys）**：观察 CPU 与 GPU 的时间线，包括 CUDA API、Kernel、内存拷贝、线程活动和同步关系。

```bash
nsys --version
nsys profile --help
```

在有权限且确认应用支持的环境中，可以按当前版本文档选择采集命令，例如对目标程序进行短时间、受控的 Profile。不要在生产高峰期未经评估就开启高开销采集。

**Nsight Compute（ncu）**：深入分析选定 CUDA Kernel，例如执行耗时、内存访问、占用率和计算管线相关指标。

```bash
ncu --version
ncu --help
```

建议先用 Nsight Systems 找到耗时集中的 Kernel，再对少数目标 Kernel 使用 Nsight Compute。不要一开始就对整个生产请求进行全面指标采集。

### 7.2 AMD ROCm 工具

ROCm 环境可以从以下入口了解 Profiling 工具：

```bash
rocprof --help
rocprofv3 --help
```

不同 ROCm 版本的工具名称、参数和支持范围会变化；以安装版本的帮助信息和对应版本文档为准。先确认设备可见、应用可运行，再选择适配的 ROCm Profiler / rocprofiler 工具采集 Kernel 时间线与性能数据。

### 7.3 时间线里重点看什么

- CPU 是否长时间没有提交 GPU 工作？
- GPU Kernel 之间是否存在明显空洞？
- 是否有大量短 Kernel，导致启动/调度开销占比偏高？
- 是否频繁发生 Host-to-Device / Device-to-Host 数据拷贝？
- 是否出现同步等待，导致流水线无法重叠？
- 某些 Kernel 是否明显比其他 Kernel 耗时更长？
- Prefill 和 Decode 是否呈现不同的时间分布？

看到 Kernel 耗时长，不代表 Kernel 本身一定写得差。它可能处理了更多 Token、更大的 Batch，或承担了不同形状的工作负载。先比较相同输入规模和执行条件。

## 8. 症状 → 假设 → 验证动作

| 现象 | 可能原因（假设） | 下一步验证 |
|---|---|---|
| GPU 利用率低，TTFT 高 | Router 排队、CPU 准备慢、请求量低、GPU 工作供给不足 | 对齐 Queue time、Worker 日志、CPU、请求到达率和 GPU 时间线 |
| GPU 利用率高，吞吐没有提升 | Kernel 效率、显存带宽、Batch 或并发策略受限 | 对比 tokens/s、Batch、Kernel 时间、Profiler 指标 |
| 显存占用高但 GPU 利用率低 | KV Cache/权重占用高，但当前计算负载低 | 检查显存分配、活跃请求数、KV Cache 使用和排队 |
| 显存频繁接近上限并出现 OOM | 并发过高、上下文过长、KV Cache 预算不足 | 查看请求长度分布、并发峰值、显存分配失败日志 |
| TTFT 高、TPOT 正常 | 排队或 Prefill 路径可能较慢 | 分解 Queue time、Prefill 时间、输入 Token 数 |
| TTFT 正常、TPOT 高 | Decode 路径可能较慢 | 检查输出长度、KV Cache 访问、Decode Kernel 时间线 |
| GPU Kernel 之间有明显空洞 | CPU 提交、同步、数据准备或调度间隙 | Nsight Systems / 对应 ROCm 时间线定位空洞来源 |
| CPU 满载而 GPU 不忙 | Tokenization、数据预处理、线程争用或 CPU 侧调度瓶颈 | 查看进程/线程 CPU、火焰图、队列和 GPU 时间线 |
| 功耗或频率异常偏低 | 负载不足、功耗策略、温度/功率限制或设备配置 | 查看频率、功耗、温度、设备策略和系统日志 |

表格中的原因是排查假设，不是看到现象就能直接下结论。

## 9. 一套可执行的排障顺序

### 第一步：保存基线

记录 GPU 型号、软件版本、模型、输入/输出 Token、并发、Batch、请求速率，以及 TTFT、TPOT、吞吐和错误率。

### 第二步：观察服务侧

按请求 ID 或时间窗口关联 Router、Worker 日志，拆分排队、Prefill、Decode 和返回耗时。先确认慢发生在哪一段。

### 第三步：观察设备侧

NVIDIA 使用 nvidia-smi；AMD 使用当前版本支持的 AMD SMI 工具。记录利用率、显存、功耗、温度和频率，观察趋势而不是只截取一个瞬时值。

### 第四步：提出一个可验证假设

例如：“Decode 阶段变慢，可能与 KV Cache 访存有关。”同时列出能推翻这个假设的证据，避免只找支持自己判断的数据。

### 第五步：短时 Profiling

在测试环境或获批的低风险窗口，对代表性请求做短时采集。先看时间线，再深入少数热点 Kernel。

### 第六步：一次只改一个变量

例如只调整 Batch 上限，或只调整并发上限。保持其他条件一致，比较 TTFT、TPOT、吞吐、显存和错误率。保留回滚方案。

## 10. 运维排查记录模板

```text
问题现象：
开始时间 / 结束时间：
影响范围：
模型与版本：
GPU 型号 / 数量：
驱动 / CUDA 或 ROCm 版本：

请求侧：
- 请求速率：
- 并发数：
- 输入 Token 分布：
- 输出 Token 分布：
- Queue time：
- TTFT：
- TPOT / ITL：
- Output tokens/s：

设备侧：
- GPU 利用率：
- 显存已用 / 总量：
- 显存带宽（若有可靠数据）：
- 功耗 / 温度 / 频率：
- CPU 使用率：

时间线观察：
初步假设：
支持证据：
反证 / 尚缺证据：
本次变更：
变更前后对比：
结论与后续动作：
```

## 11. 常见误区

1. **把 GPU 利用率当成算力利用率。** 两者不是同一个指标。
2. **把显存使用量当成显存带宽。** 一个是容量占用，一个是数据传输速率。
3. **只看 GPU，不看 Router、Worker 和 CPU。** GPU 可能只是在等待上游提供工作。
4. **把 Prefill 和 Decode 混在一起统计。** 两个阶段的性能特征不同。
5. **只看平均值。** P95/P99 延迟、长上下文请求和突发并发可能被平均值掩盖。
6. **把不同 GPU 厂商的指标直接比较。** 先确认定义、采样窗口和工具版本。
7. **没有固定测试条件就比较优化前后数据。** 结论可能完全失真。

## 12. 学习路线与工具边界

建议按顺序练习：

1. 用 nvidia-smi 或 AMD SMI 认识设备状态。
2. 用固定输入、输出和并发条件跑一个小型推理基准。
3. 把服务指标与 GPU 设备指标按时间对齐。
4. 学会阅读 Nsight Systems 或 ROCm Profiler 时间线。
5. 再深入 Kernel、显存访问、占用率和 Roofline 分析。

本文提供的是通用排查方法。具体命令、指标名称、Profiler 能力和权限要求取决于 GPU 型号、驱动、CUDA/ROCm 版本、容器配置及集群策略。生产环境采集前应评估性能开销、数据安全和变更审批要求。

## 参考资料

- NVIDIA [nvidia-smi Documentation](https://docs.nvidia.com/deploy/nvidia-smi/)
- NVIDIA [Nsight Systems Documentation](https://docs.nvidia.com/nsight-systems/)
- NVIDIA [Nsight Compute Documentation](https://docs.nvidia.com/nsight-compute/)
- AMD [ROCm Documentation](https://rocm.docs.amd.com/)
- AMD [AMD SMI Documentation](https://rocm.docs.amd.com/projects/amdsmi/en/latest/)
