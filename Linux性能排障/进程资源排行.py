#!/usr/bin/env python3
"""通过 ps 获取 Linux 进程快照，按 CPU 或内存排序。"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="查看 Linux 进程 CPU/内存资源排行（只读快照）"
    )
    parser.add_argument(
        "--sort", choices=("cpu", "mem"), default="cpu",
        help="排序指标：cpu 或 mem，默认 cpu",
    )
    parser.add_argument(
        "--limit", type=int, default=10,
        help="显示前 N 个进程，范围 1-100，默认 10",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if not 1 <= args.limit <= 100:
        print("ERROR：--limit 必须在 1 到 100 之间。", file=sys.stderr)
        return 2

    ps = shutil.which("ps")
    if ps is None:
        print("ERROR：当前环境找不到 ps 命令。", file=sys.stderr)
        return 2

    command = [
        ps, "-eo", "pid,ppid,user,stat,pcpu,pmem,rss,comm",
        f"--sort=-{args.sort}",
    ]

    try:
        completed = subprocess.run(
            command, check=True, capture_output=True, text=True
        )
    except subprocess.CalledProcessError as exc:
        print(f"ERROR：ps 执行失败：{exc}", file=sys.stderr)
        if exc.stderr:
            print(exc.stderr, file=sys.stderr)
        return 2

    lines = completed.stdout.splitlines()
    if not lines:
        print("没有获取到进程信息。")
        return 1

    print(f"排序方式：{args.sort.upper()}；显示前 {args.limit} 个进程")
    print(lines[0])
    for line in lines[1 : args.limit + 1]:
        print(line)

    print("\n注意：这是 ps 执行时的瞬时快照；CPU 百分比可能受采样窗口和系统工具实现影响。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
