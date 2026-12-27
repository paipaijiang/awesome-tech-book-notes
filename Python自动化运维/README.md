# Python 自动化运维

本专题通过小而完整的 Python 项目，学习如何把日常运维动作变成可重复执行、可测试、可审计的脚本。

## 项目目录

- [磁盘空间巡检工具](./磁盘空间巡检.md)：从需求、代码结构到运行和测试的完整说明。
- [磁盘空间巡检.py](./磁盘空间巡检.py)：跨平台磁盘空间检查脚本。
- [test_磁盘空间巡检.py](./test_磁盘空间巡检.py)：使用 Python 标准库 unittest 编写的自动化测试。
- [并发巡检与超时控制.md](./并发巡检与超时控制.md)：使用线程池执行授权目标 TCP 巡检，包含并发上限、超时和异常汇总。
- [SSH批量巡检与安全执行.md](./SSH批量巡检与安全执行.md)：使用 Paramiko 对明确授权的主机执行只读巡检，强调主机密钥校验、低权限和并发控制。
- [SLO 错误预算燃烧率计算工具](./SLO错误预算燃烧率计算.py)：根据请求总数、失败数和 SLO 目标计算燃烧率及窗口预算消耗。
- [test_SLO错误预算燃烧率计算.py](./test_SLO错误预算燃烧率计算.py)：覆盖边界输入、公式和命令行输出的 unittest。
- [Prometheus 指标基数分析工具](./Prometheus指标基数分析.py)：离线读取文本快照，统计指标时间序列数、全局标签取值数和每个指标内部的标签取值数，支持 JSON/stdin。
- [test_Prometheus指标基数分析.py](./test_Prometheus指标基数分析.py)：覆盖标签转义、重复标签、基数统计、非法输入和 CLI。

- [HTTP 接口轮询、重试与分页采集](./HTTP接口轮询重试与分页采集.md)：超时、退避重试、游标、幂等写入和 checkpoint。

## 建议学习顺序

1. 先阅读项目说明，理解输入、输出和退出码。
2. 运行脚本，检查当前机器的磁盘空间。
3. 修改告警阈值，观察输出变化。
4. 运行自动化测试，理解如何验证脚本行为。
5. 再尝试把 JSON 输出接入定时任务或监控平台。

## 安全约定

- 示例只读取磁盘容量信息，不删除文件、不修改系统配置。
- 不在代码中写入账号、密码、Token 或内部地址。
- 在生产环境运行前，先明确执行用户权限、监控范围和告警接收方式。
- SLO 计算工具只处理用户提供的统计数值，不会自动连接或查询生产监控系统。
- Prometheus 基数分析工具只解析常见文本样本行，不是完整的 Prometheus/OpenMetrics 解析器；它不会连接 Prometheus，也不代表 TSDB 的实时活动序列数。


## 补充专题
- [Python 运维脚本配置、日志与退出码规范](./Python运维脚本配置日志与退出码规范.md)：适配 cron、systemd timer 和流水线的配置、日志及退出码约定。

## 本目录文章索引（15 篇）

- [HTTP接口轮询重试与分页采集](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/HTTP%E6%8E%A5%E5%8F%A3%E8%BD%AE%E8%AF%A2%E9%87%8D%E8%AF%95%E4%B8%8E%E5%88%86%E9%A1%B5%E9%87%87%E9%9B%86.md)
- [PythonHTTP客户端连接池与限流实践](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/PythonHTTP%E5%AE%A2%E6%88%B7%E7%AB%AF%E8%BF%9E%E6%8E%A5%E6%B1%A0%E4%B8%8E%E9%99%90%E6%B5%81%E5%AE%9E%E8%B7%B5.md)
- [Python定时任务防重入与分布式锁](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E5%AE%9A%E6%97%B6%E4%BB%BB%E5%8A%A1%E9%98%B2%E9%87%8D%E5%85%A5%E4%B8%8E%E5%88%86%E5%B8%83%E5%BC%8F%E9%94%81.md)
- [Python并发任务超时取消与资源清理](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E5%B9%B6%E5%8F%91%E4%BB%BB%E5%8A%A1%E8%B6%85%E6%97%B6%E5%8F%96%E6%B6%88%E4%B8%8E%E8%B5%84%E6%BA%90%E6%B8%85%E7%90%86.md)
- [Python接口采集数据校验与重试退避](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E6%8E%A5%E5%8F%A3%E9%87%87%E9%9B%86%E6%95%B0%E6%8D%AE%E6%A0%A1%E9%AA%8C%E4%B8%8E%E9%87%8D%E8%AF%95%E9%80%80%E9%81%BF.md)
- [Python文件批处理安全与断点续跑](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E6%96%87%E4%BB%B6%E6%89%B9%E5%A4%84%E7%90%86%E5%AE%89%E5%85%A8%E4%B8%8E%E6%96%AD%E7%82%B9%E7%BB%AD%E8%B7%91.md)
- [Python结构化日志与TraceID贯穿](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E7%BB%93%E6%9E%84%E5%8C%96%E6%97%A5%E5%BF%97%E4%B8%8ETraceID%E8%B4%AF%E7%A9%BF.md)
- [Python脚本单元测试与Mock外部依赖](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E8%84%9A%E6%9C%AC%E5%8D%95%E5%85%83%E6%B5%8B%E8%AF%95%E4%B8%8EMock%E5%A4%96%E9%83%A8%E4%BE%9D%E8%B5%96.md)
- [Python运维脚本并发限速与优雅退出](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E8%BF%90%E7%BB%B4%E8%84%9A%E6%9C%AC%E5%B9%B6%E5%8F%91%E9%99%90%E9%80%9F%E4%B8%8E%E4%BC%98%E9%9B%85%E9%80%80%E5%87%BA.md)
- [Python运维脚本配置日志与退出码规范](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E8%BF%90%E7%BB%B4%E8%84%9A%E6%9C%AC%E9%85%8D%E7%BD%AE%E6%97%A5%E5%BF%97%E4%B8%8E%E9%80%80%E5%87%BA%E7%A0%81%E8%A7%84%E8%8C%83.md)
- [Python配置文件与命令行参数管理](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E9%85%8D%E7%BD%AE%E6%96%87%E4%BB%B6%E4%B8%8E%E5%91%BD%E4%BB%A4%E8%A1%8C%E5%8F%82%E6%95%B0%E7%AE%A1%E7%90%86.md)
- [Python配置热加载与安全回滚](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/Python%E9%85%8D%E7%BD%AE%E7%83%AD%E5%8A%A0%E8%BD%BD%E4%B8%8E%E5%AE%89%E5%85%A8%E5%9B%9E%E6%BB%9A.md)
- [SSH批量巡检与安全执行](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/SSH%E6%89%B9%E9%87%8F%E5%B7%A1%E6%A3%80%E4%B8%8E%E5%AE%89%E5%85%A8%E6%89%A7%E8%A1%8C.md)
- [并发巡检与超时控制](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/%E5%B9%B6%E5%8F%91%E5%B7%A1%E6%A3%80%E4%B8%8E%E8%B6%85%E6%97%B6%E6%8E%A7%E5%88%B6.md)
- [磁盘空间巡检](Python%E8%87%AA%E5%8A%A8%E5%8C%96%E8%BF%90%E7%BB%B4/%E7%A3%81%E7%9B%98%E7%A9%BA%E9%97%B4%E5%B7%A1%E6%A3%80.md)
