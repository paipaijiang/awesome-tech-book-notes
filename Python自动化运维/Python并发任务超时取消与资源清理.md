# Python 并发任务超时、取消与资源清理

## 超时不是自动终止
Future.result(timeout=...) 超时只表示调用方停止等待，不保证底层线程已停止。线程中的阻塞 I/O 必须设置自身超时；进程任务需设计可控终止方式。

## 设计原则
- 网络请求设置连接和读取超时。
- 任务执行有截止时间和取消标记。
- 使用 finally 关闭文件、连接和临时资源。
- 子任务失败时定义继续、取消或补偿策略。
- 不要无限创建线程或进程。

## 示例
```python
from concurrent.futures import ThreadPoolExecutor, TimeoutError

def run_one(fn, timeout):
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn)
        try:
            return future.result(timeout=timeout)
        except TimeoutError:
            future.cancel()
            raise
```
该示例不能强制停止已经运行的线程；生产实现应确保 fn 内部 I/O 有超时。

## 验收
覆盖任务超时、取消竞态、异常退出和资源关闭，确认没有后台任务无限运行。