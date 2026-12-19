# GPU 线程组织与共享内存：Warp、Wavefront、Workgroup 与 LDS

> 本文帮助刚接触 GPU 的开发者和运维人员理解线程如何分组执行，以及线程如何共享数据。重点比较 NVIDIA CUDA 与 AMD ROCm/HIP。术语对照用于建立概念，不代表两家硬件内部实现完全相同。

## 1. 先从一个简单任务开始

假设要把一百万个数字全部乘以 2。CPU 可以用多个线程分担任务；GPU 则擅长让大量线程执行相似操作：

```text
输入数组：[1, 2, 3, 4, 5, 6, ...]
线程 0：处理元素 0
线程 1：处理元素 1
线程 2：处理元素 2
...
输出数组：[2, 4, 6, 8, 10, 12, ...]
```

GPU 程序通常不会让每个线程都独立向硬件申请资源，而是按一定规则组织线程。理解这些组织层次，是理解 CUDA、HIP、性能优化和故障排查的基础。

## 2. Thread、Warp、Block 分别是什么？

先看 NVIDIA CUDA 常见的线程组织：

- **Thread（线程）**：执行 kernel 的基本逻辑执行者，通常处理一个或多个数据元素。
- **Warp**：硬件调度执行的一组线程。NVIDIA CUDA 中一个 warp 通常包含 32 个线程。
- **Block（线程块）**：程序员定义的一组线程，可以在块内进行同步，并使用共享内存协作。
- **Grid（网格）**：一次 kernel 启动所包含的一个或多个 Block。

关系可以画成：

```text
Kernel Launch
└── Grid
    ├── Block 0
    │   ├── Warp 0（通常 32 threads）
    │   ├── Warp 1（通常 32 threads）
    │   └── ...
    ├── Block 1
    │   ├── Warp 0
    │   └── ...
    └── ...
```

注意：Block 是程序组织线程的逻辑单位；Warp 是 NVIDIA GPU 硬件执行和调度的重要单位。一个 Block 可以包含多个 Warp。

## 3. AMD ROCm/HIP 中的对应概念

HIP 编程中常见术语：

- **Thread / Work-item**：单个执行线程。
- **Workgroup**：一组可以协作的线程。
- **Wavefront**：AMD GPU 上以一定宽度组织执行的线程组。
- **Grid**：一次 kernel 启动的 workgroup 集合。

常见概念对照：

| NVIDIA CUDA | AMD ROCm/HIP | 理解方式 |
|---|---|---|
| Thread | Thread / Work-item | 单个逻辑线程 |
| Warp | Wavefront | 硬件分组执行的线程组，概念相近 |
| Block | Workgroup | 程序定义的协作线程组 |
| Grid | Grid | 一次 kernel 启动的线程组集合 |
| Shared Memory | LDS（Local Data Share） | workgroup/block 内线程协作使用的片上存储 |

这张表是编程模型层面的对照。不同厂商的硬件调度、存储层次、同步语义和编译器实现有差异，不能据此认为二者完全等价。

## 4. Warp 和 Wavefront 有多少个线程？

这是容易出现在考试和面试中的问题。

- NVIDIA CUDA 的 Warp 通常是 **32 个线程**。
- AMD Wavefront 的宽度取决于 GPU 架构和执行模式，常见有 **wave32** 和 **wave64**。
- AMD 不同架构的支持情况不同，不能笼统地说所有 AMD GPU 永远是 64。

为什么宽度重要？

1. 它影响线程分组执行方式。
2. 它影响分支分歧、归约和线程协作算法。
3. 它会影响资源占用和并发执行情况。
4. 某些 kernel 会针对特定 wave/warp 宽度优化。

实际开发和排障时，应以目标 GPU、编译目标、运行时属性和对应架构文档为准，而不是只背一个数字。

## 5. 什么是 SIMT？为什么一组线程会一起执行？

GPU 常使用 SIMT（Single Instruction, Multiple Threads）执行模型。可以先把它理解为：一组线程在同一执行组中推进相似的指令流程，但每个线程拥有自己的数据和状态。

例如：

```text
同一组线程执行：value = input[index] * 2

线程 0：读取 input[0]，计算结果 2
线程 1：读取 input[1]，计算结果 4
线程 2：读取 input[2]，计算结果 6
...
```

如果线程遇到不同分支：

```text
if (value > 0):
    执行路径 A
else:
    执行路径 B
```

同一 Warp/Wavefront 中的线程可能走不同路径，这种现象通常称为分支分歧（branch divergence）。硬件可能需要分批处理不同路径，降低有效执行效率。具体行为与架构和编译结果有关。

## 6. Shared Memory 和 LDS 是什么？

线程各自有寄存器，但有时一个线程组里的多个线程需要重复使用同一批数据。若每次都从设备级全局显存读取，会产生不必要的数据搬运。

NVIDIA CUDA 提供 **Shared Memory**；AMD GPU 上有 **LDS（Local Data Share）**。它们都可用于线程组内部的数据共享和复用。

可以把它想象成一个班组的公共工作台：

- 全局显存：仓库，容量较大，访问成本相对高。
- Shared Memory / LDS：班组工作台，容量较小，适合组内共享。
- Register：每个工人手里的小工具盒，主要由单个线程使用。

示意：

```text
Global Memory（设备级数据）
       |
       | 加载一批数据
       v
Shared Memory / LDS（线程组共享区域）
       |
       +------ Thread 0 使用
       +------ Thread 1 使用
       +------ Thread 2 使用
       +------ ...
```

Shared Memory 和 LDS 都不是“整个 GPU 上所有线程都能随意共享的一块大内存”。它们通常有明确的 block/workgroup 作用范围。

## 7. 为什么共享内存可能让程序更快？

例如矩阵计算中，多个线程需要重复访问同一块输入数据。

不做复用时，可能重复从全局显存加载：

```text
线程 A ----> Global Memory
线程 B ----> Global Memory   重复读取相同数据
线程 C ----> Global Memory
```

使用共享内存/LDS 做复用：

```text
Global Memory
      |
      | 加载一次或少量次数
      v
Shared Memory / LDS
      |
      +--> 线程 A 读取
      +--> 线程 B 读取
      +--> 线程 C 读取
```

潜在收益是减少重复的全局内存访问、提升数据复用效率。但共享内存不是自动带来加速：

- 数据搬运本身有成本。
- 线程之间可能需要同步。
- 共享内存容量有限。
- 访问模式不佳可能出现 bank conflict。
- 使用量过大可能减少同时驻留的线程块/workgroup 数量。

因此要结合数据复用程度和性能分析结果决定是否使用。

## 8. 为什么需要同步？一个常见错误

假设线程 0 把数据写入共享内存，线程 1 随后读取：

```text
Thread 0：shared[0] = 123
Thread 1：value = shared[0]
```

如果没有正确同步，线程 1 可能在写入完成前读取，导致结果不确定。

CUDA 中常见的块内同步方式包括 `__syncthreads()`；HIP 中也提供相应的 workgroup 级同步机制，例如 `__syncthreads()`。具体使用规则应遵循对应编程指南。

关键点：
- 同步通常只对规定的线程组范围有效。
- 不能让部分线程无条件跳过必须参与的组内屏障。
- 屏障不能自动解决所有跨组通信问题。
- 内存可见性和执行顺序要按编程模型的同步语义理解。

## 9. 线程组大小怎么影响性能？

假设一个 Block/Workgroup 包含 256 个线程：

- 在 NVIDIA Warp 通常为 32 线程的情况下，一个 Block 通常对应 8 个 Warp。
- 在 AMD 采用 wave64 的情况下，256 个线程通常对应 4 个 Wavefront。
- 如果执行模式是 wave32，则 256 个线程通常对应 8 个 Wavefront。

这只是线程数量除以执行组宽度的直观示例。实际调度、资源分配和驻留数量还受寄存器、共享内存/LDS、硬件限制和编译器实现影响。

线程组不是越大越好。调整 block/workgroup 大小时，需要观察：
- 每个线程使用的寄存器数量；
- 每个 block/workgroup 使用的共享内存/LDS；
- 每个计算单元可同时驻留的线程组数量；
- 内存访问是否合并、是否存在分支分歧；
- 实际 kernel 时间和端到端吞吐。

## 10. 运维和性能分析时看什么？

运维人员通常不需要直接编写所有 GPU kernel，但应理解指标背后的含义。

### NVIDIA 环境

基础设备检查：

```bash
nvidia-smi
nvidia-smi -L
```

性能分析工具：
- **Nsight Systems**：观察 CPU/GPU 时间线、kernel 启动、数据传输和同步等待。
- **Nsight Compute**：分析具体 CUDA kernel 的执行效率、内存访问和资源使用。

### AMD ROCm 环境

基础设备和状态检查：

```bash
rocminfo
amd-smi
```

性能分析可根据 ROCm 版本和平台使用 ROCprofiler、rocprof 等工具。工具名称、命令参数和支持范围会随版本演进，应查对应版本的官方文档。

### 看到性能问题时的判断顺序

| 现象 | 可能方向 |
|---|---|
| GPU 利用率低，CPU 很忙 | CPU 数据准备、kernel 启动开销、输入管线 |
| GPU 利用率高但吞吐低 | 访存、分支分歧、资源占用、kernel 效率 |
| 显存带宽接近上限 | 内存访问受限，检查数据复用和访问模式 |
| kernel 时间很短但端到端延迟高 | CPU、网络、调度、同步或请求排队 |
| 调整线程组大小后性能下降 | 寄存器、共享内存/LDS、驻留数量等资源约束 |

不能只凭 GPU 利用率判断 Warp/Wavefront 或 Tensor Core 是否满载。需要结合 profiler 的 kernel 级数据和固定条件下的基准测试。

## 11. 常见误区

- **Block 就是 Warp**：错误。Block 可包含多个 Warp。
- **Workgroup 就是 Wavefront**：错误。Workgroup 是程序组织的协作线程组，Wavefront 是硬件执行分组。
- **所有 AMD Wavefront 都是 64 线程**：错误。需要看具体架构和执行模式。
- **Shared Memory/LDS 是全 GPU 所有线程都能共享的**：错误。它们有线程组作用范围。
- **共享内存越多越快**：错误。可能占用资源、降低并发驻留能力。
- **线程越多越快**：错误。还要看寄存器、访存、分歧和实际工作负载。
- **GPU 利用率高就代表计算效率高**：错误。高利用率不等于高有效吞吐。

## 12. 一页记忆表

| 概念 | 一句话记忆 |
|---|---|
| Thread | 单个逻辑执行线程 |
| Warp | NVIDIA GPU 常见的 32 线程执行组 |
| Wavefront | AMD GPU 的执行线程组，宽度依架构和模式变化 |
| Block | CUDA 程序定义的线程协作组 |
| Workgroup | HIP/OpenCL 等模型中的线程协作组 |
| Grid | 一次 kernel 启动的线程组集合 |
| Shared Memory | NVIDIA CUDA 中的线程块级共享存储 |
| LDS | AMD GPU 中的 workgroup 级共享存储 |
| Register | 线程使用的高速私有存储资源 |

## 参考资料

- NVIDIA CUDA C++ Programming Guide：https://docs.nvidia.com/cuda/cuda-c-programming-guide/
- NVIDIA CUDA Best Practices Guide：https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/
- AMD HIP Programming Guide：https://rocm.docs.amd.com/projects/HIP/en/latest/
- AMD ROCm Documentation：https://rocm.docs.amd.com/
- AMD GPUOpen：https://gpuopen.com/
