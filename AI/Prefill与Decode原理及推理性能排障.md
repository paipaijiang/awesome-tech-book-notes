# 大模型推理中的 Prefill 与 Decode：原理、性能指标和运维排障

## 1. 先理解一次请求经历了什么

用户发送一段提示词（Prompt）后，模型并不是一次性把答案全部算出来。典型的自回归推理可以拆成两个阶段：

1. **Prefill（提示词处理）**：模型并行处理输入 Token，计算各层注意力所需的中间结果，并建立 KV Cache。
2. **Decode（逐 Token 生成）**：模型根据已有上下文逐步生成新 Token。通常每一步生成一个或少量 Token，并把新的 Key、Value 追加到 KV Cache。

可以把它理解成读题和答题：Prefill 像先把题目读完、整理上下文；Decode 像逐字写出答案。两阶段的计算形态和性能瓶颈并不相同。

## 2. Prefill 阶段

假设输入有 2,000 个 Token。Prefill 会对这批输入进行前向计算。虽然注意力计算仍然受序列长度影响，但输入 Token 的计算可以较充分地并行化。

常见特征：

- 输入序列较长时，矩阵计算量明显增加。
- GPU 计算单元利用率通常较高，但具体取决于模型、批量、序列长度和实现。
- 需要读取模型权重并计算各层激活。
- 生成后续 Decode 所需的 KV Cache。

**常见性能指标：**

- **TTFT（Time To First Token）**：从请求到达至首个输出 Token 返回的时间。
- Prefill latency：提示词处理阶段耗时。
- Input tokens：输入 Token 数量。
- Prefill throughput：单位时间处理的输入 Token 数量。

TTFT 不完全等于 Prefill 计算时间，还可能包含排队、调度、网络传输、采样和输出传输等开销。

## 3. Decode 阶段

Prefill 完成后，模型开始生成输出。自回归模型通常需要先生成当前 Token，才能继续生成下一个 Token，因此 Decode 存在逐步依赖。

常见特征：

- 每一步通常只处理当前待生成位置，但要访问历史上下文的 KV Cache。
- 小批量场景可能更容易受显存带宽、权重读取和 KV Cache 访问影响。
- 并发请求可以通过 Continuous Batching 等机制合批，提高 GPU 利用率。
- 输出越长，Decode 阶段持续时间通常越长。

**常见性能指标：**

- **TPOT（Time Per Output Token）**：生成阶段平均每个输出 Token 的耗时。不同平台对统计口径可能有差异。
- **ITL（Inter-Token Latency）**：相邻输出 Token 之间的延迟。
- Output tokens：输出 Token 数量。
- Decode throughput：单位时间生成的输出 Token 数量。

## 4. Prefill 和 Decode 的核心区别

| 维度 | Prefill | Decode |
|---|---|---|
| 处理对象 | 输入 Prompt | 逐步生成的 Token |
| 并行特征 | 输入 Token 可较充分并行计算 | Token 之间存在自回归依赖 |
| 典型关注 | TTFT、输入吞吐、排队 | TPOT、ITL、输出吞吐 |
| 常见压力 | 大矩阵计算、长输入、调度 | 权重与 KV Cache 访存、并发 |
| KV Cache | 创建初始缓存 | 读取历史缓存并追加新内容 |

不要把上述特征理解成绝对结论。模型结构、硬件、量化方式、Batch 大小、上下文长度和推理框架都会改变瓶颈。

## 5. 为什么要区分两个阶段

如果只看一个整体平均延迟，很容易掩盖真实问题。

例如：

- 用户反馈“等很久才出现第一个字”：优先检查请求排队、Prefill、输入长度和 TTFT。
- 首字很快，但后续输出很慢：重点检查 Decode、TPOT/ITL、KV Cache 和并发调度。
- 输入很长时首字延迟明显上升：检查长上下文请求比例、Prefill 批处理策略和 GPU 计算利用率。
- 并发上升后输出速度下降：检查批处理效率、显存余量、KV Cache 使用量及调度策略。

## 6. 推理平台运维排查清单

### 6.1 首字延迟（TTFT）升高

建议按以下顺序排查：

1. 请求入口是否出现流量突增或限流重试。
2. Router 是否将请求分配到少数繁忙 Worker。
3. Worker 队列长度和排队时间是否增加。
4. 输入 Token 长度分布是否发生变化。
5. Prefill 阶段 GPU 利用率、显存带宽和计算利用率是否异常。
6. 是否有超长请求影响普通请求的调度。
7. 模型实例是否发生加载、迁移或冷启动。

### 6.2 输出 Token 间隔变长

1. 查看 TPOT、ITL 的 P50/P95/P99，而不只看平均值。
2. 查看 Decode 阶段吞吐与活跃序列数。
3. 检查 KV Cache 使用率、剩余块数和缓存分配失败情况。
4. 检查 GPU 显存是否接近上限，是否发生请求抢占或重计算。
5. 检查 Worker 是否出现 CPU 瓶颈、通信瓶颈或异常请求。
6. 对比不同输出长度、模型和 Batch 大小的表现。

### 6.3 需要关联观察的指标

| 层次 | 建议指标 |
|---|---|
| 入口 / Router | 请求速率、排队时间、路由分布、错误率 |
| Worker | 活跃请求数、队列长度、Prefill/Decode 耗时 |
| 模型服务 | TTFT、TPOT、ITL、输入/输出 Token 吞吐 |
| GPU | 利用率、显存占用、功耗、温度、带宽（若可采集） |
| KV Cache | 使用率、可用块数、分配失败、抢占次数（若框架提供） |

指标名称会随推理框架变化，应以实际暴露的指标定义为准。

## 7. 一个简单的定位思路

- TTFT 高、TPOT 正常：优先怀疑排队或 Prefill。
- TTFT 正常、TPOT 高：优先怀疑 Decode 或 KV Cache 访存压力。
- TTFT 和 TPOT 同时升高：检查整体负载、GPU 资源、调度和实例健康。
- 只有部分 Worker 异常：检查路由分布、节点硬件和实例差异。

这只是初筛方法，不能仅凭单个指标直接认定根因。应结合请求维度、Worker 维度和时间线证据。

## 8. 小结

Prefill 决定模型如何消化输入，Decode 决定模型如何持续生成输出。运维时要把 TTFT 与 TPOT/ITL 分开观察，再结合 Router、Worker、GPU 和 KV Cache 指标建立证据链。这样才能把“模型响应慢”拆解成可定位、可验证的问题。

## 参考资料

- [NVIDIA Triton Inference Server：Metrics](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/user_guide/metrics.html)
- [vLLM Documentation](https://docs.vllm.ai/)
- [Hugging Face：LLM inference optimization](https://huggingface.co/docs/transformers/llm_optims)
