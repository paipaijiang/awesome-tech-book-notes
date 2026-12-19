#!/usr/bin/env python3
"""Calculate SLO error-budget burn rate from observed request counts."""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class BurnRateResult:
    total_requests: int
    error_requests: int
    error_ratio: float
    slo_target: float
    allowed_error_ratio: float
    burn_rate: float
    window_hours: float
    period_days: float
    budget_consumption_pct: float


def _validate_counts(error_count: int, total_count: int) -> None:
    if total_count <= 0:
        raise ValueError("total_count must be greater than 0")
    if error_count < 0:
        raise ValueError("error_count must not be negative")
    if error_count > total_count:
        raise ValueError("error_count must not exceed total_count")


def calculate_burn_rate(
    error_count: int, total_count: int, slo_target: float
) -> tuple[float, float, float]:
    """Return (observed error ratio, allowed error ratio, burn rate)."""
    _validate_counts(error_count, total_count)
    if not 0 < slo_target < 1:
        raise ValueError("slo_target must be between 0 and 1, exclusive")

    error_ratio = error_count / total_count
    allowed_error_ratio = 1.0 - slo_target
    return error_ratio, allowed_error_ratio, error_ratio / allowed_error_ratio


def calculate_budget_consumption_pct(
    burn_rate: float, window_hours: float, period_days: float = 30
) -> float:
    """Estimate the fraction of the period's error budget spent in a window."""
    if not math.isfinite(burn_rate) or burn_rate < 0:
        raise ValueError("burn_rate must be finite and not negative")
    if not math.isfinite(window_hours) or window_hours <= 0:
        raise ValueError("window_hours must be finite and greater than 0")
    if not math.isfinite(period_days) or period_days <= 0:
        raise ValueError("period_days must be finite and greater than 0")
    period_hours = period_days * 24
    return burn_rate * window_hours / period_hours * 100


def calculate(
    error_count: int,
    total_count: int,
    slo_target: float,
    window_hours: float,
    period_days: float = 30,
) -> BurnRateResult:
    error_ratio, allowed_ratio, burn_rate = calculate_burn_rate(
        error_count, total_count, slo_target
    )
    consumption = calculate_budget_consumption_pct(
        burn_rate, window_hours, period_days
    )
    return BurnRateResult(
        total_requests=total_count,
        error_requests=error_count,
        error_ratio=error_ratio,
        slo_target=slo_target,
        allowed_error_ratio=allowed_ratio,
        burn_rate=burn_rate,
        window_hours=window_hours,
        period_days=period_days,
        budget_consumption_pct=consumption,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Calculate SLO error-budget burn rate from request counts."
    )
    parser.add_argument("--total", type=int, required=True, help="Total requests")
    parser.add_argument("--errors", type=int, required=True, help="Failed requests")
    parser.add_argument(
        "--slo", type=float, required=True,
        help="SLO target as a ratio, for example 0.999 for 99.9%%",
    )
    parser.add_argument(
        "--window-hours", type=float, required=True,
        help="Observation window length in hours",
    )
    parser.add_argument(
        "--period-days", type=float, default=30,
        help="SLO measurement period in days (default: 30)",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = calculate(
            error_count=args.errors,
            total_count=args.total,
            slo_target=args.slo,
            window_hours=args.window_hours,
            period_days=args.period_days,
        )
    except ValueError as exc:
        print(f"参数错误: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
    else:
        print(f"请求总数: {result.total_requests:,}")
        print(f"失败请求: {result.error_requests:,}")
        print(f"实际错误率: {result.error_ratio:.4%}")
        print(f"SLO 目标: {result.slo_target:.4%}")
        print(f"允许错误率: {result.allowed_error_ratio:.4%}")
        print(f"错误预算燃烧率: {result.burn_rate:.2f}x")
        print(
            f"本窗口消耗周期错误预算: "
            f"{result.budget_consumption_pct:.2f}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
