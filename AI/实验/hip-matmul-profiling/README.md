# HIP 矩阵乘法与 rocprofv3 Profiling 实验

本实验用同一组输入比较两个 HIP 矩阵乘法 Kernel：

- **Naive**：每个线程计算输出矩阵的一个元素，直接从全局显存读取 A、B。
- **Tiled**：使用 16×16 Workgroup 级共享内存（LDS）分块复用 A、B 数据。
- **Register-blocked Tiled**：每个线程计算 2×2 输出，16×16 线程协作产生 32×32 输出 tile，在寄存器中累积 4 个结果。

随后使用 `rocprofv3` 采集 Kernel 时间线，观察两种实现的 Dispatch 时间和调用情况。

> 这是教学实验，不是生产级 GEMM。Tiled 版本使用固定的 16×16 tile，未针对特定 GPU 架构做自动调优。代码和命令需要在安装了兼容 ROCm/HIP 的 Linux 环境验证；本文不声称已在当前环境实测。

## 1. 目录结构

```text
hip-matmul-profiling/
├── CMakeLists.txt
├── matmul.hip
└── README.md
```

## 2. 环境要求

- Linux；
- AMD GPU 及可用的 ROCm 驱动/运行时；
- ROCm HIP 开发组件（提供 `hipcc`）；
- CMake 3.21 或更高版本；
- rocprofv3（用于后续 Profiling，可选）。

先检查环境：

```bash
rocminfo
hipcc --version
cmake --version
command -v rocprofv3
rocprofv3 --version
```

如果 `rocminfo` 无法识别 GPU，先解决驱动、设备权限或容器映射问题，再编译本实验。

## 3. 编译

在项目目录执行：

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

如果机器有多种 AMD GPU 架构，可以根据实际设备指定目标架构，例如：

```bash
cmake -S . -B build \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_HIP_ARCHITECTURES=gfx90a
cmake --build build -j
```

`gfx90a` 只是示例，不要盲目复制。应先通过 ROCm 设备信息确认 GPU 的 GFX 架构，并使用该设备支持的目标值。

## 4. 运行正确性与性能测试

```bash
./build/hip_matmul --n 512 --warmup 5 --iters 20
```

程序会：
1. 初始化 A、B、C；
2. 运行 naive、tiled 和 register-blocked tiled 三个 Kernel；
3. 使用 HIP Event 计时；
4. 将 GPU 结果与 CPU 参考实现对比（输出元素不超过 4096 时全量检查，否则均匀抽样 4096 个输出）；
5. 输出各 Kernel 的平均耗时、估算 GFLOP/s 和最大绝对误差。

可以改变矩阵规模：

```bash
./build/hip_matmul --n 256 --warmup 5 --iters 30
./build/hip_matmul --n 512 --warmup 5 --iters 30
./build/hip_matmul --n 1024 --warmup 5 --iters 30
```

注意：CPU 参考实现复杂度为 O(N³)，矩阵规模很大时会明显拖慢程序。初次验证建议从 N=128 或 N=256 开始。

## 5. 用 rocprofv3 采集 Kernel 时间线

先正常运行一次，确认结果正确。然后执行：

```bash
mkdir -p profile-output

rocprofv3 \
  --kernel-trace \
  --memory-copy-trace \
  --output-format rocpd \
  --output-directory profile-output \
  -- ./build/hip_matmul --n 1024 --warmup 5 --iters 20
```

检查采集文件：

```bash
find profile-output -maxdepth 2 -type f -print
```

如果当前 ROCprofiler-SDK 版本提供 rocpd 转换命令，可查看：

```bash
rocpd --help
rocpd convert --help
```

再按本机版本支持的参数将数据库转换为 CSV 等格式。不同 ROCm 版本的命令选项和输出文件名可能不同，以本机帮助为准。

## 6. 查看硬件计数器

```bash
rocprofv3-avail
rocprofv3-avail --help
```

先确认设备支持的 Counter，再选择少量与访存、缓存或计算相关的指标。不要直接从其他架构的示例复制 Counter 名称。某些 Counter 可能需要分多轮采集，Profiling 本身也会带来额外开销。

## 7. 如何分析结果

先比较以下指标：

| 指标 | 观察目的 |
|---|---|
| Kernel Dispatch 次数 | 确认两种实现的调用次数是否一致 |
| Kernel 平均耗时 | 比较单次执行时间 |
| Kernel 总耗时 | 观察总 GPU 工作量 |
| 内存拷贝事件 | 确认数据传输没有成为主要开销 |
| GPU 计数器 | 进一步判断访存、缓存或计算资源瓶颈 |
| CPU 端到端耗时 | 避免只优化 Kernel，却忽略启动和同步成本 |

预期上，Tiled Kernel 通过 LDS 复用输入 tile，有机会减少全局显存访问。Register-blocked 版本增加寄存器中的数据复用，但也可能增加寄存器压力、降低 occupancy。两种优化都不保证在所有矩阵规模和 GPU 上更快。小矩阵可能受 Kernel 启动开销影响，固定 tile 也不一定适合所有架构。

本实验不要预设“优化版一定快几倍”。请记录真实设备、ROCm 版本、矩阵规模、重复次数和测量结果。

## 8. 实验记录表

| GPU / GFX 架构 | ROCm 版本 | N | Naive (ms) | Tiled (ms) | Register-blocked (ms) | 最大误差 |
|---|---|---:|---:|---:|---:|---:|
| 待填写 | 待填写 | 256 | 待测 | 待测 | 待测 | 待测 |
| 待填写 | 待填写 | 512 | 待测 | 待测 | 待测 | 待测 |
| 待填写 | 待填写 | 1024 | 待测 | 待测 | 待测 | 待测 |

加速比定义为：

`Speedup = Naive latency / Tiled latency`

大于 1 表示 Tiled 更快，小于 1 表示 Tiled 更慢。

## 9. 常见问题

### hipcc 找不到

确认 ROCm HIP 开发组件已安装，并检查 `/opt/rocm/bin` 是否在 PATH 中：

```bash
export PATH=/opt/rocm/bin:$PATH
```

### 程序无法识别 GPU

检查 `rocminfo`、驱动版本、设备节点权限和容器 GPU 映射。

### Tiled 结果不正确

优先检查边界处理、tile 索引、Workgroup 大小与共享内存同步。当前实现对非 16 整数倍的矩阵尺寸也做了边界保护。

### Tiled 不比 Naive 快

这不一定是程序错误。可以改变 N，检查 GPU 型号和 GFX 架构，确认编译目标，并用 Profiler 分析寄存器、LDS、访存和 Kernel 时间线。不要仅凭一次测量下结论。

## 10. 参考资料

- [HIP Programming Guide](https://rocm.docs.amd.com/projects/HIP/en/latest/)
- [HIP Runtime API](https://rocm.docs.amd.com/projects/HIP/en/latest/reference/hip_runtime_api.html)
- [ROCprofiler-SDK](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/)
- [rocprofv3 使用指南](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/how-to/using-rocprofv3.html)

**实验目标不是证明 Tiled 永远更快，而是建立“正确性验证 → 基准测量 → 时间线定位 → 计数器分析 → 单变量优化 → 重复验证”的 GPU 性能分析闭环。**
