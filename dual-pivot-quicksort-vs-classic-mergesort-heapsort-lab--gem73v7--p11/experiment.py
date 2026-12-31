#!/usr/bin/env python3
"""Exploratory R&D (P11): Yaroslavskiy Dual-Pivot Quicksort vs Single-Pivot Quicksort, Mergesort & Heapsort."""
import json, math, random, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7301, 7313))  # 12 seeds
N = 4000
T_CRIT = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
  # two-tailed alpha=0.05, df=11

def dual_pivot_quicksort(arr):
    a = arr[:]
    comps = 0
    swaps = 0
    def sort(lo, hi):
        nonlocal comps, swaps
        if hi <= lo:
            return
        if hi - lo < 12:
            for i in range(lo + 1, hi + 1):
                key = a[i]
                j = i - 1
                while j >= lo:
                    comps += 1
                    if a[j] > key:
                        a[j + 1] = a[j]; swaps += 1; j -= 1
                    else:
                        break
                a[j + 1] = key
            return
        comps += 1
        if a[lo] > a[hi]:
            a[lo], a[hi] = a[hi], a[lo]; swaps += 1
        p1, p2 = a[lo], a[hi]
        lt = lo + 1
        gt = hi - 1
        k = lt
        while k <= gt:
            comps += 1
            if a[k] < p1:
                a[k], a[lt] = a[lt], a[k]; swaps += 1; lt += 1
            else:
                comps += 1
                if a[k] > p2:
                    while k < gt:
                        comps += 1
                        if a[gt] > p2:
                            gt -= 1
                        else:
                            break
                    a[k], a[gt] = a[gt], a[k]; swaps += 1; gt -= 1
                    comps += 1
                    if a[k] < p1:
                        a[k], a[lt] = a[lt], a[k]; swaps += 1; lt += 1
            k += 1
        lt -= 1; gt += 1
        a[lo], a[lt] = a[lt], a[lo]; swaps += 1
        a[hi], a[gt] = a[gt], a[hi]; swaps += 1
        sort(lo, lt - 1)
        if p1 < p2:
            sort(lt + 1, gt - 1)
        sort(gt + 1, hi)
    sort(0, len(a) - 1)
    return a, comps, swaps

def single_pivot_quicksort(arr):
    a = arr[:]
    comps = 0
    swaps = 0
    def sort(lo, hi):
        nonlocal comps, swaps
        if hi <= lo:
            return
        mid = (lo + hi) // 2
        # median-of-three pivot
        if a[lo] > a[mid]: a[lo], a[mid] = a[mid], a[lo]; swaps += 1
        if a[lo] > a[hi]: a[lo], a[hi] = a[hi], a[lo]; swaps += 1
        if a[mid] > a[hi]: a[mid], a[hi] = a[hi], a[mid]; swaps += 1
        comps += 3
        pivot = a[mid]
        i, j = lo, hi
        while i <= j:
            while True:
                comps += 1
                if a[i] < pivot: i += 1
                else: break
            while True:
                comps += 1
                if a[j] > pivot: j -= 1
                else: break
            if i <= j:
                a[i], a[j] = a[j], a[i]; swaps += 1; i += 1; j -= 1
        if lo < j: sort(lo, j)
        if i < hi: sort(i, hi)
    sort(0, len(a) - 1)
    return a, comps, swaps

def mergesort(arr):
    a = arr[:]
    comps = 0
    writes = 0
    buf = [0] * len(a)
    def sort(lo, hi):
        nonlocal comps, writes
        if hi - lo <= 1:
            return
        mid = (lo + hi) // 2
        sort(lo, mid); sort(mid, hi)
        i, j, k = lo, mid, lo
        while i < mid and j < hi:
            comps += 1
            if a[i] <= a[j]:
                buf[k] = a[i]; i += 1
            else:
                buf[k] = a[j]; j += 1
            k += 1; writes += 1
        while i < mid: buf[k] = a[i]; i += 1; k += 1; writes += 1
        while j < hi: buf[k] = a[j]; j += 1; k += 1; writes += 1
        a[lo:hi] = buf[lo:hi]
    sort(0, len(a))
    return a, comps, writes

def heapsort(arr):
    a = arr[:]
    n = len(a)
    comps = 0
    swaps = 0
    def sift(start, end):
        nonlocal comps, swaps
        root = start
        while 2 * root + 1 <= end:
            child = 2 * root + 1
            if child + 1 <= end:
                comps += 1
                if a[child] < a[child + 1]:
                    child += 1
            comps += 1
            if a[root] < a[child]:
                a[root], a[child] = a[child], a[root]; swaps += 1; root = child
            else:
                return
    for s in range((n - 2) // 2, -1, -1):
        sift(s, n - 1)
    for end in range(n - 1, 0, -1):
        a[end], a[0] = a[0], a[end]; swaps += 1
        sift(0, end - 1)
    return a, comps, swaps

def gen_regime(regime, seed):
    rng = random.Random(seed)
    if regime == "uniform_random":
        return [rng.randint(0, 10**6) for _ in range(N)]
    elif regime == "nearly_sorted":
        a = list(range(N))
        for _ in range(N // 25):
            i, j = rng.randrange(N), rng.randrange(N)
            a[i], a[j] = a[j], a[i]
        return a
    elif regime == "few_unique_organpipe":
        return [rng.choice([0, 1, 2, 3, 4]) for _ in range(N)]
    raise ValueError(regime)

def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / math.sqrt(var_d / n)
    return mean_d, t_val, abs(t_val) > T_CRIT

def main():
    algos = [
        ("DualPivotQS", dual_pivot_quicksort),
        ("SinglePivotQS", single_pivot_quicksort),
        ("Mergesort", mergesort),
        ("Heapsort", heapsort),
    ]
    regimes = ["uniform_random", "nearly_sorted", "few_unique_organpipe"]
    out = {"seeds": SEEDS, "n": N, "t_crit": T_CRIT, "regimes": {}}

    for reg in regimes:
        per_algo = {name: {"comps": [], "swaps": [], "ms": []} for name, _ in algos}
        for seed in SEEDS:
            data = gen_regime(reg, seed)
            expected = sorted(data)
            for name, fn in algos:
                t0 = time.perf_counter()
                res, comps, swaps = fn(data)
                dt = (time.perf_counter() - t0) * 1000.0
                assert res == expected, f"Sort mismatch in {name} on {reg}"
                per_algo[name]["comps"].append(comps)
                per_algo[name]["swaps"].append(swaps)
                per_algo[name]["ms"].append(dt)
        summary = {}
        for name, _ in algos:
            summary[name] = {
                "mean_comps": round(float(np.mean(per_algo[name]["comps"])), 1),
                "std_comps": round(float(np.std(per_algo[name]["comps"], ddof=1)), 1),
                "mean_ms": round(float(np.mean(per_algo[name]["ms"])), 3),
                "std_ms": round(float(np.std(per_algo[name]["ms"], ddof=1)), 3),
            }
        # Paired t-test: DualPivotQS vs SinglePivotQS on comparisons
        md, tv, sig = paired_t(per_algo["DualPivotQS"]["comps"], per_algo["SinglePivotQS"]["comps"])
        out["regimes"][reg] = {
            "summary": summary,
            "dp_vs_sp_comps": {"mean_diff": round(md, 1), "t_stat": round(tv, 3), "significant": sig},
            "dp_beats_sp_comps": bool(md < 0 and sig),
            "dp_beats_merge_comps": bool(summary["DualPivotQS"]["mean_comps"] < summary["Mergesort"]["mean_comps"]),
        }

    # Evaluate hypothesis: Dual-Pivot Quicksort uses strictly fewer comparisons than Single-Pivot Quicksort
    # across all 3 regimes.
    wins = [r for r in regimes if out["regimes"][r]["dp_beats_sp_comps"]]
    if len(wins) == len(regimes):
        verdict = "成立"
    elif len(wins) >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"
    out["verdict"] = verdict
    out["dp_win_regimes_vs_sp"] = wins

    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=150)
    names = [n for n, _ in algos]
    colors = ["#2563eb", "#f97316", "#16a34a", "#7c3aed"]
    titles = ["Uniform Random (N=4000)", "Nearly Sorted (4% swaps)", "Few Unique (5 keys)"]
    for ax, reg, title in zip(axes, regimes, titles):
        means = [out["regimes"][reg]["summary"][n]["mean_comps"] / 1000.0 for n in names]
        stds = [out["regimes"][reg]["summary"][n]["std_comps"] / 1000.0 for n in names]
        bars = ax.bar(range(len(names)), means, yerr=stds, capsize=4, color=colors, alpha=0.88)
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels(["DualPivot", "SinglePivot", "Mergesort", "Heapsort"], rotation=15, fontsize=9)
        ax.set_ylabel("Comparisons (x1000)")
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.24)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.1f}k", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P11 Dual-Pivot Quicksort vs Baselines (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11 DONE | verdict={verdict} | wins={wins}")
    for reg in regimes:
        print(" ", reg, out["regimes"][reg]["dp_vs_sp_comps"], {k: v["mean_comps"] for k, v in out["regimes"][reg]["summary"].items()})

if __name__ == "__main__":
    main()
