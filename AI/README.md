# AI 技术笔记

记录大模型基础、GPU 计算、推理服务、模型路由、Agent、RAG 与 AI 基础设施。

## 已有文章

### GPU 与计算基础
- [AMD GPU 架构与 ROCm 核心概念](./AMD_GPU架构与ROCm核心概念.md)
- [ROCm 技术栈入门与环境排障](./ROCm技术栈入门与环境排障.md)
- [ROCm 性能剖析实战：使用 rocprofv3 定位 Kernel 与访存瓶颈](./ROCm性能剖析实战：使用rocprofv3定位Kernel与访存瓶颈.md)
- [GPU 显存、算力与 Tensor Core 入门](./GPU显存算力与TensorCore入门.md)
- [CUDA 与 Tensor Core 的区别](./CUDA与TensorCore的区别.md)
- [Tensor Core 与 CUDA Core：GPU 算力单元通俗讲解](./Tensor_Core与CUDA_Core：GPU算力单元通俗讲解.md)
- [GPU 线程组织与共享内存：Warp、Wavefront、Workgroup 与 LDS](./GPU线程组织与共享内存：Warp、Wavefront、Workgroup与LDS.md)
- [GPU 内存带宽与计算瓶颈分析实战](./GPU内存带宽与计算瓶颈分析实战.md)
- [GPU 性能分析实战：从 GPU 利用率到显存带宽、Kernel 时间线](./GPU性能分析实战：从GPU利用率到显存带宽、Kernel时间线.md)
- [PyTorch GPU 性能基准测试实战](./PyTorch_GPU性能基准测试实战.md)
- [GPU 性能基准测试 Python 脚本](./实验/GPU性能基准测试.py)
- [HIP 矩阵乘法与 rocprofv3 Profiling 实验](./实验/hip-matmul-profiling/README.md)

### 大模型推理
- [RAG 检索链路与离线评估实战](./RAG检索链路与离线评估实战.md)：从切分、召回、重排到离线评估和回归测试。
- [KV Cache 入门与显存占用](./KVCache入门与显存占用.md)
- [大模型推理服务容量估算与压测方法实战](./大模型推理服务容量估算与压测方法实战.md)
- [Prefill 与 Decode 原理及推理性能排障](./Prefill与Decode原理及推理性能排障.md)
- [大模型推理性能优化实战：批处理、缓存与并行策略](./大模型推理性能优化实战：批处理、缓存与并行策略.md)
- [大模型推理服务变更发布与回滚 Runbook](./大模型推理服务变更发布与回滚Runbook.md)

### 推理服务与调度
- [AI 推理服务 Router 与 Worker 入门](./AI推理服务Router与Worker入门.md)
- [AI 模型推理平台的负载均衡与请求路由](./人工智能推理平台负载均衡与请求路由.md)
- [AI 推理服务监控指标体系与排障实战](./推理服务监控指标体系与排障实战.md)
- [vLLM 与 SGLang 推理框架架构与部署前检查](./vLLM与SGLang推理框架架构与部署前检查.md)

## 阅读建议

1. 先理解 GPU 显存、算力、带宽和 Tensor Core。
2. 再学习 Thread、Warp/Wavefront、Block/Workgroup 与共享内存/LDS。
3. 接着学习 KV Cache、Prefill 与 Decode。
4. 然后学习 Continuous Batching、Chunked Prefill、Prefix Caching 和并行策略。
5. 最后学习 Router、Worker、负载均衡、容量规划和监控指标。

## 后续计划

- Agent、MCP、Skills 与工作流编排
- RAG 检索增强生成
- GPU 监控指标、性能剖析与故障排查实验
- vLLM / SGLang 在不同硬件环境下的部署与压测记录
