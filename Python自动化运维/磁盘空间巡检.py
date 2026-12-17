#!/usr/bin/env python3
"""跨平台磁盘空间巡检工具。

只读取磁盘容量信息，不会删除文件或修改系统配置。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path
from typing import Any


def check_path(path: str, threshold: float = 85.0) -> dict[str, Any]:
    """检查指定路径所在文件系统的使用率。"""
    target = Path(path).expanduser()

    if not target.exists():
        raise FileNotFoundError(f"路径不存在：{target}")
    if not target.is_dir():
        raise NotADirectoryError(f"路径不是目录：{target}")
    if not 0 < threshold <= 100:
        raise ValueError("阈值必须大于 0 且不超过 100")

    usage = shutil.disk_usage(target)
    used_percent = (usage.used / usage.total * 100) if usage.total else 0.0

    return {
        "path": str(target.resolve()),
        "total_gb": round(usage.total / (1024 ** 3), 2),
        "used_gb": round(usage.used / (1024 ** 3), 2),
        "free_gb": round(usage.free / (1024 ** 3), 2),
        "used_percent": round(used_percent, 2),
        "threshold_percent": threshold,
        "status": "WARNING" if used_percent >= threshold else "OK",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="检查一个或多个目录所在文件系统的磁盘使用率。"
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="要检查的目录；不填写时默认检查当前目录。",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=85.0,
        help="使用率告警阈值，默认 85。",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not 0 < args.threshold <= 100:
        print("参数错误：阈值必须大于 0 且不超过 100", file=sys.stderr)
        return 2

    paths = args.paths or ["."]
    results = []
    has_warning = False
    has_error = False

    for path in paths:
        try:
            result = check_path(path, args.threshold)
            results.append(result)
            has_warning = has_warning or result["status"] == "WARNING"
        except (OSError, ValueError) as exc:
            results.append({"path": path, "status": "ERROR", "error": str(exc)})
            has_error = True

    print(json.dumps(results, ensure_ascii=False, indent=2))

    if has_error:
        return 2
    if has_warning:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
