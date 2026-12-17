#!/usr/bin/env python3
"""通过 TCP connect 检查指定主机端口，输出连接耗时。"""

from __future__ import annotations

import argparse
import socket
import time


def check(host: str, port: int, timeout: float) -> tuple[bool, float, str]:
    started = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            elapsed = (time.perf_counter() - started) * 1000
            return True, elapsed, "TCP 连接成功"
    except (socket.timeout, TimeoutError):
        elapsed = (time.perf_counter() - started) * 1000
        return False, elapsed, "连接超时"
    except OSError as exc:
        elapsed = (time.perf_counter() - started) * 1000
        return False, elapsed, f"{type(exc).__name__}: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="TCP 端口连通性检查")
    parser.add_argument("host", help="目标主机名或 IP")
    parser.add_argument("port", type=int, help="目标 TCP 端口")
    parser.add_argument("--timeout", type=float, default=3.0, help="单次超时秒数")
    parser.add_argument("--count", type=int, default=1, help="检查次数")
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("端口范围必须为 1-65535")
    if args.timeout <= 0 or args.count < 1:
        parser.error("--timeout 必须大于 0，--count 必须大于等于 1")

    failures = 0
    for index in range(1, args.count + 1):
        ok, elapsed, message = check(args.host, args.port, args.timeout)
        print(f"[{index}/{args.count}] {args.host}:{args.port} "
              f"{'OK' if ok else 'FAIL'} {elapsed:.2f} ms - {message}")
        failures += not ok

    print(f"\n成功：{args.count - failures}，失败：{failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
