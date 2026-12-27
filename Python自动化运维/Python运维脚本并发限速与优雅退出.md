# Python 运维脚本并发限速与优雅退出

## 为什么需要限速
并发巡检可以缩短总耗时，但无限并发会压垮目标服务、触发 API 限流或耗尽本机文件描述符。并发数、请求速率和超时应分别控制。

## 有界并发示例
```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def run_checks(targets, check, workers=8):
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(check, target): target for target in targets}
        for future in as_completed(futures):
            target = futures[future]
            try:
                results.append((target, future.result()))
            except Exception as exc:
                results.append((target, {"error": str(exc)}))
    return results
```
真实脚本还应在 check 内设置连接/读取超时，并根据目标系统承受能力配置 workers。

## 速率限制
并发限制不等于 QPS 限制。若 API 有明确配额，应使用令牌桶/漏桶或按 Retry-After 等待，避免突发请求超过配额。

## 优雅退出
捕获 SIGINT/SIGTERM 后停止提交新任务，等待正在执行的任务在超时范围内结束，保存已完成结果和未完成清单。不要在退出时丢弃唯一的执行记录。

## 验收
测试目标不可达、单任务超时、API 限流、部分任务失败和中途终止。确认脚本有明确退出码、日志和可恢复的任务清单。