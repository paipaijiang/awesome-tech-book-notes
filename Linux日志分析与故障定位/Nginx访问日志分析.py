#!/usr/bin/env python3
"""分析常见 Nginx combined 格式访问日志。"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

# 示例：127.0.0.1 - - [时间] "GET /path HTTP/1.1" 200 123
LOG_RE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[[^]]+\] '
    r'"(?P<request>[^"]*)" (?P<status>\d{3}) (?P<size>\S+)'
)


def analyze(path: Path) -> tuple[int, int, Counter, Counter, int]:
    total = matched = invalid = 0
    statuses: Counter = Counter()
    paths: Counter = Counter()

    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            total += 1
            match = LOG_RE.match(line)
            if not match:
                invalid += 1
                continue
            matched += 1
            statuses[match.group("status")] += 1
            request = match.group("request").split()
            if len(request) >= 2:
                paths[request[1].split("?", 1)[0]] += 1

    return total, matched, statuses, paths, invalid


def main() -> int:
    parser = argparse.ArgumentParser(description="统计 Nginx combined 访问日志")
    parser.add_argument("logfile", type=Path)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()

    if args.top < 1:
        parser.error("--top 必须大于 0")
    if not args.logfile.is_file():
        parser.error(f"文件不存在或不是普通文件：{args.logfile}")

    total, matched, statuses, paths, invalid = analyze(args.logfile)
    print(f"总行数：{total}；成功解析：{matched}；未匹配：{invalid}")
    print("\nHTTP 状态码：")
    for code, count in sorted(statuses.items()):
        print(f"  {code}: {count}")
    print("\n请求路径 Top：")
    for path, count in paths.most_common(args.top):
        print(f"  {path}: {count}")
    print(f"\n5xx 数量：{sum(count for code, count in statuses.items() if code.startswith('5'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
