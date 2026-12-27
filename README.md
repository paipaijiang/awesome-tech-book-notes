# Awesome Tech Book Notes

一个持续更新的技术学习与实践笔记仓库，主要记录 AI 基础设施、AIOps、可观测性、云原生和后端工程相关知识。

这里不仅整理书籍阅读笔记，也沉淀概念解释、架构分析、运维排障思路和可复现实验。

## 内容目录

| 目录 | 内容与重点文章 |
|---|---|
| AI | 大模型基础、推理服务、模型路由、Agent 与 RAG；[ROCm 性能剖析实战](AI/ROCm性能剖析实战：使用rocprofv3定位Kernel与访存瓶颈.md)、[HIP 矩阵乘法与 rocprofv3 实验](AI/实验/hip-matmul-profiling/README.md)、[AMD GPU 架构与 ROCm 核心概念](AI/AMD_GPU架构与ROCm核心概念.md)、[GPU 内存带宽与计算瓶颈分析](AI/GPU内存带宽与计算瓶颈分析实战.md)、[GPU 性能分析实战](AI/GPU性能分析实战：从GPU利用率到显存带宽、Kernel时间线.md)、[PyTorch GPU 性能基准测试](AI/PyTorch_GPU性能基准测试实战.md)、[Router 与 Worker](AI/AI推理服务Router与Worker入门.md)、[KV Cache](AI/KVCache入门与显存占用.md)、[Prefill 与 Decode](AI/Prefill与Decode原理及推理性能排障.md)、[推理服务监控指标体系](AI/推理服务监控指标体系与排障实战.md)、[推理服务容量估算与压测](AI/大模型推理服务容量估算与压测方法实战.md)、[推理性能优化实战](AI/大模型推理性能优化实战：批处理、缓存与并行策略.md)、[推理服务发布与回滚 Runbook](AI/大模型推理服务变更发布与回滚Runbook.md) |
| AIOps | 告警治理、根因分析、自动化运维；[告警事件生命周期](AIOps/告警事件生命周期与状态机设计.md)、[SOP 检索质量评估](AIOps/SOP检索质量评估与阈值校准.md)、[SOP 知识库版本管理与安全发布](AIOps/SOP知识库版本管理与安全发布实践.md)、[RCA Agent 工具调用编排](AIOps/RCA%20Agent工具调用编排与失败降级.md)、[告警关联项目](AIOps/alert-correlation/README.md) |
| Observability | Metrics、Logs、Traces、Prometheus；[OpenTelemetry 入门](Observability/OpenTelemetry入门与三类可观测性信号.md)、[PromQL 运维排障](Observability/PromQL入门与运维排障.md)、[Prometheus 采集链路与 Target 排障](Observability/Prometheus采集链路与Target排障.md)、[Grafana 仪表盘与告警实践](Observability/Grafana仪表盘与Prometheus告警实践.md)、[Prometheus 高基数问题定位与治理](Observability/Prometheus高基数问题定位与治理实战.md)、[SLO 错误预算与燃烧率](Observability/SLO错误预算与燃烧率实战.md) |
| Cloud-Native | Kubernetes 健康探针、调度、服务发现和网络；[健康探针](Cloud-Native/Kubernetes健康探针配置与排障.md)、[Pending 排障](Cloud-Native/Kubernetes调度机制与Pending排障.md)、[Service、DNS 与服务发现](Cloud-Native/Kubernetes_Service_DNS与服务发现.md)、[滚动发布与回滚排障](Cloud-Native/Kubernetes滚动发布与回滚排障.md) |
| Backend | Python、FastAPI、Redis、数据库与接口工程；[FastAPI 接口工程实践](Backend/FastAPI接口工程实践：参数校验错误处理与幂等性.md)、[Redis 缓存实践与故障排查](Backend/Redis缓存实践与常见故障排查.md)、[SQL 索引与执行计划](Backend/SQL索引与执行计划排查.md) |
| Architecture | 分布式系统、系统设计、高可用和缓存；[负载均衡与故障隔离](Architecture/负载均衡高可用与故障隔离入门.md)、[缓存设计与一致性策略](Architecture/缓存设计与一致性策略实战.md)、[消息队列与幂等消费](Architecture/消息队列投递语义与幂等消费.md) |
| Books | 技术书籍阅读方法、概念验证和实验记录；[阅读笔记方法与模板](Books/技术书籍阅读笔记方法与模板.md)、[概念验证与实验记录](Books/技术概念验证与实验记录方法.md) |
| Python 自动化运维 | Python 巡检脚本、自动化测试与运维工具；[并发巡检与超时控制](Python自动化运维/并发巡检与超时控制.md)、[SSH 批量巡检与安全执行](Python自动化运维/SSH批量巡检与安全执行.md)、[SLO 错误预算燃烧率计算](Python自动化运维/SLO错误预算燃烧率计算.py) |
| Linux 运维实战 | Shell 巡检、日志分析、服务健康检查与常用命令；[systemd 服务管理与故障排查](Linux运维实战/systemd服务管理与故障排查.md) |
| Linux 日志分析与故障定位 | Java 异常、Nginx 访问日志、日志时间线与故障复盘；[Java 线程栈与 GC 日志排查](Linux日志分析与故障定位/Java线程栈与GC日志排查.md) |
| Linux 网络运维与故障排查 | DNS、TCP 端口、连接状态与网络诊断；[TCP 连接状态与故障定位](Linux网络运维与故障排查/TCP连接状态与故障定位.md) |
| Linux 性能排障 | CPU、内存、进程、磁盘 I/O 与网络连接诊断；[内存与 OOM 故障排查](Linux性能排障/Linux内存与OOM故障排查.md) |

## 学习路线

1. 基础设施：Linux、网络、容器、Kubernetes。
2. 可观测性：Metrics、Logs、Traces、Prometheus。
3. 后端工程：Python、FastAPI、Redis、数据库与 API。
4. AI 推理平台：GPU 硬件基础、线程执行与存储层次、Router、Worker、KV Cache、推理服务监控。
5. AIOps：告警治理、SOP、根因分析和自动化闭环。
6. 架构能力：缓存、一致性、高可用、容量规划和故障隔离。

## 笔记约定

- 使用自己的语言解释技术概念。
- 尽可能提供原理、应用场景、命令示例和运维实践。
- 区分已验证事实、实验结果与个人推断。
- 引用外部资料时注明来源。
- 不提交真实凭据、内部地址或敏感业务数据。
- 未在目标环境执行的示例，不标注为生产验证通过。

## 项目目标

持续沉淀可复用的技术知识，将学习过程转化为文档、实验和开源实践。


## 本轮新增专题

- [vLLM 与 SGLang 推理框架架构](AI/vLLM与SGLang推理框架架构与部署前检查.md)
- [应用拓扑建模与 RCA 证据治理](AIOps/应用拓扑建模与RCA证据质量治理.md)
- [分布式锁选型与故障边界](Architecture/分布式锁选型与故障边界.md)
- [Python 配置、日志与依赖管理](Backend/Python配置日志与依赖管理工程实践.md)
- [技术知识库维护与版本化](Books/技术知识库维护与版本化方法.md)
- [Kubernetes 资源配额与 HPA](Cloud-Native/Kubernetes资源配额与HPA容量治理.md)
- [Linux 磁盘空间与 inode 排障](Linux性能排障/Linux磁盘空间与inode故障排查.md)
- [Linux 日志轮转与 journald](Linux日志分析与故障定位/Linux日志轮转与journald排查.md)
- [TLS 证书与 HTTPS 链路排障](Linux网络运维与故障排查/TLS证书与HTTPS链路排障.md)
- [Linux 备份、恢复与校验](Linux运维实战/Linux备份恢复与校验实战.md)
- [Alertmanager 分组、抑制与通知路由](Observability/Alertmanager告警分组抑制与通知路由.md)
- [Python 运维脚本配置、日志与退出码规范](Python自动化运维/Python运维脚本配置日志与退出码规范.md)
- [RAG 检索链路与离线评估实战](AI/RAG检索链路与离线评估实战.md)
- [告警数据质量与轮询采集可靠性治理](AIOps/告警数据质量与轮询采集可靠性治理.md)
- [分布式事务与最终一致性排障](Architecture/分布式事务与最终一致性排障.md)
- [异步任务与连接池容量治理](Backend/异步任务与连接池容量治理.md)
- [技术资料可信度评估与引用规范](Books/技术资料可信度评估与引用规范.md)
- [Kubernetes 配置管理与 Secret 安全实践](Cloud-Native/Kubernetes配置管理与Secret安全实践.md)
- [vmstat 与 pidstat 联合定位性能瓶颈](Linux性能排障/vmstat与pidstat联合定位性能瓶颈.md)
- [结构化日志与 TraceID 关联排障](Linux日志分析与故障定位/结构化日志与TraceID关联排障.md)
- [tcpdump 抓包与网络分层诊断](Linux网络运维与故障排查/tcpdump抓包与网络分层诊断.md)
- [定时任务与 systemd timer 运维实践](Linux运维实战/定时任务与systemd_timer运维实践.md)
- [Prometheus 直方图分位数与延迟分析](Observability/Prometheus直方图分位数与延迟分析.md)
- [HTTP 接口轮询、重试与分页采集](Python自动化运维/HTTP接口轮询重试与分页采集.md)


## 完整文章索引

各分类完整文章清单与实时篇数请查看[技术知识库文章索引](目录索引.md)。

## 分类文章数量

| 分类 | 正文篇数 |
|---|---:|
| AI | 20 |
| AIOps | 19 |
| Architecture | 15 |
| Backend | 15 |
| Books | 15 |
| Cloud-Native | 15 |
| Linux性能排障 | 15 |
| Linux日志分析与故障定位 | 15 |
| Linux网络运维与故障排查 | 15 |
| Linux运维实战 | 15 |
| Observability | 15 |
| Python自动化运维 | 15 |

完整文章目录见[目录索引](目录索引.md)。
