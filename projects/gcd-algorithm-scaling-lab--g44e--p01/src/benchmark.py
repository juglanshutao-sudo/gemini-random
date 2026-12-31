"""V2 single-threaded reproducible benchmark for GCD algorithms using CPU process_time."""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import gc
import json
import math
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.algorithms import (
    extended_gcd,
    gcd_binary_stein,
    gcd_euclidean,
    gcd_extended_only,
    gcd_lehmer,
)

PALETTE = {
    "Euclidean Modulo": ("#0072B2", "o", "-", 4),
    "Binary GCD (Stein)": ("#E69F00", "s", "--", 5),
    "Lehmer Big-Int GCD": ("#009E73", "^", "-.", 6),
    "Extended Euclidean": ("#CC79A7", "D", ":", 3),
}


def _gen_pairs(bits: int, count: int, seed: int, regime: str) -> list[tuple[int, int]]:
    rng = random.Random(seed)
    pairs = []
    if regime == "random":
        lo = 1 << (bits - 1)
        hi = (1 << bits) - 1
        for _ in range(count):
            pairs.append((rng.randint(lo, hi), rng.randint(lo, hi)))
    else:
        f0, f1 = 1, 1
        while f1.bit_length() < bits:
            f0, f1 = f1, f0 + f1
        for k in range(count):
            scale = 1 + (k % 7)
            pairs.append((f1 * scale + k, f0 * scale + k))
    return pairs


def _time_batch(fn, pairs: list[tuple[int, int]], repeats: int = 11, target_ms: float = 15.0) -> dict:
    # Explicit warmup
    sink = 0
    for a, b in pairs[:4]:
        sink ^= fn(a, b)

    # Calibrate iters using median of 3 GC-disabled CPU-time probes
    iters = 1
    while iters < 2048:
        probes = []
        for _ in range(3):
            gc.collect()
            was_en = gc.isenabled()
            gc.disable()
            try:
                t0 = time.process_time()
                for _ in range(iters):
                    for a, b in pairs:
                        sink ^= fn(a, b)
                probes.append((time.process_time() - t0) * 1000.0)
            finally:
                if was_en:
                    gc.enable()
        if statistics.median(probes) >= target_ms:
            break
        iters *= 2

    samples_us = []
    total_calls = iters * len(pairs)
    for _ in range(repeats):
        gc.collect()
        was_en = gc.isenabled()
        gc.disable()
        try:
            t0 = time.process_time()
            for _ in range(iters):
                for a, b in pairs:
                    sink ^= fn(a, b)
            elapsed_us = (time.process_time() - t0) * 1e6 / total_calls
        finally:
            if was_en:
                gc.enable()
        samples_us.append(elapsed_us)

    samples_us.sort()
    p25 = float(np.percentile(samples_us, 25))
    p50 = float(statistics.median(samples_us))
    p75 = float(np.percentile(samples_us, 75))
    return {
        "median_us": round(p50, 4),
        "p25_us": round(p25, 4),
        "p75_us": round(p75, 4),
        "iqr_us": round(p75 - p25, 4),
        "min_us": round(samples_us[0], 4),
        "max_us": round(samples_us[-1], 4),
        "iters": iters,
        "checksum_bit": sink & 1,
    }


def run_benchmark() -> dict:
    bit_sizes = [32, 64, 128, 256, 512, 1024, 2048, 4096]
    algos = [
        ("Euclidean Modulo", gcd_euclidean),
        ("Binary GCD (Stein)", gcd_binary_stein),
        ("Lehmer Big-Int GCD", gcd_lehmer),
        ("Extended Euclidean", gcd_extended_only),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "clock": "time.process_time",
            "clock_resolution_s": time.get_clock_info("process_time").resolution,
            "single_threaded": True,
            "repeats": 11,
            "target_ms": 15.0,
            "bit_sizes": bit_sizes,
        },
        "regimes": {},
    }

    for regime in ("random", "fibonacci_worst"):
        regime_data = {name: [] for name, _ in algos}
        for b in bit_sizes:
            pairs = _gen_pairs(b, count=24 if b <= 1024 else 12, seed=4401 + b, regime=regime)
            for a, c in pairs[:4]:
                ref = math.gcd(a, c)
                g, x, y = extended_gcd(a, c)
                assert g == ref and a * x + c * y == g
                assert gcd_euclidean(a, c) == ref
                assert gcd_binary_stein(a, c) == ref
                assert gcd_lehmer(a, c) == ref
            for name, fn in algos:
                stats = _time_batch(fn, pairs)
                stats["bits"] = b
                regime_data[name].append(stats)
        results["regimes"][regime] = regime_data

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "assets").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    _plot(results, root / "assets" / "benchmark.png")
    return results


def _plot(results: dict, out_path: Path) -> None:
    bits = results["meta"]["bit_sizes"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.0), dpi=160, sharey=True)
    titles = [
        ("random", "Uniform Random Big-Int Pairs"),
        ("fibonacci_worst", "Worst-Case Fibonacci-Like Pairs"),
    ]
    for idx, (ax, (reg_key, title)) in enumerate(zip(axes, titles)):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls, zo) in PALETTE.items():
            rows = reg[name]
            med = [r["median_us"] for r in rows]
            p25 = [r["p25_us"] for r in rows]
            p75 = [r["p75_us"] for r in rows]
            ax.plot(bits, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, zorder=zo,
                    markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(bits, p25, p75, color=color, alpha=0.14, zorder=zo - 2)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(bits)
        ax.set_xticklabels([str(b) for b in bits], fontsize=9)
        ax.set_xlabel("Operand Bit Length (bits)", fontsize=10)
        if idx == 0:
            ax.set_ylabel(r"Median CPU Time per GCD ($\mu$s, log scale)", fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.55)
        ax.grid(True, which="minor", linestyle=":", alpha=0.22)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.955), fontsize=9.5)
    fig.suptitle("Pure-Python GCD Algorithm Scaling (CPU Time Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("random", "fibonacci_worst"):
        print(f"=== {reg} (4096-bit) ===")
        for name, rows in res["regimes"][reg].items():
            r = rows[-1]
            print(f"  {name:22s}: {r['median_us']:8.2f} us (IQR {r['iqr_us']:.2f})")
