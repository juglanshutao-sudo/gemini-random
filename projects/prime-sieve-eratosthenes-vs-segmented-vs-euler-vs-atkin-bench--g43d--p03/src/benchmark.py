"""Single-threaded V2 benchmark for P03 Prime Sieves (with IQR bands & tracemalloc peak memory)."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import SIEVES
except ImportError:
    from algorithms import SIEVES

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

PALETTE = {
    "Eratosthenes (Odd)": "#0072B2",
    "Segmented Eratosthenes": "#E69F00",
    "Euler Linear Sieve": "#009E73",
    "Sieve of Atkin": "#CC79A7",
}
MARKERS = {
    "Eratosthenes (Odd)": "o",
    "Segmented Eratosthenes": "s",
    "Euler Linear Sieve": "^",
    "Sieve of Atkin": "D",
}


def time_sieve(fn, n: int, repeats: int = 7) -> Dict:
    # Measure peak working memory via tracemalloc (sieve buffer + prime list)
    gc.collect()
    tracemalloc.start()
    p0, ops0 = fn(n)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            p1, _ = fn(n)
            t1 = time.perf_counter()
            assert len(p1) == len(p0)
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    times.sort()
    q1 = times[len(times) // 4]
    q3 = times[(3 * len(times)) // 4]
    return {
        "prime_count": len(p0),
        "ops": ops0,
        "peak_kb": round(peak_bytes / 1024.0, 2),
        "median_ms": round(statistics.median(times), 4),
        "p25_ms": round(q1, 4),
        "p75_ms": round(q3, 4),
        "iqr_ms": round(q3 - q1, 4),
        "min_ms": round(times[0], 4),
        "max_ms": round(times[-1], 4),
    }


def run_benchmark() -> Dict:
    limits = [10_000, 30_000, 100_000, 300_000]
    rows = []
    for n in limits:
        row = {"n": n, "sieves": {}}
        ref_count = None
        for name, fn in SIEVES.items():
            res = time_sieve(fn, n, repeats=7)
            row["sieves"][name] = res
            if ref_count is None:
                ref_count = res["prime_count"]
            else:
                assert res["prime_count"] == ref_count
        rows.append(row)

    payload = {
        "benchmark": "P03 Prime Sieves (V2 Single-Threaded Pure Python + Memory)",
        "env": {"python": sys.version.split()[0], "platform": platform.platform()},
        "note": "Pure-Python working sets <=300k stay within L2 cache; Panel B measures tracemalloc peak KB.",
        "scaling": rows,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.3), dpi=150)

    ns = [r["n"] for r in payload["scaling"]]
    for name in SIEVES:
        ys = [r["sieves"][name]["median_ms"] for r in payload["scaling"]]
        lo = [r["sieves"][name]["p25_ms"] for r in payload["scaling"]]
        hi = [r["sieves"][name]["p75_ms"] for r in payload["scaling"]]
        ax1.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
        ax1.fill_between(ns, lo, hi, color=PALETTE[name], alpha=0.14)
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xticks(ns)
    ax1.set_xticklabels(["10k", "30k", "100k", "300k"])
    ax1.set_title(r"Panel A: Median Wall Time vs Limit $N$ (IQR Shaded)", fontsize=10.8, pad=10)
    ax1.set_xlabel(r"Upper bound $N$ (log scale)", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    for name in SIEVES:
        ys = [r["sieves"][name]["peak_kb"] for r in payload["scaling"]]
        ax2.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xticks(ns)
    ax2.set_xticklabels(["10k", "30k", "100k", "300k"])
    ax2.set_title(r"Panel B: Peak Traced Memory (KB) vs Limit $N$", fontsize=10.8, pad=10)
    ax2.set_xlabel(r"Upper bound $N$ (log scale)", fontsize=10)
    ax2.set_ylabel("Peak Memory (KB, log scale)", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Prime Sieve Benchmark: Pure-Python Runtime & Memory Scaling (V2)", fontsize=12.8, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.1)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
    print("P03 V2 benchmark complete.")
