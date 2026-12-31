#!/usr/bin/env python3
"""Exploratory Lab P11: Flashsort vs Quicksort, Mergesort & Counting/Bucket Sort (12 seeds)."""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(6911, 6923))
T_CRIT_11 = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def flashsort(arr: list[float]) -> list[float]:
    a = list(arr)
    n = len(a)
    if n <= 1:
        return a
    mn = min(a)
    mx_i = 0
    for i in range(1, n):
        if a[i] > a[mx_i]:
            mx_i = i
    mx = a[mx_i]
    if mx == mn:
        return a
    m = max(2, int(0.43 * n))
    L = [0] * m
    c1 = (m - 1) / (mx - mn)
    for x in a:
        k = min(m - 1, max(0, int(c1 * (x - mn))))
        L[k] += 1
    for k in range(1, m):
        L[k] += L[k - 1]
    a[mx_i], a[0] = a[0], a[mx_i]
    nmove = 0
    j = 0
    k = m - 1
    while nmove < n - 1:
        while j > L[k] - 1:
            j += 1
            k = min(m - 1, max(0, int(c1 * (a[j] - mn))))
        flash = a[j]
        while j != L[k]:
            k = min(m - 1, max(0, int(c1 * (flash - mn))))
            L[k] -= 1
            hold = a[L[k]]
            a[L[k]] = flash
            flash = hold
            nmove += 1
    # Insertion sort cleanup
    for i in range(1, n):
        hold = a[i]
        j = i - 1
        while j >= 0 and a[j] > hold:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = hold
    return a


def quicksort(arr: list[float]) -> list[float]:
    a = list(arr)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        while hi - lo > 16:
            mid = (lo + hi) // 2
            if a[mid] < a[lo]: a[lo], a[mid] = a[mid], a[lo]
            if a[hi] < a[lo]: a[lo], a[hi] = a[hi], a[lo]
            if a[hi] < a[mid]: a[mid], a[hi] = a[hi], a[mid]
            piv = a[mid]
            i, j = lo, hi
            while True:
                while a[i] < piv: i += 1
                while a[j] > piv: j -= 1
                if i >= j: break
                a[i], a[j] = a[j], a[i]
                i += 1; j -= 1
            if j - lo < hi - j:
                stack.append((j + 1, hi)); hi = j
            else:
                stack.append((lo, j)); lo = j + 1
        for i in range(lo + 1, hi + 1):
            hold = a[i]; j = i - 1
            while j >= lo and a[j] > hold:
                a[j + 1] = a[j]; j -= 1
            a[j + 1] = hold
    return a


def mergesort(arr: list[float]) -> list[float]:
    n = len(arr)
    if n <= 1:
        return list(arr)
    a = list(arr)
    buf = [0.0] * n
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if a[i] <= a[j]:
                    buf[k] = a[i]; i += 1
                else:
                    buf[k] = a[j]; j += 1
                k += 1
            while i < mid: buf[k] = a[i]; i += 1; k += 1
            while j < hi: buf[k] = a[j]; j += 1; k += 1
        a, buf = buf, a
        width *= 2
    return a


def bucketsort(arr: list[float]) -> list[float]:
    n = len(arr)
    if n <= 1:
        return list(arr)
    mn, mx = min(arr), max(arr)
    if mx == mn:
        return list(arr)
    m = max(2, int(0.43 * n))
    buckets: list[list[float]] = [[] for _ in range(m)]
    scale = (m - 1) / (mx - mn)
    for x in arr:
        idx = min(m - 1, max(0, int((x - mn) * scale)))
        buckets[idx].append(x)
    out = []
    for b in buckets:
        for i in range(1, len(b)):
            hold = b[i]
            j = i - 1
            while j >= 0 and b[j] > hold:
                b[j + 1] = b[j]
                j -= 1
            b[j + 1] = hold
        out.extend(b)
    return out


def gen_data(regime: str, n: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    if regime == "uniform":
        return [rng.uniform(0.0, 1e6) for _ in range(n)]
    if regime == "clustered":
        centers = [rng.uniform(0.0, 1e6) for _ in range(5)]
        return [rng.gauss(centers[i % 5], 8000.0) for i in range(n)]
    if regime == "heavy_skew":
        return [rng.paretovariate(1.6) * 100.0 for _ in range(n)]
    raise ValueError(regime)


def main():
    n = 3500
    regimes = ["uniform", "clustered", "heavy_skew"]
    algos = {
        "Flashsort": flashsort,
        "Quicksort": quicksort,
        "Mergesort": mergesort,
        "BucketSort": bucketsort,
    }
    raw = {r: {k: [] for k in algos} for r in regimes}

    for r in regimes:
        for seed in SEEDS:
            data = gen_data(r, n, seed)
            ref = sorted(data)
            order = list(algos.items())
            random.Random(seed * 31 + len(r)).shuffle(order)
            for name, fn in order:
                t0 = time.perf_counter()
                out = fn(data)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert out == ref, f"{name} failed sorting on {r} seed {seed}"
                raw[r][name].append(dt_ms)

    summary = {}
    stats_tests = {}
    for r in regimes:
        summary[r] = {k: {"mean_ms": statistics.mean(v), "std_ms": statistics.stdev(v)} for k, v in raw[r].items()}
        stats_tests[r] = {
            "Flashsort_vs_Quicksort": paired_t_df11(raw[r]["Flashsort"], raw[r]["Quicksort"]),
            "Flashsort_vs_Mergesort": paired_t_df11(raw[r]["Flashsort"], raw[r]["Mergesort"]),
            "Flashsort_vs_BucketSort": paired_t_df11(raw[r]["Flashsort"], raw[r]["BucketSort"]),
        }

    # Evaluate falsifiable hypothesis:
    # H1: Flashsort beats Quicksort AND Mergesort significantly on uniform (t < -2.201),
    # while degrading significantly vs Quicksort on heavy_skew (t > +2.201).
    u_vs_q = stats_tests["uniform"]["Flashsort_vs_Quicksort"]
    u_vs_m = stats_tests["uniform"]["Flashsort_vs_Mergesort"]
    s_vs_q = stats_tests["heavy_skew"]["Flashsort_vs_Quicksort"]
    flash_beats_qm_uniform = (u_vs_q["mean_diff"] < 0 and u_vs_q["significant"] and u_vs_m["mean_diff"] < 0 and u_vs_m["significant"])
    flash_degrades_skew = (s_vs_q["mean_diff"] > 0 and s_vs_q["significant"])
    if flash_beats_qm_uniform and flash_degrades_skew:
        verdict = "有条件成立"
    elif flash_beats_qm_uniform or flash_degrades_skew:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).parent
    res = {
        "n": n,
        "seeds": len(SEEDS),
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests_df11": stats_tests,
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#dc2626", "#059669", "#d97706"]
    names = list(algos.keys())
    for ax, r, title in zip(axes, regimes, ["Uniform [0, 1e6)", "Clustered 5-Gaussian", "Heavy-Skew Pareto(1.6)"]):
        means = [summary[r][k]["mean_ms"] for k in names]
        stds = [summary[r][k]["std_ms"] for k in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, alpha=0.88)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Wall-clock time (ms)" if r == "uniform" else "")
        ax.tick_params(axis="x", rotation=18, labelsize=8.5)
        ax.grid(axis="y", alpha=0.28)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.18)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Flashsort vs Baselines (n={n}, 12 seeds) — Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P11 VERDICT={verdict}")
    for r in regimes:
        line = ", ".join(f"{k}={summary[r][k]['mean_ms']:.2f}±{summary[r][k]['std_ms']:.2f}ms" for k in names)
        print(f"  {r}: {line}")
        t_q = stats_tests[r]["Flashsort_vs_Quicksort"]
        print(f"    t(Flash-Quick)={t_q['t_stat']:+.2f} sig={t_q['significant']}")


if __name__ == "__main__":
    main()
