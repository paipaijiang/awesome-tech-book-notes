#!/usr/bin/env python3
"""Small, reproducible PyTorch compute and memory-throughput benchmark.

This is a learning tool, not a substitute for a production inference benchmark.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time

try:
    import torch
except ImportError as exc:
    raise SystemExit(
        "PyTorch is not installed. Install a build matching your CPU/CUDA/ROCm environment."
    ) from exc


def synchronize(device: torch.device) -> None:
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def measure(fn, device: torch.device, warmup: int, repeats: int) -> list[float]:
    for _ in range(warmup):
        fn()
    synchronize(device)

    samples_ms = []
    for _ in range(repeats):
        if device.type == "cuda":
            start = torch.cuda.Event(enable_timing=True)
            end = torch.cuda.Event(enable_timing=True)
            start.record()
            fn()
            end.record()
            end.synchronize()
            samples_ms.append(start.elapsed_time(end))
        else:
            start_time = time.perf_counter()
            fn()
            samples_ms.append((time.perf_counter() - start_time) * 1000)
    return samples_ms


def median_ms(samples: list[float]) -> float:
    return statistics.median(samples)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--size", type=int, default=1024, help="Square matrix dimension")
    parser.add_argument(
        "--elements", type=int, default=4_194_304,
        help="Number of elements in each memory-test tensor",
    )
    parser.add_argument("--dtype", choices=("float32", "float16", "bfloat16"), default="float32")
    parser.add_argument("--warmup", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=15)
    args = parser.parse_args()

    if args.size <= 0 or args.elements <= 0 or args.warmup < 0 or args.repeats <= 0:
        parser.error("size/elements/repeats must be positive and warmup must be non-negative")

    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA was requested but torch.cuda.is_available() is false.")
    if args.device == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(args.device)

    dtype = getattr(torch, args.dtype)
    if args.dtype != "float32" and device.type == "cpu":
        print("Note: CPU support/performance for this dtype depends on the PyTorch build and CPU.")

    print(f"PyTorch: {torch.__version__}")
    print(f"Device: {device}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(device)}")
        print(f"CUDA runtime reported by PyTorch: {torch.version.cuda}")
    print(f"Dtype: {args.dtype}; warmup={args.warmup}; repeats={args.repeats}")

    # Matrix multiplication: 2*N^3 floating-point operations (approximately).
    n = args.size
    a = torch.randn((n, n), device=device, dtype=dtype)
    b = torch.randn((n, n), device=device, dtype=dtype)

    def matmul() -> None:
        torch.mm(a, b)

    mm_samples = measure(matmul, device, args.warmup, args.repeats)
    mm_ms = median_ms(mm_samples)
    tflops = (2 * (n ** 3)) / (mm_ms / 1000) / 1e12
    print("\n[Matrix multiplication]")
    print(f"Shape: {n} x {n} multiplied by {n} x {n}")
    print(f"Median latency: {mm_ms:.3f} ms")
    print(f"Estimated throughput: {tflops:.4f} TFLOP/s")
    print("Note: reported FLOP/s uses the conventional 2*N^3 estimate; actual kernel behavior may differ.")

    # Elementwise add reads A and B and writes C: approximately 3*bytes per element.
    count = args.elements
    x = torch.randn(count, device=device, dtype=dtype)
    y = torch.randn(count, device=device, dtype=dtype)
    out = torch.empty_like(x)

    def memory_add() -> None:
        torch.add(x, y, out=out)

    mem_samples = measure(memory_add, device, args.warmup, args.repeats)
    mem_ms = median_ms(mem_samples)
    bytes_moved = count * x.element_size() * 3
    bandwidth_gbs = bytes_moved / (mem_ms / 1000) / 1e9
    print("\n[Elementwise memory-throughput estimate]")
    print(f"Elements per tensor: {count:,}")
    print(f"Approximate traffic: {bytes_moved / 1e9:.3f} GB (2 reads + 1 write)")
    print(f"Median latency: {mem_ms:.3f} ms")
    print(f"Estimated effective bandwidth: {bandwidth_gbs:.2f} GB/s")
    print("This is an estimate for this kernel and tensor size, not a guaranteed peak HBM bandwidth.")

    if device.type == "cuda":
        print("\nCUDA peak memory allocated: "
              f"{torch.cuda.max_memory_allocated(device) / (1024 ** 2):.1f} MiB")
    print("\nRaw summary:")
    print(json.dumps({
        "device": str(device),
        "dtype": args.dtype,
        "matrix_size": n,
        "matmul_median_ms": round(mm_ms, 4),
        "estimated_tflops": round(tflops, 6),
        "memory_elements": count,
        "memory_add_median_ms": round(mem_ms, 4),
        "estimated_effective_bandwidth_gbs": round(bandwidth_gbs, 4),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
