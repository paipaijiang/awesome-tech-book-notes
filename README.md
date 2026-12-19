# Awesome Tech Book Notes

一个持续更新的技术学习与实践笔记仓库，主要记录 AI 基础设施、AIOps、可观测性、云原生和后端工程相关知识。

这里不仅整理书籍阅读笔记，也沉淀概念解释、架构分析、运维排障思路和可复现实验。

## 内容目录

| 目录 | 内容 |
|---|---|
| AI | 大模型基础、推理服务、模型路由、Agent 与 RAG；[AMD GPU 架构与 ROCm 核心概念](AI/AMD_GPU架构与ROCm核心概念.md)；[ROCm 技术栈入门与环境排障](AI/ROCm技术栈入门与环境排障.md)；[GPU 显存、算力与 Tensor Core 入门](AI/GPU显存算力与TensorCore入门.md)；[CUDA 与 Tensor Core 的区别](AI/CUDA与TensorCore的区别.md)；[Tensor Core 与 CUDA Core：GPU 算力单元通俗讲解](AI/Tensor_Core与CUDA_Core：GPU算力单元通俗讲解.md)；[GPU 线程组织与共享内存](AI/GPU线程组织与共享内存：Warp、Wavefront、Workgroup与LDS.md)；[GPU 内存带宽与计算瓶颈分析实战](AI/GPU内存带宽与计算瓶颈分析实战.md)；[GPU 性能分析实战](AI/GPU性能分析实战：从GPU利用率到显存带宽、Kernel时间线.md)；[PyTorch GPU 性能基准测试实战](AI/PyTorch_GPU性能基准测试实战.md)；[AI 推理服务 Router 与 Worker 入门](AI/AI推理服务Router与Worker入门.md)；[KV Cache 入门与显存占用](AI/KVCache入门与显存占用.md)；[Prefill 与 Decode 原理及推理性能排障](AI/Prefill与Decode原理及推理性能排障.md) |
| AIOps | 告警治理、根因分析、自动化运维；[告警事件生命周期与状态机设计](AIOps/告警事件生命周期与状态机设计.md)；[RCA 置信度评估与人工反馈闭环](AIOps/RCA置信度评估与人工反馈闭环.md)；[SOP 检索质量评估与阈值校准](AIOps/SOP检索质量评估与阈值校准.md)；[RCA Agent 工具调用编排与失败降级](AIOps/RCA%20Agent工具调用编排与失败降级.md)；[Python 告警去重与事件关联项目](AIOps/alert-correlation/README.md) |
| Observability | OpenTelemetry、Prometheus、Grafana；[OpenTelemetry 入门与三类可观测性信号](Observability/OpenTelemetry入门与三类可观测性信号.md)；[PromQL 入门与运维排障](Observability/PromQL入门与运维排障.md) |
| Cloud-Native | Kubernetes、容器、服务部署与调度；[Kubernetes 健康探针配置与排障](Cloud-Native/Kubernetes健康探针配置与排障.md)；[Kubernetes 调度机制与 Pending 排障](Cloud-Native/Kubernetes调度机制与Pending排障.md) |
| Backend | Python、FastAPI、Java、Redis；[FastAPI 接口工程实践](Backend/FastAPI接口工程实践：参数校验错误处理与幂等性.md) |
| Python 自动化运维 | Python 巡检脚本、自动化测试与运维工具 |
| Linux 运维实战 | Shell 巡检、日志分析、服务健康检查与常用命令 |
| Linux 日志分析与故障定位 | Java 异常、Nginx 访问日志、日志时间线与故障复盘 |
| Linux 网络运维与故障排查 | DNS、TCP 端口、连接状态与网络诊断 |
| Linux 性能排障 | CPU、内存、进程、磁盘 IO 与网络连接诊断；[Linux CPU 负载与使用率排障](Linux性能排障/Linux_CPU负载与使用率排障.md)；[Linux 磁盘 I/O 排障实战](Linux性能排障/Linux磁盘IO排障实战.md) |
| Architecture | 分布式系统、系统设计与架构模式；[负载均衡、高可用与故障隔离](Architecture/负载均衡高可用与故障隔离入门.md) |
| Books | 技术书籍阅读摘要与思考；[阅读笔记方法与模板](Books/技术书籍阅读笔记方法与模板.md) |

## 学习路线

1. 基础设施：Linux、网络、容器、Kubernetes。
2. 可观测性：Metrics、Logs、Traces。
3. AI 推理平台：GPU 硬件基础、线程执行与存储层次、Router、Worker、KV Cache。
4. AIOps：告警治理、SOP、根因分析。
5. 工程实践：Python、FastAPI 和自动化工具。

## 笔记约定

- 使用自己的语言解释技术概念。
- 尽可能提供原理、应用场景和运维实践。
- 区分已验证事实与个人推测。
- 引用外部资料时注明来源。
- 不提交真实凭据、内部地址或敏感业务数据。

## 项目目标

持续沉淀可复用的技术知识，将学习过程转化为文档、实验和开源实践。
