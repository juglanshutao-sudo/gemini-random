#!/usr/bin/env python3
"""Exploratory Benchmark (Batch 99 P11): Binary Insertion Sort vs Standard Insertion, Shell (Ciura) & Quicksort."""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9901, 9913))
N = 400
T_CRIT_11 = 2.201

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}

def insertion_sort(arr):
    a = list(arr)
    comps = shifts = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            comps += 1
            if a[j] > key:
                a[j + 1] = a[j]
                shifts += 1
                j -= 1
            else:
                break
        a[j + 1] = key
    return a, comps, shifts

def binary_insertion_sort(arr):
    a = list(arr)
    comps = shifts = 0
    for i in range(1, len(a)):
        key = a[i]
        lo, hi = 0, i
        while lo < hi:
            mid = (lo + hi) // 2
            comps += 1
            if a[mid] > key:
                hi = mid
            else:
                lo = mid + 1
        for j in range(i, lo, -1):
            a[j] = a[j - 1]
            shifts += 1
        a[lo] = key
    return a, comps, shifts

def shell_sort_ciura(arr):
    a = list(arr)
    n = len(a)
    gaps = [g for g in (701, 301, 132, 57, 23, 10, 4, 1) if g < n]
    comps = shifts = 0
    for gap in gaps:
        for i in range(gap, n):
            key = a[i]
            j = i - gap
            while j >= 0:
                comps += 1
                if a[j] > key:
                    a[j + gap] = a[j]
                    shifts += 1
                    j -= gap
                else:
                    break
            a[j + gap] = key
    return a, comps, shifts

def quicksort_mot(arr):
    a = list(arr)
    comps = [0]
    shifts = [0]
    def qs(lo, hi):
        if lo >= hi:
            return
        mid = (lo + hi) // 2
        # median of three
        comps[0] += 3
        if a[mid] < a[lo]: a[lo], a[mid] = a[mid], a[lo]; shifts[0] += 2
        if a[hi] < a[lo]: a[lo], a[hi] = a[hi], a[lo]; shifts[0] += 2
        if a[hi] < a[mid]: a[mid], a[hi] = a[hi], a[mid]; shifts[0] += 2
        pivot = a[mid]
        i, j = lo, hi
        while i <= j:
            while True:
                comps[0] += 1
                if a[i] < pivot: i += 1
                else: break
            while True:
                comps[0] += 1
                if a[j] > pivot: j -= 1
                else: break
            if i <= j:
                if i != j:
                    a[i], a[j] = a[j], a[i]
                    shifts[0] += 2
                i += 1
                j -= 1
        if lo < j: qs(lo, j)
        if i < hi: qs(i, hi)
    qs(0, len(a) - 1)
    return a, comps[0], shifts[0]

def make_data(regime, seed):
    rng = random.Random(seed)
    base = list(range(N))
    if regime == "nearly_sorted":
        for _ in range(N // 20):
            i, j = rng.randrange(N), rng.randrange(N)
            base[i], base[j] = base[j], base[i]
        return base
    elif regime == "random_uniform":
        rng.shuffle(base)
        return base
    elif regime == "reverse_sorted":
        # Add 2% jitter so seeds differ slightly while staying >96% reversed
        rev = base[::-1]
        for _ in range(N // 50):
            i, j = rng.randrange(N), rng.randrange(N)
            rev[i], rev[j] = rev[j], rev[i]
        return rev
    raise ValueError(regime)

ALGOS = [
    ("BinaryInsertion", binary_insertion_sort),
    ("Insertion", insertion_sort),
    ("ShellCiura", shell_sort_ciura),
    ("QuicksortMoT", quicksort_mot),
]
REGIMES = ["nearly_sorted", "random_uniform", "reverse_sorted"]

def main():
    out = {"seeds": SEEDS, "n": N, "regimes": {}}
    for reg in REGIMES:
        res = {name: {"comps": [], "shifts": [], "total_ops": []} for name, _ in ALGOS}
        for s in SEEDS:
            data = make_data(reg, s)
            expected = sorted(data)
            for name, fn in ALGOS:
                got, c, sh = fn(data)
                assert got == expected, f"Sort mismatch in {name}/{reg}/{s}"
                res[name]["comps"].append(c)
                res[name]["shifts"].append(sh)
                res[name]["total_ops"].append(c + sh)
        summary = {}
        for name, _ in ALGOS:
            summary[name] = {
                "mean_comps": round(statistics.mean(res[name]["comps"]), 1),
                "mean_shifts": round(statistics.mean(res[name]["shifts"]), 1),
                "mean_total_ops": round(statistics.mean(res[name]["total_ops"]), 1),
            }
        tests = {
            "bin_vs_ins_comps": paired_t_df11(res["BinaryInsertion"]["comps"], res["Insertion"]["comps"]),
            "bin_vs_ins_shifts": paired_t_df11(res["BinaryInsertion"]["shifts"], res["Insertion"]["shifts"]),
            "bin_vs_shell_total": paired_t_df11(res["BinaryInsertion"]["total_ops"], res["ShellCiura"]["total_ops"]),
            "bin_vs_qs_total": paired_t_df11(res["BinaryInsertion"]["total_ops"], res["QuicksortMoT"]["total_ops"]),
        }
        out["regimes"][reg] = {"summary": summary, "tests": tests}

    # Evaluate verdict honestly
    rand_s = out["regimes"]["random_uniform"]["summary"]
    near_s = out["regimes"]["nearly_sorted"]["summary"]
    comp_cut = 1.0 - rand_s["BinaryInsertion"]["mean_comps"] / rand_s["Insertion"]["mean_comps"]
    near_bin_worse = near_s["BinaryInsertion"]["mean_comps"] > near_s["Insertion"]["mean_comps"]
    verdict = "有条件成立" if (comp_cut >= 0.70 and near_bin_worse) else "部分成立"
    out["verdict"] = verdict
    out["key_finding"] = (
        f"On random_uniform (n={N}), Binary Insertion cuts comparisons by {comp_cut*100:.1f}% vs Standard Insertion "
        f"({rand_s['BinaryInsertion']['mean_comps']:.0f} vs {rand_s['Insertion']['mean_comps']:.0f}), "
        f"but shifts are identical ({rand_s['BinaryInsertion']['mean_shifts']:.0f}), so Shell ({rand_s['ShellCiura']['mean_total_ops']:.0f}) "
        f"and Quicksort ({rand_s['QuicksortMoT']['mean_total_ops']:.0f}) dominate total ops; on nearly_sorted, "
        f"Binary Insertion uses {'MORE' if near_bin_worse else 'FEWER'} comparisons ({near_s['BinaryInsertion']['mean_comps']:.0f} vs {near_s['Insertion']['mean_comps']:.0f})."
    )

    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150, constrained_layout=True)
    colors = ["#2563eb", "#64748b", "#16a34a", "#ea580c"]
    names = [n for n, _ in ALGOS]
    short = ["BinIns", "Ins", "Shell", "QSort"]
    for ax, reg, title in zip(axes, REGIMES, ["Nearly Sorted (5% swaps)", "Random Uniform (n=400)", "Reverse-Dominated (2% jitter)"]):
        s = out["regimes"][reg]["summary"]
        comps = [s[n]["mean_comps"] for n in names]
        shifts = [s[n]["mean_shifts"] for n in names]
        x = range(len(names))
        b1 = ax.bar(x, comps, width=0.58, label="Comparisons", color="#2563eb")
        b2 = ax.bar(x, shifts, width=0.58, bottom=comps, label="Shifts / Swaps", color="#f59e0b")
        ax.set_xticks(list(x))
        ax.set_xticklabels(short, fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Mean Operations (12 seeds)")
        ax.grid(axis="y", alpha=0.3)
        ymax = max(c + sh for c, sh in zip(comps, shifts))
        ax.set_ylim(0, ymax * 1.18)
        for i, (c, sh) in enumerate(zip(comps, shifts)):
            ax.text(i, c + sh + ymax * 0.02, f"{round(c+sh):,}", ha="center", va="bottom", fontsize=8)
    axes[0].legend(loc="upper right", fontsize=8.5)
    fig.suptitle("P11: Binary Insertion vs Insertion, Shell (Ciura) & Quicksort — Comparisons + Shifts", fontsize=12, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P11_DONE:", verdict, "|", out["key_finding"])

if __name__ == "__main__":
    main()
