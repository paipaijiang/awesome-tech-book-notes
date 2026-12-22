# AI 技术笔记

记录大模型基础、GPU 计算、推理服务、模型路由、Agent、RAG 与 AI 基础设施。

## 已有文章

### GPU 与计算基础
- [AMD GPU 架构与 ROCm 核心概念](./AMD_GPU架构与ROCm核心概念.md)
- [ROCm 技术栈入门与环境排障](./ROCm技术栈入门与环境排障.md)
- [GPU 显存、算力与 Tensor Core 入门](./GPU显存算力与TensorCore入门.md)
- [CUDA 与 Tensor Core 的区别](./CUDA与TensorCore的区别.md)
- [Tensor Core 与 CUDA Core：GPU 算力单元通俗讲解](./Tensor_Core与CUDA_Core：GPU算力单元通俗讲解.md)
- [GPU 线程组织与共享内存：Warp、Wavefront、Workgroup 与 LDS](./GPU线程组织与共享内存：Warp、Wavefront、Workgroup与LDS.md)
- [GPU 内存带宽与计算瓶颈分析实战](./GPU内存带宽与计算瓶颈分析实战.md)
- [GPU 性能分析实战：从 GPU 利用率到显存带宽、Kernel 时间线](./GPU性能分析实战：从GPU利用率到显存带宽、Kernel时间线.md)
- [PyTorch GPU 性能基准测试实战](./PyTorch_GPU性能基准测试实战.md)
- [GPU 性能基准测试 Python 脚本](./实验/GPU性能基准测试.py)

### 大模型推理
- [KV Cache 入门与显存占用](./KVCache入门与显存占用.md)
- [大模型推理服务容量估算与压测方法实战](./大模型推理服务容量估算与压测方法实战.md)：估算权重与 KV Cache 显存，设计并发、长度分布和稳定性压测，结合 TTFT/TPOT 与 GPU 指标定位瓶颈。
- [Prefill 与 Decode 原理及推理性能排障](./Prefill与Decode原理及推理性能排障.md)

### 推理服务与调度
- [AI 推理服务 Router 与 Worker 入门](./AI推理服务Router与Worker入门.md)
- [AI 模型推理平台的负载均衡与请求路由](./人工智能推理平台负载均衡与请求路由.md)
- [AI 推理服务监控指标体系与排障实战](./推理服务监控指标体系与排障实战.md)：从 Router、Worker 到 TTFT、TPOT、KV Cache 和 GPU，包含 PromQL、Recording Rules、告警模板和排障方法。

## 后续计划

- vLLM、SGLang 推理服务架构与部署实践
- Agent、MCP、Skills 与工作流编排
- RAG 检索增强生成
- GPU 监控指标、性能剖析与故障排查实战

## 阅读建议

1. 先理解 GPU 显存、算力、带宽和 Tensor Core。
2. 再学习 Thread、Warp/Wavefront、Block/Workgroup 与共享内存/LDS。
3. 接着学习 KV Cache、Prefill 与 Decode。
4. 最后学习 Router、Worker、负载均衡和缓存感知路由，再阅读监控指标体系。


### 本轮补充
- [vLLM 与 SGLang 推理框架架构与部署前检查](./vLLM与SGLang推理框架架构与部署前检查.md)：请求链路、调度、KV Cache、部署检查和压测关注点。


### 本轮补充
- [vLLM 与 SGLang 推理框架架构与部署前检查](./vLLM与SGLang推理框架架构与部署前检查.md)：请求链路、调度、KV Cache、部署检查和压测关注点。
