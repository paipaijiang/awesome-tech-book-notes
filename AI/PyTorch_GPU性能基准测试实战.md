# PyTorch GPU 性能基准测试实战：矩阵乘法与显存读写

> 本文通过一个小型 PyTorch 脚本，动手测量矩阵乘法吞吐和逐元素读写的有效带宽估算。重点不是跑出漂亮数字，而是理解测试条件、计时方式和结果边界。

## 1. 实验要回答什么问题

本实验拆成两项：

1. **矩阵乘法**：观察 GPU 执行计算密集型任务时的耗时和估算吞吐（TFLOP/s）。
2. **逐元素加法**：读取两个输入张量并写入一个输出张量，根据数据量和耗时估算有效带宽（GB/s）。

两项测试分别偏向计算和数据搬运，但都不是纯粹、完美的硬件微基准。它们会受到数据规模、数据类型、缓存、内核实现、驱动、温度和设备状态影响。

## 2. 环境准备

先确认 Python 和 PyTorch：

~~~bash
python --version
python -c "import torch; print(torch.__version__); print('CUDA available:', torch.cuda.is_available())"
~~~

安装 PyTorch 时，应根据实际环境选择官方提供的安装命令和匹配的构建版本。不要盲目复制某个 CUDA 版本的安装命令；AMD ROCm、NVIDIA CUDA 和纯 CPU 环境需要不同构建。

官方入口：[PyTorch 安装说明](https://pytorch.org/get-started/locally/)

确认设备：

~~~bash
# NVIDIA 环境
nvidia-smi

# AMD ROCm 环境（具体命令依安装版本而定）
rocminfo
amd-smi
~~~

PyTorch 在 ROCm 构建中仍通过 torch.cuda 这一套设备 API 暴露部分接口，因此脚本里的设备选择逻辑也可能适用于对应 ROCm PyTorch 构建；但必须以实际安装版本和设备可用性为准。不能仅凭看到 torch.cuda 这个名称就判断机器使用 NVIDIA CUDA。

## 3. 获取实验脚本

脚本位置：

- [GPU性能基准测试.py](./实验/GPU性能基准测试.py)

它会自动选择 CUDA 设备（如果 PyTorch 能检测到），否则回退到 CPU。也可以通过参数明确指定设备。

## 4. 运行实验

自动选择设备：

~~~bash
python 实验/GPU性能基准测试.py
~~~

明确指定 CUDA：

~~~bash
python 实验/GPU性能基准测试.py --device cuda
~~~

CPU 对照：

~~~bash
python 实验/GPU性能基准测试.py --device cpu
~~~

调整矩阵规模、内存张量规模和数据类型：

~~~bash
python 实验/GPU性能基准测试.py --size 2048 --elements 8388608 --dtype float32
python 实验/GPU性能基准测试.py --size 1024 --elements 4194304 --dtype float16
~~~

如果显存只有 4 GB，先使用默认参数；增大矩阵和张量规模会增加显存占用。若出现 OOM，减小 size 或 elements。

## 5. 指标是怎么算出来的

### 5.1 矩阵乘法吞吐

两个 N×N 矩阵相乘，常用近似计算量为：

\[
FLOPs \approx 2N^3
\]

若测得耗时为 t 秒：

\[
TFLOP/s = \frac{2N^3}{t \times 10^{12}}
\]

例如，假设 N=1024，耗时为 0.01 秒：

\[
\frac{2 \times 1024^3}{0.01 \times 10^{12}}
\approx 0.215\ TFLOP/s
\]

这里的数字只是公式演示，不是某张 GPU 的实测结果。矩阵乘法可能调用不同的底层 Kernel，并可能使用特定硬件计算单元；实际运算精度和执行路径取决于设备、PyTorch 构建、数据类型和后端设置。

### 5.2 逐元素加法的带宽估算

计算 out = x + y 时，粗略估算每个元素需要：

- 从 x 读取一个元素；
- 从 y 读取一个元素；
- 向 out 写入一个元素。

因此估算数据流量：

\[
Bytes \approx N \times ElementSize \times 3
\]

有效带宽估算：

\[
Bandwidth = \frac{Bytes}{Time}
\]

例如，4,194,304 个 float32 元素，每个元素 4 字节：

\[
4,194,304 \times 4 \times 3
\approx 50.3\ MB
\]

若假设执行耗时 2 ms，则估算有效带宽约为 25.2 GB/s。仍然只是算式示范；缓存、写分配、内存层级和实际内核访存行为都会影响这个估算值。

## 6. 为什么要预热、同步和多次测量

GPU 运算通常是异步提交的。如果只用普通 CPU 计时器包住一个 GPU 运算调用，测到的可能只是提交任务的时间，而不是 GPU 真正执行完成的时间。

脚本采用以下方法：

1. 先执行若干次预热，减少首次初始化等因素的影响。
2. CUDA 设备使用 GPU Event 计时。
3. 每次测量后等待 Event 完成，确保计时区间有效。
4. 重复多次，使用中位数减少偶发抖动影响。

CPU 模式则使用 perf_counter 计时。CPU 与 GPU 的结果不能脱离数据规模、线程数、功耗状态和软件环境直接比较。

## 7. 如何理解结果

| 结果 | 正确理解 | 不应直接得出的结论 |
|---|---|---|
| TFLOP/s 较低 | 当前矩阵规模和执行路径下的估算吞吐较低 | GPU 算力一定有故障 |
| 有效带宽较低 | 当前加法 Kernel 的估算数据吞吐较低 | HBM 硬件带宽一定没有跑满 |
| GPU 利用率不高 | 采样窗口内设备活动程度不高 | GPU 一定性能浪费 |
| CPU 比 GPU 快 | 当前测试规模下 CPU 路径耗时更低 | CPU 的峰值算力高于 GPU |
| float16 比 float32 快 | 当前设备和后端对该数据类型的执行可能更高效 | 所有模型和任务都应该改成 float16 |

**注意：** 逐元素加法可能受缓存影响，特别是张量较小时，数据未必全部从显存 HBM 读取。要更接近显存带宽测试，需要更大数据规模、合理的重复访问设计，以及 Profiler 或硬件计数器验证实际流量。

## 8. 建议做的对照实验

每次只改变一个因素，并记录设备型号、软件版本和参数。

| 实验 | 固定条件 | 变化因素 | 观察指标 |
|---|---|---|---|
| 规模对照 | dtype、设备不变 | 矩阵 size | 延迟、TFLOP/s |
| 精度对照 | 矩阵 size、设备不变 | float32 / float16 / bfloat16 | 延迟、吞吐、是否支持 |
| 内存规模对照 | dtype、设备不变 | elements | 延迟、估算带宽 |
| CPU/GPU 对照 | 输入规模、dtype 尽量一致 | device | 延迟、吞吐 |
| 稳定性对照 | 全部参数不变 | 连续多轮运行 | 中位数、波动范围 |

不要把不同 dtype 的结果当作完全相同的计算任务。不同精度可能走不同硬件单元，也可能带来数值误差。

## 9. 常见问题

### 为什么 CUDA 不可用？

可能是 CPU-only PyTorch 构建、驱动/运行时不匹配、容器没有透传 GPU、设备权限或 ROCm/CUDA 环境配置问题。先检查 PyTorch 构建信息、设备可见性和容器运行参数。

### 为什么第一次运行特别慢？

可能涉及 CUDA/ROCm 上下文初始化、内核加载、内存分配、缓存建立等。应预热后再比较稳定阶段的结果。

### 为什么 GPU 利用率看起来很低？

小矩阵、短 Kernel、CPU 提交开销、同步等待和采样窗口都可能影响利用率显示。不要用一个瞬时百分比替代事件计时和时间线分析。

### 为什么带宽结果超过显卡标称显存带宽？

先不要认为硬件突破了理论上限。小数据集可能命中缓存，估算的三次数据流量也不等于实际 HBM 流量。检查测试规模、缓存影响、单位换算和计时区间。

## 10. 实验边界与安全提醒

- 本脚本是教学基准，不代表真实 LLM 推理性能，也不模拟 Router、Worker、KV Cache 和连续批处理。
- 估算 FLOPs 和字节流量是近似模型，不能替代 Nsight 或 ROCm Profiler 的硬件指标。
- 运行大矩阵会占用显存和计算资源；不要在共享生产 GPU 上未经批准运行。
- 多用户 GPU 环境中，其他任务会影响结果。测试时记录设备是否被共享。
- 不要为了追求更高数字而省略预热、同步、测试参数或异常结果。

## 参考资料

- [PyTorch 官方安装指南](https://pytorch.org/get-started/locally/)
- [PyTorch CUDA semantics](https://pytorch.org/docs/stable/notes/cuda.html)
- [PyTorch Benchmark Utilities](https://pytorch.org/docs/stable/benchmark_utils.html)
