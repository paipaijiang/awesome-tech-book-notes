# Linux 进程与性能排障

本专题练习 Linux 主机性能问题的基础证据采集。目标不是靠一个命令直接判断根因，而是先形成一份可复核的现场信息。

## 文章与工具

| 文件 | 用途 |
|---|---|
| [Linux CPU 负载与使用率排障](./Linux_CPU负载与使用率排障.md) | 区分 Load Average、CPU 使用率、D 状态和容器 CPU 限制 |
| [Linux 磁盘 I/O 排障实战](./Linux磁盘IO排障实战.md) | 使用 iostat、pidstat、iotop 等定位磁盘延迟和进程 I/O |
| [Linux 性能排障案例](./Linux性能排障案例.md) | CPU、内存、磁盘和网络常见场景 |
| [Linux 内存与 OOM 故障排查](./Linux内存与OOM故障排查.md) | MemAvailable、Swap、RSS、OOM Killer 与容器内存限制 |
| [主机性能快照.sh](./主机性能快照.sh) | 收集负载、CPU、内存、磁盘、进程等基础信息 |
| [进程资源排行.py](./进程资源排行.py) | 按 CPU 或内存查看进程资源排行 |
| [网络连接快照.sh](./网络连接快照.sh) | 查看监听端口、TCP 状态分布和连接明细 |

## 快速使用

```bash
# 收集主机性能快照
bash 主机性能快照.sh

# 查看 CPU 占用最高的 10 个进程
python3 进程资源排行.py --sort cpu --limit 10

# 查看内存占用最高的 10 个进程
python3 进程资源排行.py --sort mem --limit 10

# 查看网络连接
bash 网络连接快照.sh
```

## 环境要求

- Bash 4+（脚本使用常见 Bash 语法）。
- Python 3.8+；进程排行通过系统 `ps` 命令读取数据，不需要安装第三方包。
- 常见工具：`uptime`、`free`、`ps`、`df`、`ss`、`vmstat`。缺少可选命令时脚本会提示并跳过对应项目。

## 如何理解结果

- Load Average 是系统运行队列负载的线索，不等同于 CPU 使用率。
- CPU 使用率高，要进一步确认是用户态、内核态、IO 等待，还是少数进程持续占用。
- 内存要结合 available、swap、缓存和业务进程 RSS 一起看。
- 磁盘空间充足不代表磁盘 IO 没有瓶颈。
- TCP 状态数量异常只是线索，需要结合服务端口、连接来源和时间趋势判断。

## 安全边界

所有脚本只采集和展示信息，不会 kill 进程、重启服务、清理缓存、修改网络配置或写入系统配置。采集结果可能包含进程参数、用户名、IP 和端口等信息，分享前应脱敏。


## 补充专题
- [Linux 磁盘空间与 inode 故障排查](./Linux磁盘空间与inode故障排查.md)：容量、inode、du/df 差异及已删除但仍被进程持有的文件。


## 新增专题
- [vmstat 与 pidstat 联合定位性能瓶颈](./vmstat与pidstat联合定位性能瓶颈.md)：从整机运行队列、CPU、内存和 I/O 关联到具体进程。

## 本目录文章索引（15 篇）

- [LinuxCPU频率温度与降频排查](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/LinuxCPU%E9%A2%91%E7%8E%87%E6%B8%A9%E5%BA%A6%E4%B8%8E%E9%99%8D%E9%A2%91%E6%8E%92%E6%9F%A5.md)
- [LinuxLoadAverage与D状态进程排查](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/LinuxLoadAverage%E4%B8%8ED%E7%8A%B6%E6%80%81%E8%BF%9B%E7%A8%8B%E6%8E%92%E6%9F%A5.md)
- [Linux_CPU负载与使用率排障](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux_CPU%E8%B4%9F%E8%BD%BD%E4%B8%8E%E4%BD%BF%E7%94%A8%E7%8E%87%E6%8E%92%E9%9A%9C.md)
- [Linux上下文切换与运行队列分析](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E4%B8%8A%E4%B8%8B%E6%96%87%E5%88%87%E6%8D%A2%E4%B8%8E%E8%BF%90%E8%A1%8C%E9%98%9F%E5%88%97%E5%88%86%E6%9E%90.md)
- [Linux内存与OOM故障排查](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E5%86%85%E5%AD%98%E4%B8%8EOOM%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5.md)
- [Linux内存泄漏趋势与RSS排查](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E5%86%85%E5%AD%98%E6%B3%84%E6%BC%8F%E8%B6%8B%E5%8A%BF%E4%B8%8ERSS%E6%8E%92%E6%9F%A5.md)
- [Linux内核OOM与内存回收机制](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E5%86%85%E6%A0%B8OOM%E4%B8%8E%E5%86%85%E5%AD%98%E5%9B%9E%E6%94%B6%E6%9C%BA%E5%88%B6.md)
- [Linux性能排障案例](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C%E6%A1%88%E4%BE%8B.md)
- [Linux磁盘IO延迟与队列深度分析](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E7%A3%81%E7%9B%98IO%E5%BB%B6%E8%BF%9F%E4%B8%8E%E9%98%9F%E5%88%97%E6%B7%B1%E5%BA%A6%E5%88%86%E6%9E%90.md)
- [Linux磁盘IO排障实战](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E7%A3%81%E7%9B%98IO%E6%8E%92%E9%9A%9C%E5%AE%9E%E6%88%98.md)
- [Linux磁盘IO队列与延迟分析](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E7%A3%81%E7%9B%98IO%E9%98%9F%E5%88%97%E4%B8%8E%E5%BB%B6%E8%BF%9F%E5%88%86%E6%9E%90.md)
- [Linux磁盘空间与inode故障排查](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E7%A3%81%E7%9B%98%E7%A9%BA%E9%97%B4%E4%B8%8Einode%E6%95%85%E9%9A%9C%E6%8E%92%E6%9F%A5.md)
- [Linux网络软中断与CPU热点定位](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E7%BD%91%E7%BB%9C%E8%BD%AF%E4%B8%AD%E6%96%AD%E4%B8%8ECPU%E7%83%AD%E7%82%B9%E5%AE%9A%E4%BD%8D.md)
- [Linux进程资源限制与ulimit排障](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/Linux%E8%BF%9B%E7%A8%8B%E8%B5%84%E6%BA%90%E9%99%90%E5%88%B6%E4%B8%8Eulimit%E6%8E%92%E9%9A%9C.md)
- [vmstat与pidstat联合定位性能瓶颈](Linux%E6%80%A7%E8%83%BD%E6%8E%92%E9%9A%9C/vmstat%E4%B8%8Epidstat%E8%81%94%E5%90%88%E5%AE%9A%E4%BD%8D%E6%80%A7%E8%83%BD%E7%93%B6%E9%A2%88.md)
