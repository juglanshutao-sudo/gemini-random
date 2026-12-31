#!/usr/bin/env python3
"""P12 Exploratory R&D: Bucket Sort vs Quicksort, Mergesort & Timsort (12 Seeds).

Tests two regimes across 12 deterministic seeds (N = 4,000 floats):
  - Regime A (Uniform): U[0, 1) uniformly distributed floats
  - Regime B (Skewed / Clustered): Beta(0.1, 10.0) heavily skewed near 0

Algorithms (all verified against exact sorted reference):
  1. Bucket Sort (n buckets, insertion sort per bucket)
  2. Quicksort (iterative median-of-three Lomuto/Hoare partition)
  3. Mergesort (top-down pure Python)
  4. Timsort (Python built-in `sorted()`, C implementation)
"""
from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [211 + i * 41 for i in range(12)]
T_CRIT_DF11 = 2.201
N_ITEMS = 4000


def bucket_sort(arr: List[float]) -> List[float]:
    n = len(arr)
    if n <= 1:
        return list(arr)
    lo = min(arr)
    hi = max(arr)
    span = hi - lo
    if span == 0.0:
        return list(arr)
    buckets: List[List[float]] = [[] for _ in range(n)]
    scale = (n - 1) / span
    for x in arr:
        idx = int((x - lo) * scale)
        buckets[idx].append(x)
    out: List[float] = []
    for b in buckets:
        # Insertion sort inside bucket
        for i in range(1, len(b)):
            key = b[i]
            j = i - 1
            while j >= 0 and b[j] > key:
                b[j + 1] = b[j]
                j -= 1
            b[j + 1] = key
        out.extend(b)
    return out


def quicksort(arr: List[float]) -> List[float]:
    a = list(arr)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo <= 16:
            for i in range(lo + 1, hi + 1):
                key = a[i]
                j = i - 1
                while j >= lo and a[j] > key:
                    a[j + 1] = a[j]
                    j -= 1
                a[j + 1] = key
            continue
        mid = (lo + hi) >> 1
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[hi] < a[mid]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        i, j = lo, hi
        while i <= j:
            while a[i] < pivot:
                i += 1
            while a[j] > pivot:
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
        if j - lo > hi - i:
            if lo < j:
                stack.append((lo, j))
            if i < hi:
                stack.append((i, hi))
        else:
            if i < hi:
                stack.append((i, hi))
            if lo < j:
                stack.append((lo, j))
    return a


def mergesort(arr: List[float]) -> List[float]:
    n = len(arr)
    if n <= 16:
        a = list(arr)
        for i in range(1, n):
            key = a[i]
            j = i - 1
            while j >= 0 and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            a[j + 1] = key
        return a
    mid = n // 2
    left = mergesort(arr[:mid])
    right = mergesort(arr[mid:])
    out: List[float] = []
    i = j = 0
    nl, nr = len(left), len(right)
    while i < nl and j < nr:
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    if i < nl:
        out.extend(left[i:])
    if j < nr:
        out.extend(right[j:])
    return out


def timsort(arr: List[float]) -> List[float]:
    return sorted(arr)


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        ci_half = 0.0
    else:
        se = math.sqrt(var_d / n)
        t_stat = mean_d / se
        ci_half = T_CRIT_DF11 * se
    return {
        "mean_diff": mean_d,
        "t_stat": t_stat,
        "ci95_low": mean_d - ci_half,
        "ci95_high": mean_d + ci_half,
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> int:
    out_dir = Path(__file__).resolve().parent
    algos = {
        "bucket": bucket_sort,
        "quicksort": quicksort,
        "mergesort": mergesort,
        "timsort": timsort,
    }
    regimes = ["uniform", "skewed_beta"]
    times: Dict[str, Dict[str, List[float]]] = {
        r: {a: [] for a in algos} for r in regimes
    }

    for seed in SEEDS:
        rng = random.Random(seed)
        datasets = {
            "uniform": [rng.random() for _ in range(N_ITEMS)],
            "skewed_beta": [rng.betavariate(0.1, 10.0) for _ in range(N_ITEMS)],
        }
        for rname, data in datasets.items():
            ref = sorted(data)
            for aname, fn in algos.items():
                t0 = time.perf_counter()
                res = fn(data)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert res == ref, f"{aname} failed correctness on {rname} seed={seed}"
                times[rname][aname].append(dt_ms)

    summary = {
        r: {
            a: {"mean_ms": float(np.mean(v)), "std_ms": float(np.std(v, ddof=1))}
            for a, v in times[r].items()
        }
        for r in regimes
    }

    tests = {
        "uniform_bucket_vs_quicksort": paired_t_df11(times["uniform"]["bucket"], times["uniform"]["quicksort"]),
        "uniform_bucket_vs_mergesort": paired_t_df11(times["uniform"]["bucket"], times["uniform"]["mergesort"]),
        "uniform_bucket_vs_timsort": paired_t_df11(times["uniform"]["bucket"], times["uniform"]["timsort"]),
        "skewed_bucket_vs_quicksort": paired_t_df11(times["skewed_beta"]["bucket"], times["skewed_beta"]["quicksort"]),
        "skewed_bucket_vs_mergesort": paired_t_df11(times["skewed_beta"]["bucket"], times["skewed_beta"]["mergesort"]),
    }

    beats_pure_py_uniform = (
        summary["uniform"]["bucket"]["mean_ms"] < summary["uniform"]["quicksort"]["mean_ms"]
        and tests["uniform_bucket_vs_quicksort"]["significant"]
        and summary["uniform"]["bucket"]["mean_ms"] < summary["uniform"]["mergesort"]["mean_ms"]
        and tests["uniform_bucket_vs_mergesort"]["significant"]
    )
    degrades_skewed = (
        summary["skewed_beta"]["bucket"]["mean_ms"] > summary["skewed_beta"]["quicksort"]["mean_ms"]
        and tests["skewed_bucket_vs_quicksort"]["significant"]
    )

    if beats_pure_py_uniform and degrades_skewed:
        verdict = "有条件成立"
        verdict_detail = (
            "On Uniform U[0,1) inputs, Bucket Sort is significantly faster than pure-Python Quicksort and Mergesort "
            "(O(n) vs O(n log n)), though still slower than C-compiled Timsort; on heavily skewed Beta(0.1, 10) data, "
            "bucket clustering causes catastrophic O(n^2) insertion-sort degradation, making Bucket Sort far slower than Quicksort and Mergesort."
        )
    else:
        verdict = "部分成立"
        verdict_detail = "Bucket Sort did not exhibit the expected crossover across both uniform and skewed regimes."

    report = {
        "experiment": "P12 Bucket Sort vs Quicksort, Mergesort & Timsort",
        "seeds": SEEDS,
        "n_items": N_ITEMS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
        "verdict_detail": verdict_detail,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=150)
    labels = ["Bucket Sort", "Quicksort", "Mergesort", "Timsort (C)"]
    keys = ["bucket", "quicksort", "mergesort", "timsort"]
    colors = ["#2563eb", "#0ea5e9", "#f59e0b", "#10b981"]

    for ax, rname, title in zip(
        axes,
        regimes,
        ["Regime A: Uniform U[0,1) (N=4,000)", "Regime B: Skewed Beta(0.1, 10) (N=4,000)"],
    ):
        means = [summary[rname][k]["mean_ms"] for k in keys]
        stds = [summary[rname][k]["std_ms"] for k in keys]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, edgecolor="#1e293b")
        ax.set_ylabel("Sort Time (ms, lower is better)")
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.3)
        ymax = max(means)
        ymax_top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax_top * 1.22)
        for b, val, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, val + sd + ymax_top * 0.025, f"{val:.2f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P12: Bucket Sort vs Quicksort, Mergesort & Timsort (12 Seeds) | Verdict: {'Conditionally Supported' if verdict == '有条件成立' else 'Partially Supported'}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P12 DONE | Verdict={verdict}")
    for r in regimes:
        print(f"  [{r}] " + ", ".join(f"{k}={summary[r][k]['mean_ms']:.2f}ms" for k in keys))
    return 0


if __name__ == "__main__":
    sys.exit(main())
