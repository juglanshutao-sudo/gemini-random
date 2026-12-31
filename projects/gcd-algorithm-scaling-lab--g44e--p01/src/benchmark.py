"""Single-threaded reproducible benchmark for GCD algorithms across bit lengths."""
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
    "Euclidean Modulo": ("#0072B2", "o", "-"),
    "Binary GCD (Stein)": ("#E69F00", "s", "--"),
    "Lehmer Big-Int GCD": ("#009E73", "^", "-."),
    "Extended Euclidean": ("#CC79A7", "D", ":"),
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
        # Worst-case Fibonacci-like pairs near target bit length
        f0, f1 = 1, 1
        while f1.bit_length() < bits:
            f0, f1 = f1, f0 + f1
        for k in range(count):
            scale = 1 + (k % 7)
            pairs.append((f1 * scale + k, f0 * scale + k))
    return pairs


def _time_batch(fn, pairs: list[tuple[int, int]], repeats: int = 9, target_ms: float = 2.0) -> dict:
    # Adaptive inner loop so each repeat takes >= target_ms
    iters = 1
    while True:
        t0 = time.perf_counter()
        for _ in range(iters):
            for a, b in pairs:
                fn(a, b)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if dt_ms >= target_ms or iters >= 512:
            break
        iters *= 2

    samples_us = []
    total_calls = iters * len(pairs)
    for _ in range(repeats):
        gc.collect()
        was_enabled = gc.isenabled()
        gc.disable()
        try:
            t0 = time.perf_counter()
            for _ in range(iters):
                for a, b in pairs:
                    fn(a, b)
            elapsed_us = (time.perf_counter() - t0) * 1e6 / total_calls
        finally:
            if was_enabled:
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
            "single_threaded": True,
            "repeats": 9,
            "bit_sizes": bit_sizes,
        },
        "regimes": {},
    }

    for regime in ("random", "fibonacci_worst"):
        regime_data = {name: [] for name, _ in algos}
        for b in bit_sizes:
            pairs = _gen_pairs(b, count=24 if b <= 1024 else 12, seed=4401 + b, regime=regime)
            # Cross-verify exact equality against math.gcd + Bezout identity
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
    data_dir = root / "data"
    assets_dir = root / "assets"
    data_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    with open(data_dir / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    _plot(results, assets_dir / "benchmark.png")
    return results


def _plot(results: dict, out_path: Path) -> None:
    bits = results["meta"]["bit_sizes"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=160, sharey=False)
    titles = [
        ("random", "Uniform Random Big-Int Pairs"),
        ("fibonacci_worst", "Worst-Case Fibonacci-Like Pairs"),
    ]
    for ax, (reg_key, title) in zip(axes, titles):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls) in PALETTE.items():
            rows = reg[name]
            med = [r["median_us"] for r in rows]
            p25 = [r["p25_us"] for r in rows]
            p75 = [r["p75_us"] for r in rows]
            ax.plot(bits, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(bits, p25, p75, color=color, alpha=0.14)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(bits)
        ax.set_xticklabels([str(b) for b in bits], fontsize=9)
        ax.set_xlabel("Operand Bit Length (bits)", fontsize=10)
        ax.set_ylabel(r"Median Time per GCD ($\mu$s, log scale)", fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.5)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.99), fontsize=9.5)
    fig.suptitle("Pure-Python GCD Algorithm Scaling (Median & IQR Shaded Bands)",
                 fontsize=13, fontweight="bold", y=1.05)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("random", "fibonacci_worst"):
        print(f"=== {reg} (4096-bit) ===")
        for name, rows in res["regimes"][reg].items():
            r = rows[-1]
            print(f"  {name:22s}: {r['median_us']:8.2f} us (IQR {r['iqr_us']:.2f})")
