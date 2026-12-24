# ROCm 性能剖析实战：使用 rocprofv3 定位 Kernel 与访存瓶颈

> 面向刚接触 AMD GPU 性能分析的开发者和运维人员。建立一条可复现的路径：确认环境、采集时间线、筛选热点 Kernel、查看硬件计数器、提出假设并验证优化效果。

## 1. 监控与 Profiling 的区别

| 工具/数据 | 回答的问题 | 典型用途 |
|---|---|---|
| AMD SMI / rocm-smi | GPU 温度、功耗、频率、利用率等状态如何 | 发现设备异常和趋势 |
| rocprofv3 | 应用调用了哪些 GPU API、Kernel 执行多久、发生了哪些拷贝 | 找到时间花在哪里 |
| 硬件性能计数器 | Kernel 执行期间硬件资源使用情况如何 | 判断访存、计算、缓存等瓶颈 |
| ROCm Systems Profiler | CPU、GPU、运行时等活动在统一时间线上如何关联 | 分析端到端等待和系统级瓶颈 |

GPU 利用率高，不等于 Kernel 高效；GPU 利用率低，也不一定意味着 GPU 本身有问题。应用可能在 CPU 侧准备数据、等待同步，或只提交了很短的 Kernel。

**推荐顺序：先看设备状态，再看应用时间线，最后深入热点 Kernel。**

## 2. rocprofv3 是什么

rocprofv3 是 ROCprofiler-SDK 提供的命令行性能分析入口。它可以在不修改应用源码的情况下，对应用运行过程采集结构化的跟踪数据、性能计数器或采样数据。

常见能力包括 HIP/HSA API 跟踪、GPU Kernel Dispatch 时间线、内存拷贝和分配事件、硬件性能计数器以及 PC Sampling 等。

注意区分：
- **ROCprofiler-SDK**：底层 Profiling 基础设施。
- **rocprofv3**：面向应用运行的命令行采集工具。
- **rocprofiler-compute**：偏向 Kernel 性能分析与指标解释的工具链。
- **rocprofiler-systems**：用于 CPU/GPU 等系统活动的统一时间线分析。

它们有交集，但不是同一个命令的不同别名。具体功能和依赖关系应按已安装的 ROCm 版本确认。

## 3. 环境检查

```bash
uname -a
cat /etc/os-release
command -v rocminfo
command -v amd-smi
command -v rocprofv3
command -v rocprofv3-avail

rocminfo
amd-smi --help
rocprofv3 --version
rocprofv3 --help
rocprofv3-avail --help
```

部分环境仍会使用 rocm-smi，部分新版本以 amd-smi 为主要入口。命令是否存在取决于安装包和 ROCm 版本。rocprofv3 常见安装位置是 `/opt/rocm/bin`：

```bash
export PATH=/opt/rocm/bin:$PATH
```

如果 rocminfo 都无法正常识别 GPU，应先排查驱动、运行时、容器设备映射和权限，不要直接把问题归因于 Profiler。

## 4. 准备可重复的测试程序

Profiling 前先确保应用本身能稳定运行。建议准备一个短小、输入规模固定的 HIP 或 PyTorch 测试程序，并记录：
- GPU 型号和数量；
- 操作系统、内核、驱动和 ROCm 版本；
- 应用及依赖版本；
- 输入规模、数据类型和执行次数；
- 是否有其他进程共享 GPU；
- 预热次数和正式测量次数。

先运行原始程序，确认结果正确、耗时稳定，再用 Profiler 包裹它。不要把首次初始化、模型加载和正式计算混在同一个测量区间里。

## 5. 第一轮：采集应用时间线

第一轮回答：应用执行了哪些 GPU 工作，Kernel 和内存拷贝各占多少时间？

```bash
mkdir -p profile-output

rocprofv3 \
  --kernel-trace \
  --memory-copy-trace \
  --output-format rocpd \
  --output-directory profile-output \
  -- ./your_application --your-arguments
```

- `--kernel-trace`：记录 GPU Kernel Dispatch 相关事件。
- `--memory-copy-trace`：记录内存拷贝相关事件。
- `--output-format rocpd`：保存为 ROCm Profiling 数据库格式。
- `--output-directory`：指定输出目录。
- `--`：分隔 Profiler 参数与目标应用命令。

请先用当前安装版本的 `rocprofv3 --help` 核实选项。不同版本的参数、输出格式和默认行为可能变化。

Python 启动的应用也可以作为目标命令：

```bash
rocprofv3 \
  --kernel-trace \
  --memory-copy-trace \
  --output-format rocpd \
  --output-directory profile-output \
  -- python benchmark.py
```

Python 环境必须已经能正常使用 ROCm 版 PyTorch 或对应 HIP 库。Profiler 不会替你修复框架和运行时的兼容问题。

## 6. 检查和转换采集结果

```bash
find profile-output -maxdepth 2 -type f -print
rocpd --help
rocpd convert --help
```

安装版本支持转换工具时，可将数据库转换为 CSV：

```bash
rocpd convert \
  -i profile-output/your_profile_results.db \
  --output-format csv
```

实际数据库文件名以本次采集输出为准。较新的 ROCprofiler-SDK 文档推荐优先保存 rocpd 数据，再按需转换为 CSV 等格式。不要默认依赖旧教程中直接输出 CSV 的做法；某些新版本已将部分直接输出格式标记为弃用，且可能无法覆盖全部跟踪数据。转换选项以本机 `rocpd convert --help` 为准。

## 7. 时间线先看什么

1. **Kernel 是否连续执行？** 如果 Kernel 之间有明显空洞，应用可能在等待 CPU、同步、数据准备或运行时调度。
2. **是否有大量短 Kernel？** 很多极短 Kernel 可能让启动和调度开销占比变高。
3. **内存拷贝是否频繁？** 如果 H2D、D2H 或设备内拷贝占据大量时间，应检查数据是否反复搬运。
4. **是否存在同步等待？** 同步可能破坏 CPU/GPU 流水线重叠。
5. **热点 Kernel 是否集中？** 少数 Kernel 占据大部分 GPU 时间时，优先分析它们。
6. **CPU API 与 GPU 活动是否对应？** 将 API 调用、Kernel Dispatch 和拷贝事件关联起来，避免只看 GPU 侧孤立片段。

先按 Kernel 名称、调用次数、累计耗时和平均耗时排序。注意区分累计耗时和单次耗时：某 Kernel 单次很快，但被调用几十万次，也可能是总耗时大户。

## 8. 第二轮：收集硬件性能计数器

先确认当前设备支持哪些硬件计数器：

```bash
rocprofv3-avail --help
rocprofv3-avail
```

rocprofv3-avail 用于列出当前设备、架构和工具版本可用的硬件计数器及派生指标。不要从其他 GPU 型号的文章复制一组 Counter 名称，直接假设本机支持。

使用计数器时注意：
- Counter 名称和可用性会随 GPU 架构变化。
- 某些 Counter 不能在同一轮采集中同时读取，可能需要多轮 Pass。
- 计数器采集可能增加开销，采集结果不一定等于无 Profiling 时的真实耗时。
- 不同指标可能有归一化、采样窗口或派生计算口径，不能只看字段名猜含义。

先查看工具文档和本机帮助中关于 `--pmc`、输入配置文件或 Counter 选择的说明，再按实际支持的参数采集。初学者不建议一开始就收集全部硬件计数器。

## 9. 从现象形成瓶颈假设

| 观察现象 | 可能的方向 | 下一步验证 |
|---|---|---|
| Kernel 时间线有较大空洞 | CPU 准备、同步等待、调度或数据供给不足 | 对齐 HIP API、CPU 时间线和 Kernel Dispatch |
| 内存拷贝时间占比高 | Host/Device 数据频繁搬运 | 检查数据驻留、重复拷贝和异步传输 |
| 某个 Kernel 累计耗时最高 | 热点 Kernel | 按输入形状、调用次数和单次耗时拆分 |
| Kernel 耗时高且访存活动明显 | 可能受访存路径限制 | 查看支持的缓存、内存流量和带宽相关指标 |
| Kernel 耗时高但访存指标不突出 | 可能受计算、指令或资源占用限制 | 查看计算管线、指令和占用相关指标 |
| VGPR/SGPR 或 LDS 资源占用较大 | 可能限制并发驻留或影响资源分配 | 对照 Kernel 资源信息和目标架构文档 |
| Scratch 使用异常 | 可能存在寄存器溢出等资源压力 | 查看 Kernel 资源信息、编译报告和工具指标 |
| GPU 工作量很少但请求延迟很高 | 瓶颈可能在 GPU 之外 | 检查服务排队、CPU、数据预处理和网络 |

以上是排查假设，不是看到现象就能直接下结论。LDS 使用量高不必然是问题；只有当它与驻留限制、吞吐下降和可重复的性能差异相互印证时，才值得考虑调整。

## 10. 用最小实验验证优化

找到热点后，每次只改变一个因素，例如：
- 减少不必要的 Host/Device 拷贝；
- 调整 Workgroup 大小；
- 优化内存访问连续性和合并访问；
- 减少不必要的同步；
- 调整数据复用方式，合理使用 LDS；
- 降低寄存器压力或避免不必要的临时变量；
- 合并过多的极短 Kernel。

保持输入形状、数据类型、执行次数、预热方式和设备状态一致。建议记录：

| 版本 | Kernel 平均耗时 | Kernel 累计耗时 | 拷贝耗时 | 端到端耗时 | 结果正确性 |
|---|---:|---:|---:|---:|---|
| Baseline | 实测 | 实测 | 实测 | 实测 | 通过/失败 |
| Optimized | 实测 | 实测 | 实测 | 实测 | 通过/失败 |

不要只比较 Profiler 中的单个 Kernel 时间。优化可能让 Kernel 更快，却增加拷贝、同步或 CPU 开销，最终端到端反而更慢。

## 11. 运维视角：安全地做 Profiling

Profiling 不是完全无成本的操作。它可能增加 CPU/GPU 开销、输出大量数据，并暴露 Kernel 名称、文件路径、进程信息等环境细节。

生产环境建议：
- 优先在隔离测试环境复现；
- 生产采集必须经过授权和变更审批；
- 选择短时间、低流量、代表性请求；
- 不要默认对所有 GPU 进程持续开启高开销采样；
- 采集前后记录请求延迟、吞吐和错误率；
- 输出文件按企业数据规范保存、脱敏和设置访问权限；
- 采集完成后确认 Profiler 进程退出，清理临时文件；
- 如果采集导致服务指标恶化，立即停止并按预案恢复。

容器环境还需要确认设备节点、驱动挂载、Profiler 动态库和权限。容器内有 rocprofv3 命令，不代表它一定能正确分析宿主机 GPU 上的目标进程。

## 12. Profiling 记录模板

```text
问题描述：
采集时间：
环境 / 主机：
GPU 型号与数量：
驱动 / ROCm 版本：
应用 / 框架版本：
输入规模 / 数据类型：
并发与负载条件：

基线：
- 端到端耗时：
- GPU Kernel 累计耗时：
- 内存拷贝耗时：
- 最热点 Kernel：
- 请求吞吐与延迟：

采集方式：
- rocprofv3 版本：
- 开启的 Trace / Counter：
- 输出格式：
- 是否存在其他 GPU 任务：

初步假设：
支持证据：
反证或未知项：
优化动作：
优化后结果：
正确性验证：
回滚方式：
结论：
```

## 13. 建议学习顺序

1. 先掌握 GPU 利用率、显存容量、带宽和 Kernel 时间的区别。
2. 用 rocprofv3 采集一次简单 HIP 程序的 Kernel 与内存拷贝时间线。
3. 学会从累计耗时和调用次数中筛选热点。
4. 使用 rocprofv3-avail 确认本机支持的 Counter。
5. 对一个热点 Kernel 做少量计数器采集，理解资源和访存行为。
6. 修改一个因素，重复测试并验证端到端收益。
7. 再学习 PC Sampling、Thread Trace 和 ROCm Systems Profiler 等更深入工具。

## 参考资料

- [ROCprofiler-SDK 官方文档](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/)
- [rocprofv3 使用指南](https://rocm.docs.amd.com/projects/rocprofiler-sdk/en/latest/how-to/using-rocprofv3.html)
- [ROCm Profiling 工具概览](https://rocm.docs.amd.com/en/latest/components/profiling-tools-overview.html)
- [ROCm 官方文档](https://rocm.docs.amd.com/)

**核心原则：先用时间线找出时间花在哪里，再用硬件计数器解释为什么慢，最后用固定条件的对照实验验证优化是否真正有效。**
