# ROCm 技术栈入门：从识别 GPU 到定位运行环境问题

> 面向第一次接触 AMD GPU / ROCm 的开发者和运维人员。本文侧重理解组件分工、检查运行环境和建立排障顺序，不等同于生产环境部署手册。

## 1. ROCm 是什么

ROCm（Radeon Open Compute）是 AMD 面向 GPU 计算的软件平台。它不是某一个单独的驱动，也不只是一个编译器，而是一组协同工作的组件和开发工具。

可以先把它理解为一条软件链路：

```text
应用 / 深度学习框架
        |
HIP、ROCm 数学库等编程接口
        |
编译器、运行时和 GPU 计算库
        |
AMD GPU 驱动与操作系统
        |
AMD GPU 硬件
```

不同发行版、ROCm 版本和 GPU 型号支持的组件组合可能不同。部署前应以 AMD 官方兼容性矩阵为准，不能只看“机器上有 AMD 显卡”就认定能够运行某个 ROCm 版本。

## 2. 几个容易混淆的名称

| 名称 | 主要职责 | 可以怎么理解 |
|---|---|---|
| ROCm | GPU 计算软件平台的总称 | 一套工具箱和软件生态 |
| HIP | GPU 编程模型与 API | 应用调用 GPU 能力的编程接口 |
| HIP-Clang / ROCm 编译工具链 | 编译 HIP 等设备代码 | 把程序转换成 GPU 可执行代码 |
| HIP runtime | 程序运行时接口 | 管理设备、内存和 kernel 启动等运行操作 |
| rocBLAS | BLAS 线性代数库 | 提供矩阵、向量等基础计算 |
| MIOpen | 深度学习算子库 | 提供常见神经网络计算算子 |
| rocminfo | 查询系统可见的 HSA agent 等设备信息 | 查看运行时能识别到什么设备 |
| rocm-smi | 查询和管理支持的 AMD GPU 状态 | 查看设备状态、温度、功耗等信息 |

注意：ROCm 的组件边界会随版本演进。排障时应把“驱动是否正常”“运行时是否识别设备”“应用是否使用了正确的库”分开验证。

## 3. HIP 与 CUDA 是什么关系

HIP 是 AMD ROCm 生态中的 GPU 编程接口，设计上提供与 CUDA 相似的编程模型。它帮助开发者编写可以面向 AMD GPU 等后端构建的 GPU 程序。

但这不意味着任意 CUDA 程序都能不经修改直接运行在 AMD GPU 上：

- CUDA 专有 API、库和工具不一定存在一一对应的 HIP 实现。
- 源码迁移可能需要替换 API、调整构建配置和处理平台差异。
- 即使代码成功编译，也仍需验证数值结果、性能和边界行为。

因此，“HIP 与 CUDA 类似”应理解为编程模型和迁移方向相近，而不是二进制兼容。

## 4. 先确认系统能否识别 GPU

在安装或运行框架之前，先收集基础信息：

```bash
# 查看操作系统和内核
uname -a
cat /etc/os-release

# 查看 PCI 总线是否枚举到 AMD 显卡
lspci -nn | grep -Ei 'VGA|Display|AMD'

# 查看 ROCm 工具是否安装
command -v rocminfo
command -v rocm-smi
command -v hipconfig
command -v hipcc
```

这些命令回答的是不同问题：

- `lspci` 能看到设备：说明 PCI 层面枚举到了硬件，不代表 ROCm 已经能使用它。
- `rocminfo` 能列出 GPU agent：说明 ROCm/HSA 运行时能够识别相应设备。
- `rocm-smi` 能显示设备状态：说明管理工具能够查询设备，但仍不代表目标应用一定能成功执行 kernel。
- `hipcc` 存在：说明编译器命令可能已安装，不代表编译器、运行时和驱动版本一定匹配。

常用检查：

```bash
rocminfo
rocm-smi
hipconfig --full
hipcc --version
```

不同版本的命令参数可能变化，遇到不支持的选项时先运行 `命令 --help`，并查看对应版本的官方文档。

## 5. 从“看得到卡”到“程序能运行”的分层检查

建议按下面顺序排查，避免一开始就把问题归咎于模型框架：

1. **硬件枚举**：`lspci` 是否能看到目标 GPU？
2. **驱动层**：内核驱动是否加载？系统日志是否有驱动初始化错误？
3. **设备权限**：运行用户是否有访问相关设备节点的权限？
4. **ROCm 运行时**：`rocminfo` 是否能列出预期 GPU agent？
5. **编译工具链**：`hipconfig`、`hipcc` 是否指向预期安装位置和版本？
6. **基础计算验证**：运行与当前 GPU、ROCm 版本匹配的官方示例或最小 HIP 程序。
7. **框架层**：最后再检查 PyTorch 等框架的构建版本、设备可见性和算子支持。

如果前一层没有通过，不要直接跳到后一层反复修改框架参数。

## 6. Wavefront 与 Workgroup：理解 GPU 并行执行

GPU kernel 通常由大量线程执行。HIP 编程中常见的概念包括：

- **Work-item / Thread**：执行 kernel 的单个线程。
- **Workgroup / Block**：一组协作执行的线程。
- **Wavefront**：硬件调度和执行的一组线程，概念上可与 NVIDIA CUDA 的 warp 对照理解，但具体宽度与架构有关。

不要把 wavefront 宽度写死成所有 AMD GPU 都相同的数字。不同 GPU 架构和执行模式可能支持不同宽度；应查询目标设备和对应架构文档。某些 RDNA 场景支持 wave32 与 wave64，而 CDNA 数据中心计算架构常见 wave64。具体以目标型号、编译目标和运行配置为准。

线程组织示意：

```text
Kernel
  └── Grid
       ├── Workgroup 0
       │    ├── Wavefront 0
       │    └── Wavefront 1
       └── Workgroup 1
            ├── Wavefront 0
            └── Wavefront 1
```

Workgroup 是程序员组织线程协作的逻辑单位；wavefront 则更贴近硬件执行粒度。两者不能混为一谈。

## 7. LDS 是什么

LDS（Local Data Share）是 AMD GPU 上供同一 workgroup 内线程协作使用的片上共享存储资源。它可以用于线程间数据交换和数据复用，减少重复访问更远层级的显存。

可以把它类比为一个 workgroup 专属的共享工作台：

- 同一 workgroup 的线程可以按规则读写共享数据。
- 不同 workgroup 通常不能直接把对方的 LDS 当作共享内存使用。
- LDS 容量有限，使用过多可能限制一个计算单元同时驻留的 workgroup 数量。
- 线程同步必须遵循编程模型要求，不能认为写入后其他线程必然立即可见。

LDS 不等于 GPU 全局显存，也不等于 CPU 内存。

## 8. 常见现象与定位方向

| 现象 | 优先检查 |
|---|---|
| `lspci` 看不到 GPU | 硬件连接、BIOS、PCIe 和主机层面 |
| `lspci` 可见但 `rocminfo` 无 GPU agent | 内核驱动、ROCm/HSA 运行时、设备支持情况 |
| `rocminfo` 正常但应用报设备不可用 | 用户权限、容器设备映射、框架构建版本 |
| `hipcc` 找不到 | ROCm 开发工具是否安装、PATH 配置 |
| 编译成功但 kernel 运行失败 | 目标架构、运行时、驱动兼容性及 kernel 代码 |
| 能运行但性能很差 | 数据传输、访存模式、占用率、同步和 kernel 配置 |

容器场景还需要额外检查宿主机驱动、容器设备映射、设备节点权限以及容器内用户态 ROCm 组件之间的兼容性。不要仅凭容器内安装了工具包就判断 GPU 已正确透传。

## 9. 一份最小信息采集清单

遇到 ROCm 问题时，建议先记录以下信息，再开始改环境：

```bash
{
  echo '=== OS ==='
  cat /etc/os-release
  echo '=== Kernel ==='
  uname -r
  echo '=== PCI GPU ==='
  lspci -nn | grep -Ei 'VGA|Display|AMD' || true
  echo '=== ROCm tools ==='
  command -v rocminfo || true
  command -v rocm-smi || true
  command -v hipconfig || true
  command -v hipcc || true
  echo '=== ROCm device info ==='
  rocminfo 2>&1 | head -n 100
  echo '=== GPU status ==='
  rocm-smi 2>&1 | head -n 100
} 
```

采集结果可能包含主机名、设备标识或环境路径。对外提交日志前应检查并脱敏，不要上传企业内部地址、凭据或敏感业务信息。

## 10. 官方资料

- [ROCm 官方文档](https://rocm.docs.amd.com/)
- [ROCm GitHub 仓库](https://github.com/ROCm/ROCm)
- [HIP 编程指南](https://rocm.docs.amd.com/projects/HIP/en/latest/)
- [ROCm 安装与兼容性说明](https://rocm.docs.amd.com/projects/install-on-linux/en/latest/)

## 总结

记住这条排障主线：

**PCI 能看到设备 → 驱动正常 → ROCm 运行时识别设备 → HIP 工具链可用 → 最小计算程序成功 → 深度学习框架正常。**

每一层验证通过后再进入下一层，才能更快定位问题。