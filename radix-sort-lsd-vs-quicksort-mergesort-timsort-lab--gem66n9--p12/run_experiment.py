#!/usr/bin/env python3
"""LSD Radix Sort (Base-256) vs Quicksort vs Mergesort vs Timsort Lab (gem66n9-p12).

12-seed reproducible benchmark evaluating sorting runtime on 32-bit unsigned integers
in Python, testing whether O(kN) LSD Radix Sort beats O(N log N) pure-Python
Quicksort & Mergesort while transparently comparing against native C Timsort.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def lsd_radix_sort_u32(arr: List[int]) -> List[int]:
    """4-pass Base-256 LSD Radix Sort for 32-bit unsigned integers."""
    a = arr[:]
    n = len(a)
    if n <= 1:
        return a
    if min(a) < 0 or max(a) >= (1 << 32):
        raise ValueError("lsd_radix_sort_u32 requires 0 <= x < 2**32")
    buf = [0] * n
    for shift in (0, 8, 16, 24):
        counts = [0] * 256
        for x in a:
            counts[(x >> shift) & 0xFF] += 1
        pos = 0
        for i in range(256):
            c = counts[i]
            counts[i] = pos
            pos += c
        for x in a:
            b = (x >> shift) & 0xFF
            buf[counts[b]] = x
            counts[b] += 1
        a, buf = buf, a
    return a


def quicksort_iterative(arr: List[int]) -> List[int]:
    """Iterative median-of-three Quicksort in pure Python."""
    a = arr[:]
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
        left_len = j - lo if lo < j else -1
        right_len = hi - i if i < hi else -1
        if left_len >= right_len:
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


def mergesort_pure(arr: List[int]) -> List[int]:
    """Bottom-up iterative Mergesort in pure Python."""
    a = arr[:]
    n = len(a)
    buf = [0] * n
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if a[i] <= a[j]:
                    buf[k] = a[i]
                    i += 1
                else:
                    buf[k] = a[j]
                    j += 1
                k += 1
            while i < mid:
                buf[k] = a[i]
                i += 1
                k += 1
            while j < hi:
                buf[k] = a[j]
                j += 1
                k += 1
        a, buf = buf, a
        width *= 2
    return a


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if len(diffs) > 1 else 0.0
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0 if abs(mean_d) <= 1e-18 else math.copysign(float("inf"), mean_d), "deterministic": True, "significant_p05": abs(mean_d) > 1e-18}
    t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "deterministic": False, "significant_p05": abs(t_stat) > 2.201}


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    n_items = 25000
    seeds = list(range(201, 213))  # 12 seeds

    times: Dict[str, List[float]] = {
        "lsd_radix": [],
        "quicksort": [],
        "mergesort": [],
        "timsort_c": [],
    }

    for seed in seeds:
        rng = random.Random(seed)
        arr = [rng.getrandbits(32) for _ in range(n_items)]

        t0 = time.perf_counter()
        ref = sorted(arr)
        times["timsort_c"].append((time.perf_counter() - t0) * 1000.0)

        t0 = time.perf_counter()
        out_r = lsd_radix_sort_u32(arr)
        times["lsd_radix"].append((time.perf_counter() - t0) * 1000.0)
        assert out_r == ref, "LSD Radix Sort exactness failed!"

        t0 = time.perf_counter()
        out_q = quicksort_iterative(arr)
        times["quicksort"].append((time.perf_counter() - t0) * 1000.0)
        assert out_q == ref, "Quicksort exactness failed!"

        t0 = time.perf_counter()
        out_m = mergesort_pure(arr)
        times["mergesort"].append((time.perf_counter() - t0) * 1000.0)
        assert out_m == ref, "Mergesort exactness failed!"

    summary = {
        k: {
            "time_ms_mean": round(statistics.mean(v), 3),
            "time_ms_std": round(statistics.stdev(v), 3),
        }
        for k, v in times.items()
    }

    t_rad_vs_qs = paired_t_df11(times["lsd_radix"], times["quicksort"])
    t_rad_vs_ms = paired_t_df11(times["lsd_radix"], times["mergesort"])
    t_rad_vs_ts = paired_t_df11(times["lsd_radix"], times["timsort_c"])

    beats_qs = t_rad_vs_qs["significant_p05"] and t_rad_vs_qs["mean_diff"] < 0
    beats_ms = t_rad_vs_ms["significant_p05"] and t_rad_vs_ms["mean_diff"] < 0
    ts_faster = t_rad_vs_ts["significant_p05"] and t_rad_vs_ts["mean_diff"] > 0

    if beats_qs and beats_ms and not ts_faster:
        verdict = "成立"
    elif beats_qs and beats_ms and ts_faster:
        verdict = "有条件成立"
    elif beats_qs or beats_ms:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    report = {
        "n_items": n_items,
        "seeds": seeds,
        "all_exact_verified": True,
        "summary": summary,
        "paired_t_tests_df11": {
            "lsd_radix_vs_quicksort": t_rad_vs_qs,
            "lsd_radix_vs_mergesort": t_rad_vs_ms,
            "lsd_radix_vs_timsort_c": t_rad_vs_ts,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(8.6, 4.6), dpi=140)
    labels = ["LSD Radix\n(Base-256 Py)", "Quicksort\n(Pure Py)", "Mergesort\n(Pure Py)", "Timsort\n(C Built-in)"]
    keys = ["lsd_radix", "quicksort", "mergesort", "timsort_c"]
    colors = ["#0284c7", "#f59e0b", "#8b5cf6", "#10b981"]
    means = [summary[k]["time_ms_mean"] for k in keys]
    stds = [summary[k]["time_ms_std"] for k in keys]
    yerr_low = [min(m, s) for m, s in zip(means, stds)]
    ax.bar(labels, means, yerr=[yerr_low, stds], capsize=5, color=colors, alpha=0.92)
    ymax = max(m + s for m, s in zip(means, stds)) * 1.22 + 2.0
    ax.set_ylim(0, ymax)
    for i, (m, s) in enumerate(zip(means, stds)):
        ax.text(i, m + s + ymax * 0.025, f"{m:.1f} ms", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_ylabel("Runtime (ms) — lower is better")
    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    ax.set_title(f"P12 Sorting Benchmark (N={n_items} u32, 12 Seeds, Verdict: {VERDICT_EN[verdict]})")
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", bbox_inches="tight")
    plt.close()
    print(f"P12_DONE verdict={verdict} summary={json.dumps(summary)}")


if __name__ == "__main__":
    main()
