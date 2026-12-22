#!/usr/bin/env python3
"""Estimate metric and label cardinality from a Prometheus text snapshot.

This is a small diagnostic parser for the common Prometheus text exposition
format, not a complete Prometheus/OpenMetrics parser. It never contacts a server.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import TextIO

METRIC = r"[a-zA-Z_:][a-zA-Z0-9_:]*"
LABEL = r"[a-zA-Z_][a-zA-Z0-9_]*"
NUMBER = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[+-]?(?:Inf|NaN)"
SAMPLE_RE = re.compile(
    rf"^\s*({METRIC})(?:\{{(.*)\}})?\s+({NUMBER})(?:\s+({NUMBER}))?\s*$"
)
LABEL_RE = re.compile(rf'\s*({LABEL})\s*=\s*"((?:\\.|[^"\\])*)"\s*(?:,|$)')


class ParseError(ValueError):
    """A sample line cannot be parsed using the supported syntax."""


def decode_label_value(raw: str, line_number: int) -> str:
    result: list[str] = []
    i = 0
    while i < len(raw):
        if raw[i] != "\\":
            result.append(raw[i])
            i += 1
            continue
        i += 1
        if i >= len(raw):
            raise ParseError(f"line {line_number}: unfinished label escape")
        escaped = raw[i]
        mapping = {"\\": "\\", '"': '"', "n": "\n"}
        if escaped not in mapping:
            raise ParseError(f"line {line_number}: unsupported label escape \\{escaped}")
        result.append(mapping[escaped])
        i += 1
    return "".join(result)


def parse_labels(raw: str | None, line_number: int) -> dict[str, str]:
    if raw is None or not raw.strip():
        return {}
    labels: dict[str, str] = {}
    position = 0
    while position < len(raw):
        if raw[position:].strip() == "":
            break
        match = LABEL_RE.match(raw, position)
        if not match:
            raise ParseError(f"line {line_number}: malformed label set near {raw[position:]!r}")
        name, encoded_value = match.groups()
        if match.group(0).rstrip().endswith(",") and raw[match.end():].strip() == "":
            raise ParseError(f"line {line_number}: trailing comma in label set")
        if name in labels:
            raise ParseError(f"line {line_number}: duplicate label {name!r}")
        labels[name] = decode_label_value(encoded_value, line_number)
        position = match.end()
    return labels


def analyze(stream: TextIO) -> dict:
    metric_series: dict[str, set[tuple[tuple[str, str], ...]]] = defaultdict(set)
    label_values: dict[str, set[str]] = defaultdict(set)
    metric_label_values: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: defaultdict(set)
    )
    sample_lines = 0
    comment_lines = 0

    for line_number, line in enumerate(stream, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            comment_lines += 1
            continue
        match = SAMPLE_RE.match(line.rstrip("\r\n"))
        if not match:
            raise ParseError(f"line {line_number}: unsupported or malformed sample")
        metric_name, raw_labels, _value, _timestamp = match.groups()
        labels = parse_labels(raw_labels, line_number)
        metric_series[metric_name].add(tuple(sorted(labels.items())))
        for label_name, label_value in labels.items():
            label_values[label_name].add(label_value)
            metric_label_values[metric_name][label_name].add(label_value)
        sample_lines += 1

    metrics = [
        {"name": name, "series": len(series)}
        for name, series in sorted(
            metric_series.items(), key=lambda item: (-len(item[1]), item[0])
        )
    ]
    labels = [
        {"name": name, "values": len(values)}
        for name, values in sorted(
            label_values.items(), key=lambda item: (-len(item[1]), item[0])
        )
    ]
    per_metric_labels = [
        {
            "metric": metric_name,
            "labels": [
                {"name": label_name, "values": len(values)}
                for label_name, values in sorted(
                    label_map.items(), key=lambda item: (-len(item[1]), item[0])
                )
            ],
        }
        for metric_name, label_map in sorted(metric_label_values.items())
    ]
    return {
        "sample_lines": sample_lines,
        "metric_count": len(metric_series),
        "unique_series": sum(len(series) for series in metric_series.values()),
        "label_count": len(label_values),
        "comment_lines": comment_lines,
        "metrics": metrics,
        "labels": labels,
        "metric_labels": per_metric_labels,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Estimate metric and label cardinality from a text snapshot."
    )
    parser.add_argument("file", nargs="?", help="exposition file; omit to read stdin")
    parser.add_argument("--top", type=int, default=20, help="rows per section (default: 20)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    if args.top < 1:
        print("error: --top must be >= 1", file=sys.stderr)
        return 2

    try:
        if args.file:
            with Path(args.file).open("r", encoding="utf-8") as stream:
                result = analyze(stream)
        else:
            result = analyze(sys.stdin)
    except (OSError, UnicodeError, ParseError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result["metrics"] = result["metrics"][:args.top]
    result["labels"] = result["labels"][:args.top]
    result["metric_labels"] = [
        {"metric": item["metric"], "labels": item["labels"][:args.top]}
        for item in result["metric_labels"]
    ]
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"样本行数: {result['sample_lines']}")
        print(f"指标数量: {result['metric_count']}")
        print(f"唯一时间序列数: {result['unique_series']}")
        print(f"标签名称数: {result['label_count']}")
        print("\n高基数指标（按时间序列数）:")
        for item in result["metrics"]:
            print(f"  {item['name']}: {item['series']} 条")
        print("\n全局高基数标签（跨所有指标汇总）:")
        for item in result["labels"]:
            print(f"  {item['name']}: {item['values']} 个")
        print("\n指标内标签基数:")
        for metric in result["metric_labels"]:
            if metric["labels"]:
                details = ", ".join(
                    f"{label['name']}={label['values']}"
                    for label in metric["labels"]
                )
                print(f"  {metric['metric']}: {details}")
        print("\n注意：这是单份文本快照估算，不等于 TSDB 实际活动序列数。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
