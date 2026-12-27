# Linux 进程信号与优雅停止实践

## 常见信号
SIGTERM 请求进程正常退出；SIGINT 常由终端中断触发；SIGKILL 无法被捕获或忽略，应作为最后手段。SIGHUP 的行为取决于应用实现。

## 发送信号
```bash
kill -TERM <pid>
kill -0 <pid>
ps -o pid,ppid,stat,cmd -p <pid>
```
执行前确认 PID、进程归属和服务管理方式。

## 优雅停止流程
1. 停止接收新请求或新任务。
2. 等待在途请求完成。
3. 刷新缓冲区和持久化状态。
4. 释放连接、锁和临时资源。
5. 在截止时间前退出。

## systemd 配合
配置合理的 TimeoutStopSec、KillSignal 和必要的 ExecStop。服务应处理重复停止信号和超时场景。

## 验收
模拟正常停止、停止超时和进程异常，确认无任务静默丢失、数据写入完整且服务可重新启动。