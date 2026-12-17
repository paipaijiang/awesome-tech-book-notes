#!/usr/bin/env python3
"""流式统计 Java 应用日志中的错误级别和异常类型。"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

LEVEL_RE = re.compile(r"\b(ERROR|WARN|WARNING|FATAL)\b", re.IGNORECASE)
EXCEPTION_RE = re.compile(r"\b([A-Za-z_$][\w$]*(?:Exception|Error))\b")


def analyze(path: Path) -> tuple[Counter, Counter, int]:
    levels: Counter = Counter()
    exceptions: Counter = Counter()
    lines = 0

    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            lines += 1
            for level in LEVEL_RE.findall(line):
                normalized = "WARN" if level.upper() == "WARNING" else level.upper()
                levels[normalized] += 1
            for name in EXCEPTION_RE.findall(line):
                exceptions[name] += 1

    return levels, exceptions, lines


def main() -> int:
    parser = argparse.ArgumentParser(description="统计 Java 日志级别和异常类型")
    parser.add_argument("logfile", type=Path, help="日志文件路径")
    parser.add_argument("--top", type=int, default=10, help="展示前 N 个异常类型")
    args = parser.parse_args()

    if args.top < 1:
        parser.error("--top 必须大于 0")
    if not args.logfile.is_file():
        parser.error(f"文件不存在或不是普通文件：{args.logfile}")

    levels, exceptions, total = analyze(args.logfile)
    print(f"文件：{args.logfile}")
    print(f"总行数：{total}")
    print("\n日志级别统计：")
    for name in ("FATAL", "ERROR", "WARN"):
        print(f"  {name}: {levels[name]}")

    print(f"\n异常类型 Top {args.top}：")
    if not exceptions:
        print("  未识别到常见 Exception/Error 类名")
    else:
        for name, count in exceptions.most_common(args.top):
            print(f"  {name}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
