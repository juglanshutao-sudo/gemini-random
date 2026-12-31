"""Single-threaded reproducible benchmark for Sorted-Array Search algorithms."""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import gc
import json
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
    binary_search,
    exponential_search,
    interpolation_search,
    jump_search,
)

PALETTE = {
    "Binary Search": ("#0072B2", "o", "-"),
    "Interpolation Search": ("#E69F00", "s", "--"),
    "Exponential (Galloping)": ("#009E73", "^", "-."),
    "Jump Search (sqrt n)": ("#CC79A7", "D", ":"),
}


def _gen_workload(n: int, regime: str, seed: int) -> tuple[list[int], list[int]]:
    rng = random.Random(seed)
    if regime == "uniform":
        arr = [i * 3 + rng.randint(0, 2) for i in range(n)]
        queries = [arr[rng.randrange(n)] for _ in range(256)]
    elif regime == "quadratic_skew":
        arr = [i * i for i in range(n)]
        queries = [arr[rng.randrange(n)] for _ in range(256)]
    else:
        # Front-loaded queries (first 1% of array)
        arr = [i * 3 for i in range(n)]
        front = max(4, n // 100)
        queries = [arr[rng.randrange(front)] for _ in range(256)]
    return arr, queries


def _time_batch(fn, arr: list[int], queries: list[int], repeats: int = 9, target_ms: float = 2.0) -> dict:
    iters = 1
    while True:
        t0 = time.perf_counter()
        for _ in range(iters):
            for q in queries:
                fn(arr, q)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if dt_ms >= target_ms or iters >= 256:
            break
        iters *= 2

    samples_us = []
    total = iters * len(queries)
    for _ in range(repeats):
        gc.collect()
        was_enabled = gc.isenabled()
        gc.disable()
        try:
            t0 = time.perf_counter()
            for _ in range(iters):
                for q in queries:
                    fn(arr, q)
            elapsed_us = (time.perf_counter() - t0) * 1e6 / total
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
    sizes = [1000, 4000, 16000, 64000, 160000]
    algos = [
        ("Binary Search", binary_search),
        ("Interpolation Search", interpolation_search),
        ("Exponential (Galloping)", exponential_search),
        ("Jump Search (sqrt n)", jump_search),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "single_threaded": True,
            "repeats": 9,
            "sizes": sizes,
        },
        "regimes": {},
    }

    for regime in ("uniform", "quadratic_skew", "front_loaded"):
        reg_data = {name: [] for name, _ in algos}
        for n in sizes:
            arr, queries = _gen_workload(n, regime, seed=4403 + n)
            for q in queries[:16]:
                idx_b = binary_search(arr, q)
                assert arr[idx_b] == q
                assert arr[interpolation_search(arr, q)] == q
                assert arr[exponential_search(arr, q)] == q
                assert arr[jump_search(arr, q)] == q
            for name, fn in algos:
                stats = _time_batch(fn, arr, queries)
                stats["n"] = n
                reg_data[name].append(stats)
        results["regimes"][regime] = reg_data

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "assets").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    _plot(results, root / "assets" / "benchmark.png")
    return results


def _plot(results: dict, out_path: Path) -> None:
    sizes = results["meta"]["sizes"]
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.9), dpi=160)
    titles = [
        ("uniform", "Uniformly Spaced Keys"),
        ("quadratic_skew", r"Quadratic-Skewed Keys ($i^2$)"),
        ("front_loaded", "Front-Loaded Queries (Top 1%)"),
    ]
    for ax, (reg_key, title) in zip(axes, titles):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls) in PALETTE.items():
            rows = reg[name]
            med = [r["median_us"] for r in rows]
            p25 = [r["p25_us"] for r in rows]
            p75 = [r["p75_us"] for r in rows]
            ax.plot(sizes, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(sizes, p25, p75, color=color, alpha=0.14)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels([f"{s // 1000}k" for s in sizes], fontsize=9)
        ax.set_xlabel("Array Size (n)", fontsize=10)
        ax.set_ylabel(r"Median Time per Query ($\mu$s, log)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.5)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.99), fontsize=9.5)
    fig.suptitle("Sorted-Array Search Scaling Across Key & Query Distributions (Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.05)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("uniform", "quadratic_skew", "front_loaded"):
        print(f"=== {reg} (n=160000) ===")
        for name, rows in res["regimes"][reg].items():
            r = rows[-1]
            print(f"  {name:24s}: {r['median_us']:8.3f} us")
