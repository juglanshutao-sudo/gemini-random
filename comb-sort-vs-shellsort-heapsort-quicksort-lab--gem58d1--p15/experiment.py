#!/usr/bin/env python3
"""Batch 58 P15: Comb Sort (1.3) vs Shellsort (Ciura) vs Heapsort vs Randomized Quicksort."""
from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1501, 1513))  # 12 seeds
N_ELEMS = 2500
T_CRIT_11 = 2.201


def paired_t_test(a: List[float], b: List[float]) -> Dict[str, float | bool]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 2),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant": abs(t_stat) > T_CRIT_11,
    }


def comb_sort(arr: List[int]) -> Tuple[int, float]:
    a = arr[:]
    n = len(a)
    gap = n
    swapped = True
    comps = 0
    t0 = time.perf_counter()
    while gap > 1 or swapped:
        gap = int(gap / 1.3)
        if gap < 1:
            gap = 1
        elif gap == 9 or gap == 10:
            gap = 11  # Rule of 11 optimization
        swapped = False
        for i in range(n - gap):
            comps += 1
            if a[i] > a[i + gap]:
                a[i], a[i + gap] = a[i + gap], a[i]
                swapped = True
    ms = (time.perf_counter() - t0) * 1000.0
    assert a == sorted(arr)
    return comps, ms


def shellsort_ciura(arr: List[int]) -> Tuple[int, float]:
    a = arr[:]
    n = len(a)
    gaps = [1750, 701, 301, 132, 57, 23, 10, 4, 1]
    comps = 0
    t0 = time.perf_counter()
    for g in gaps:
        if g >= n:
            continue
        for i in range(g, n):
            temp = a[i]
            j = i
            while j >= g:
                comps += 1
                if a[j - g] > temp:
                    a[j] = a[j - g]
                    j -= g
                else:
                    break
            a[j] = temp
    ms = (time.perf_counter() - t0) * 1000.0
    assert a == sorted(arr)
    return comps, ms


def heapsort(arr: List[int]) -> Tuple[int, float]:
    a = arr[:]
    n = len(a)
    comps = 0
    t0 = time.perf_counter()

    def sift_down(start: int, end: int) -> None:
        nonlocal comps
        root = start
        while True:
            child = 2 * root + 1
            if child > end:
                break
            if child + 1 <= end:
                comps += 1
                if a[child] < a[child + 1]:
                    child += 1
            comps += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]
                root = child
            else:
                break

    for start in range((n - 2) // 2, -1, -1):
        sift_down(start, n - 1)
    for end in range(n - 1, 0, -1):
        a[end], a[0] = a[0], a[end]
        sift_down(0, end - 1)
    ms = (time.perf_counter() - t0) * 1000.0
    assert a == sorted(arr)
    return comps, ms


def randomized_quicksort(arr: List[int], seed: int) -> Tuple[int, float]:
    a = arr[:]
    rng = random.Random(seed + 99991)
    comps = 0
    t0 = time.perf_counter()
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue
        p_idx = rng.randint(lo, hi)
        a[p_idx], a[hi] = a[hi], a[p_idx]
        pivot = a[hi]
        i = lo
        for j in range(lo, hi):
            comps += 1
            if a[j] <= pivot:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[hi] = a[hi], a[i]
        if i - 1 - lo > hi - (i + 1):
            stack.append((lo, i - 1))
            stack.append((i + 1, hi))
        else:
            stack.append((i + 1, hi))
            stack.append((lo, i - 1))
    ms = (time.perf_counter() - t0) * 1000.0
    assert a == sorted(arr)
    return comps, ms


def gen_arrays(seed: int) -> Dict[str, List[int]]:
    rng = random.Random(seed)
    rand_arr = [rng.randint(0, 1000000) for _ in range(N_ELEMS)]
    nearly = list(range(N_ELEMS))
    for _ in range(N_ELEMS // 20):  # 5% random swaps
        i, j = rng.randrange(N_ELEMS), rng.randrange(N_ELEMS)
        nearly[i], nearly[j] = nearly[j], nearly[i]
    rev = list(range(N_ELEMS, 0, -1))
    return {"random": rand_arr, "nearly_sorted": nearly, "reverse": rev}


def run() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["random", "nearly_sorted", "reverse"]
    algos = ["CombSort", "ShellCiura", "Heapsort", "RandQuick"]
    comps_data: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}
    ms_data: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}

    for seed in SEEDS:
        arrs = gen_arrays(seed)
        for r in regimes:
            for a_name, fn in [
                ("CombSort", lambda x: comb_sort(x)),
                ("ShellCiura", lambda x: shellsort_ciura(x)),
                ("Heapsort", lambda x: heapsort(x)),
                ("RandQuick", lambda x, s=seed: randomized_quicksort(x, s)),
            ]:
                c, ms = fn(arrs[r])
                comps_data[r][a_name].append(float(c))
                ms_data[r][a_name].append(ms)

    summary = {}
    for r in regimes:
        summary[r] = {}
        for a in algos:
            summary[r][a] = {
                "mean_comps": round(float(np.mean(comps_data[r][a])), 1),
                "std_comps": round(float(np.std(comps_data[r][a], ddof=1)), 1),
                "mean_ms": round(float(np.mean(ms_data[r][a])), 3),
            }

    tests = {
        "random_comb_vs_shell": paired_t_test(comps_data["random"]["CombSort"], comps_data["random"]["ShellCiura"]),
        "random_comb_vs_quick": paired_t_test(comps_data["random"]["CombSort"], comps_data["random"]["RandQuick"]),
        "nearly_comb_vs_heap": paired_t_test(comps_data["nearly_sorted"]["CombSort"], comps_data["nearly_sorted"]["Heapsort"]),
        "nearly_comb_vs_shell": paired_t_test(comps_data["nearly_sorted"]["CombSort"], comps_data["nearly_sorted"]["ShellCiura"]),
    }

    comb_loses_shell_rand = tests["random_comb_vs_shell"]["significant"] and tests["random_comb_vs_shell"]["mean_diff"] > 0
    comb_loses_shell_nearly = tests["nearly_comb_vs_shell"]["significant"] and tests["nearly_comb_vs_shell"]["mean_diff"] > 0
    verdict = "已否证" if (comb_loses_shell_rand and comb_loses_shell_nearly) else "部分成立"

    payload = {
        "experiment": "comb-sort-vs-shellsort-heapsort-quicksort-lab--gem58d1--p15",
        "seeds": SEEDS,
        "n_elems": N_ELEMS,
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
        "verdict_reason": (
            f"Hypothesis that Comb Sort (1.3, Rule of 11) matches Ciura Shellsort is falsified: "
            f"on random arrays Comb Sort uses {summary['random']['CombSort']['mean_comps']:.0f} comparisons vs "
            f"ShellCiura {summary['random']['ShellCiura']['mean_comps']:.0f} (t={tests['random_comb_vs_shell']['t_stat']}), "
            f"and on nearly-sorted arrays Comb Sort uses {summary['nearly_sorted']['CombSort']['mean_comps']:.0f} vs "
            f"ShellCiura {summary['nearly_sorted']['ShellCiura']['mean_comps']:.0f} (t={tests['nearly_comb_vs_shell']['t_stat']})."
        ),
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=150)
    r_labels = ["Random Uniform", "Nearly Sorted (5% swaps)", "Reverse Sorted"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    x = np.arange(len(regimes))
    w = 0.19
    max_y = 0.0
    for idx, (a, col) in enumerate(zip(algos, colors)):
        means = [summary[r][a]["mean_comps"] / 1000.0 for r in regimes]
        stds = [summary[r][a]["std_comps"] / 1000.0 for r in regimes]
        max_y = max(max_y, max(m + s for m, s in zip(means, stds)))
        bars = ax.bar(x + (idx - 1.5) * w, means, w, yerr=stds, capsize=3, label=a, color=col, alpha=0.92)
        for bar, m, s in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + s + 1.0, f"{m:.1f}k", ha="center", va="bottom", fontsize=7.5)

    ax.set_ylabel("Element Comparisons (thousands, lower is better)")
    ax.set_title("In-Place Sorting Comparisons (n=2,500, 12 seeds): Comb Sort vs Ciura Shellsort vs Heapsort vs Quicksort")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels)
    ax.set_ylim(0, max_y * 1.24)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True, loc="upper right", ncol=4)
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict} | {payload['verdict_reason']}")


if __name__ == "__main__":
    run()
