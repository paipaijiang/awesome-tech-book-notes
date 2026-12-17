#!/usr/bin/env python3
"""统计单个日志文件中的常见问题关键字；只读，不修改日志。"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_KEYWORDS = {
    "ERROR": r"\bERROR\b",
    "WARN": r"\bWARN(?:ING)?\b",
    "TIMEOUT": r"\btimeout\b",
    "FAILED": r"\bfailed\b",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="统计指定日志文件中的关键字数量（不递归扫描目录）"
    )
    parser.add_argument("logfile", type=Path, help="要分析的日志文件路径")
    parser.add_argument(
        "--keyword",
        action="append",
        default=[],
        help="额外统计的字面关键字，可重复指定",
    )
    parser.add_argument(
        "--ignore-case",
        action="store_true",
        help="忽略大小写，默认区分大小写",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出统计结果",
    )
    return parser.parse_args()


def count_keywords(path: Path, keywords: dict[str, str], ignore_case: bool) -> dict:
    flags = re.IGNORECASE if ignore_case else 0
    patterns = {
        name: re.compile(pattern, flags)
        for name, pattern in keywords.items()
    }
    counts = {name: 0 for name in patterns}
    total_lines = 0

    # 逐行读取，避免一次性把大日志文件全部加载到内存。
    with path.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            total_lines += 1
            for name, pattern in patterns.items():
                counts[name] += len(pattern.findall(line))

    return {
        "file": str(path),
        "total_lines": total_lines,
        "counts": counts,
    }


def main() -> int:
    args = parse_args()
    path = args.logfile.expanduser()

    if not path.exists():
        print(f"ERROR：文件不存在：{path}", file=sys.stderr)
        return 2
    if not path.is_file():
        print(f"ERROR：指定路径不是普通文件：{path}", file=sys.stderr)
        return 2

    keywords = dict(DEFAULT_KEYWORDS)
    for index, keyword in enumerate(args.keyword, start=1):
        if not keyword:
            print("ERROR：关键字不能为空。", file=sys.stderr)
            return 2
        # 用户输入按字面文本匹配，避免被当作正则表达式执行。
        keywords[f"CUSTOM_{index}"] = re.escape(keyword)

    try:
        result = count_keywords(path, keywords, args.ignore_case)
    except OSError as exc:
        print(f"ERROR：读取文件失败：{exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"日志文件：{result['file']}")
        print(f"总行数：{result['total_lines']}")
        for name, count in result["counts"].items():
            print(f"{name:<12} {count}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
