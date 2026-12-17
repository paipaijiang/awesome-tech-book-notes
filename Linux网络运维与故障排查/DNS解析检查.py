#!/usr/bin/env python3
"""使用系统解析器检查域名解析结果和耗时。"""

from __future__ import annotations

import argparse
import socket
import time


def main() -> int:
    parser = argparse.ArgumentParser(description="DNS 系统解析检查")
    parser.add_argument("hostname", help="需要解析的域名")
    parser.add_argument("--count", type=int, default=1, help="重复次数")
    args = parser.parse_args()

    if args.count < 1:
        parser.error("--count 必须大于等于 1")

    failures = 0
    for index in range(1, args.count + 1):
        started = time.perf_counter()
        try:
            results = socket.getaddrinfo(args.hostname, None, type=socket.SOCK_STREAM)
            elapsed = (time.perf_counter() - started) * 1000
            addresses = sorted({item[4][0] for item in results})
            print(f"[{index}/{args.count}] OK {args.hostname} {elapsed:.2f} ms")
            for address in addresses:
                print(f"  {address}")
        except socket.gaierror as exc:
            elapsed = (time.perf_counter() - started) * 1000
            failures += 1
            print(f"[{index}/{args.count}] FAIL {args.hostname} "
                  f"{elapsed:.2f} ms - {exc}")

    print(f"\n失败次数：{failures}/{args.count}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
