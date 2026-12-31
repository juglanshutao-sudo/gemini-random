"""Single-threaded reproducible benchmark for Gap-Sequence & Elementary In-Place Sorts."""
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
    cocktail_shaker_sort,
    comb_sort,
    shell_sort_ciura,
    shell_sort_knuth,
)

PALETTE = {
    "Shell Sort (Ciura)": ("#0072B2", "o", "-"),
    "Shell Sort (Knuth)": ("#E69F00", "s", "--"),
    "Comb Sort (1.3x)": ("#009E73", "^", "-."),
    "Cocktail Shaker Sort": ("#CC79A7", "D", ":"),
}


def _gen_array(n: int, regime: str, seed: int) -> list[int]:
    rng = random.Random(seed)
    if regime == "random":
        return [rng.randrange(n * 10) for _ in range(n)]
    if regime == "nearly_sorted":
        arr = list(range(n))
        swaps = max(1, n // 40)
        for _ in range(swaps):
            i = rng.randrange(n)
            j = min(n - 1, max(0, i + rng.randint(-5, 5)))
            arr[i], arr[j] = arr[j], arr[i]
        return arr
    return list(range(n, 0, -1))


def _time_batch(fn, arr: list[int], repeats: int = 7, target_ms: float = 2.0) -> dict:
    iters = 1
    while True:
        t0 = time.perf_counter()
        for _ in range(iters):
            fn(arr)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        if dt_ms >= target_ms or iters >= 64:
            break
        iters *= 2

    samples_ms = []
    for _ in range(repeats):
        gc.collect()
        was_enabled = gc.isenabled()
        gc.disable()
        try:
            t0 = time.perf_counter()
            for _ in range(iters):
                fn(arr)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0 / iters
        finally:
            if was_enabled:
                gc.enable()
        samples_ms.append(elapsed_ms)

    samples_ms.sort()
    p25 = float(np.percentile(samples_ms, 25))
    p50 = float(statistics.median(samples_ms))
    p75 = float(np.percentile(samples_ms, 75))
    return {
        "median_ms": round(p50, 4),
        "p25_ms": round(p25, 4),
        "p75_ms": round(p75, 4),
        "iqr_ms": round(p75 - p25, 4),
        "min_ms": round(samples_ms[0], 4),
        "max_ms": round(samples_ms[-1], 4),
        "iters": iters,
    }


def run_benchmark() -> dict:
    sizes = [250, 500, 1000, 2000, 4000, 8000]
    algos = [
        ("Shell Sort (Ciura)", shell_sort_ciura, 8000),
        ("Shell Sort (Knuth)", shell_sort_knuth, 8000),
        ("Comb Sort (1.3x)", comb_sort, 8000),
        ("Cocktail Shaker Sort", cocktail_shaker_sort, 2000),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "single_threaded": True,
            "repeats": 7,
            "sizes": sizes,
        },
        "regimes": {},
    }

    for regime in ("random", "nearly_sorted", "reversed"):
        reg_data = {name: [] for name, _, _ in algos}
        for n in sizes:
            arr = _gen_array(n, regime, seed=4404 + n)
            expected = sorted(arr)
            for name, fn, max_n in algos:
                if regime != "nearly_sorted" and n > max_n:
                    continue
                assert fn(arr) == expected, f"{name} failed on {regime} n={n}"
                stats = _time_batch(fn, arr)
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
        ("random", "Uniform Random Arrays"),
        ("nearly_sorted", "Nearly-Sorted (2.5% Local Swaps)"),
        ("reversed", "Strictly Reversed Arrays"),
    ]
    for ax, (reg_key, title) in zip(axes, titles):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls) in PALETTE.items():
            rows = reg[name]
            xs = [r["n"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            ax.plot(xs, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(xs, p25, p75, color=color, alpha=0.14)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels([str(s) for s in sizes], fontsize=8.5)
        ax.set_xlabel("Array Size (n)", fontsize=10)
        ax.set_ylabel("Median Sort Time (ms, log)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.5)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.99), fontsize=9.5)
    fig.suptitle("Gap-Sequence vs Elementary In-Place Sorting Scaling (Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.05)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("random", "nearly_sorted", "reversed"):
        print(f"=== {reg} ===")
        for name, rows in res["regimes"][reg].items():
            r = rows[-1]
            print(f"  {name:22s} (n={r['n']:4d}): {r['median_ms']:8.4f} ms")
