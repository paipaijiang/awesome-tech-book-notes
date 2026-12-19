#!/usr/bin/env python3
"""从文本日志中提取关键字命中行，按时间窗口辅助故障复盘。"""

from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path

# 支持 YYYY-MM-DD HH:MM:SS，以及可选的 Z、+08:00 或 +0800 时区偏移。
TIME_RE = re.compile(
    r"(\d{4}[-/]\d{2}[-/]\d{2}[ T]\d{2}:\d{2}:\d{2}"
    r"(?:Z|[+-]\d{2}:?\d{2})?)"
)


def parse_time(line: str):
    match = TIME_RE.search(line)
    if not match:
        return None
    value = match.group(1).replace("/", "-").replace("T", " ")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="按时间范围提取日志关键字")
    parser.add_argument("logfile", type=Path)
    parser.add_argument("--keyword", action="append", required=True, help="可重复指定")
    parser.add_argument("--since", help="起始时间，例如 2026-12-17 10:00:00+08:00")
    parser.add_argument("--until", help="结束时间，例如 2026-12-17 10:30:00+08:00")
    args = parser.parse_args()

    if not args.logfile.is_file():
        parser.error(f"文件不存在或不是普通文件：{args.logfile}")

    def to_dt(value):
        if value is None:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            parser.error("时间格式必须为 YYYY-MM-DD HH:MM:SS，可选 Z 或 ±HH:MM 时区")

    since, until = to_dt(args.since), to_dt(args.until)
    if since and until and ((since.tzinfo is None) != (until.tzinfo is None)):
        parser.error("--since 和 --until 必须同时带时区或同时不带时区")
    if since and until and since > until:
        parser.error("--since 不能晚于 --until")

    keywords = [item.casefold() for item in args.keyword]
    count = 0
    with args.logfile.open("r", encoding="utf-8", errors="replace") as stream:
        for line_no, line in enumerate(stream, 1):
            if not any(word in line.casefold() for word in keywords):
                continue
            timestamp = parse_time(line)
            if since or until:
                if timestamp is None:
                    continue
                bounds = [bound for bound in (since, until) if bound is not None]
                if any((timestamp.tzinfo is None) != (bound.tzinfo is None) for bound in bounds):
                    parser.error(
                        "日志时间与 --since/--until 的时区格式不一致；"
                        "请统一使用带时区或不带时区的时间"
                    )
                if since and timestamp < since:
                    continue
                if until and timestamp > until:
                    continue
            print(f"{line_no}: {line.rstrip()}")
            count += 1

    print(f"\n命中 {count} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
