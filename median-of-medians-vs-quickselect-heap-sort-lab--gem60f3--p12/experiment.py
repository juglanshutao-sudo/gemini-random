#!/usr/bin/env python3
"""
BFPRT (Median-of-Medians) vs Randomized Quickselect vs First-Pivot Quickselect vs Fixed-Size Max-Heap vs Full Timsort.
12-seed reproducible benchmark measuring exact element comparisons (via TrackedItem) and median-of-5 wall-clock time (ms)
across 3 regimes: Random Uniform (median), Adversarial Sorted (median), Small Top-k (k=16).
"""
import heapq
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

SEEDS = [101 + 101 * i for i in range(12)]
T_CRIT_DF11 = 2.201
_COMP_COUNT = 0


class TrackedItem:
    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v

    def __lt__(self, other):
        global _COMP_COUNT
        _COMP_COUNT += 1
        return self.v < other.v

    def __gt__(self, other):
        global _COMP_COUNT
        _COMP_COUNT += 1
        return self.v > other.v

    def __le__(self, other):
        global _COMP_COUNT
        _COMP_COUNT += 1
        return self.v <= other.v

    def __ge__(self, other):
        global _COMP_COUNT
        _COMP_COUNT += 1
        return self.v >= other.v

    def __eq__(self, other):
        return self.v == other.v


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11}


def bfprt_select(arr, k):
    a = list(arr)

    def select(lst, idx):
        while True:
            n = len(lst)
            if n <= 10:
                lst.sort()
                return lst[idx]
            medians = []
            for i in range(0, n, 5):
                g = lst[i:i + 5]
                g.sort()
                medians.append(g[len(g) // 2])
            pivot = select(medians, len(medians) // 2)
            lows, eqs, highs = [], [], []
            for x in lst:
                if x < pivot:
                    lows.append(x)
                elif pivot < x:
                    highs.append(x)
                else:
                    eqs.append(x)
            if idx < len(lows):
                lst = lows
            elif idx < len(lows) + len(eqs):
                return pivot
            else:
                idx -= len(lows) + len(eqs)
                lst = highs

    return select(a, k)


def quickselect_rand(arr, k, rng):
    lst = list(arr)
    idx = k
    while True:
        if len(lst) <= 1:
            return lst[0]
        pivot = lst[rng.randrange(len(lst))]
        lows, eqs, highs = [], [], []
        for x in lst:
            if x < pivot:
                lows.append(x)
            elif pivot < x:
                highs.append(x)
            else:
                eqs.append(x)
        if idx < len(lows):
            lst = lows
        elif idx < len(lows) + len(eqs):
            return pivot
        else:
            idx -= len(lows) + len(eqs)
            lst = highs


def quickselect_first_pivot(arr, k):
    lst = list(arr)
    idx = k
    while True:
        if len(lst) <= 1:
            return lst[0]
        pivot = lst[0]
        lows, eqs, highs = [], [], []
        for x in lst:
            if x < pivot:
                lows.append(x)
            elif pivot < x:
                highs.append(x)
            else:
                eqs.append(x)
        if idx < len(lows):
            lst = lows
        elif idx < len(lows) + len(eqs):
            return pivot
        else:
            idx -= len(lows) + len(eqs)
            lst = highs


def heap_select(arr, k, tracked=False):
    m = k + 1
    if tracked:
        h = [TrackedItem(-x) for x in arr[:m]]
        heapq.heapify(h)
        for x in arr[m:]:
            cand = TrackedItem(-x)
            if h[0] < cand:
                heapq.heapreplace(h, cand)
        return -h[0].v
    h = [-x for x in arr[:m]]
    heapq.heapify(h)
    for x in arr[m:]:
        nx = -x
        if h[0] < nx:
            heapq.heapreplace(h, nx)
    return -h[0]


def sort_select(arr, k):
    return sorted(arr)[k]


def measure_comps(method_name, arr, k, seed):
    global _COMP_COUNT
    _COMP_COUNT = 0
    if method_name == "Max-Heap (size k+1)":
        val = heap_select(arr, k, tracked=True)
        return val, _COMP_COUNT
    wrapped = [TrackedItem(x) for x in arr]
    if method_name == "BFPRT (MoM)":
        res = bfprt_select(wrapped, k)
    elif method_name == "Quickselect (Rand)":
        res = quickselect_rand(wrapped, k, random.Random(seed * 31 + 7))
    elif method_name == "Quickselect (First)":
        res = quickselect_first_pivot(wrapped, k)
    else:
        res = sort_select(wrapped, k)
    return res.v, _COMP_COUNT


def measure_ms_median5(method_name, arr, k, seed):
    # Warmup 1 run + median of 5 timed runs on raw ints for clean wall-clock timing
    def run_once():
        if method_name == "BFPRT (MoM)":
            return bfprt_select(arr, k)
        if method_name == "Quickselect (Rand)":
            return quickselect_rand(arr, k, random.Random(seed * 31 + 7))
        if method_name == "Quickselect (First)":
            return quickselect_first_pivot(arr, k)
        if method_name == "Max-Heap (size k+1)":
            return heap_select(arr, k, tracked=False)
        return sort_select(arr, k)

    _ = run_once()
    samples = []
    for _ in range(5):
        t0 = time.perf_counter()
        val = run_once()
        samples.append((time.perf_counter() - t0) * 1000.0)
    return val, statistics.median(samples)


def main():
    N = 1500
    regimes = [
        {"name": "Random Uniform (k=750)", "mode": "uniform", "k": N // 2},
        {"name": "Adversarial Sorted (k=750)", "mode": "sorted", "k": N // 2},
        {"name": "Small Top-k (k=16)", "mode": "uniform", "k": 15},
    ]
    methods = [
        "BFPRT (MoM)",
        "Quickselect (Rand)",
        "Quickselect (First)",
        "Max-Heap (size k+1)",
        "Full Timsort",
    ]
    results = {"n": N, "seeds": SEEDS, "t_crit_df11": T_CRIT_DF11, "regimes": {}}

    for reg in regimes:
        k = reg["k"]
        times_ms = {m: [] for m in methods}
        comps_map = {m: [] for m in methods}
        for seed in SEEDS:
            rng = random.Random(seed)
            if reg["mode"] == "uniform":
                arr = [rng.randint(0, 1000000) for _ in range(N)]
            else:
                arr = list(range(N))
                for _ in range(5):
                    i, j = rng.randrange(N), rng.randrange(N)
                    arr[i], arr[j] = arr[j], arr[i]
            expected = sorted(arr)[k]

            for m in methods:
                val_c, c = measure_comps(m, arr, k, seed)
                val_t, dt = measure_ms_median5(m, arr, k, seed)
                assert val_c == expected and val_t == expected, f"Mismatch {m}: {val_c}/{val_t} != {expected}"
                comps_map[m].append(c)
                times_ms[m].append(dt)

        summary = {}
        for m in methods:
            ts = times_ms[m]
            cs = comps_map[m]
            mt = sum(ts) / len(ts)
            st = math.sqrt(sum((x - mt) ** 2 for x in ts) / (len(ts) - 1))
            mc = sum(cs) / len(cs)
            sc = math.sqrt(sum((x - mc) ** 2 for x in cs) / (len(cs) - 1))
            summary[m] = {
                "mean_ms": round(mt, 4),
                "std_ms": round(st, 4),
                "mean_comps": round(mc, 1),
                "std_comps": round(sc, 1),
            }

        tests = {
            "BFPRT_vs_RandQS_comps": paired_t_df11(comps_map["BFPRT (MoM)"], comps_map["Quickselect (Rand)"]),
            "BFPRT_vs_FirstQS_comps": paired_t_df11(comps_map["BFPRT (MoM)"], comps_map["Quickselect (First)"]),
            "BFPRT_vs_Heap_comps": paired_t_df11(comps_map["BFPRT (MoM)"], comps_map["Max-Heap (size k+1)"]),
            "BFPRT_vs_Timsort_comps": paired_t_df11(comps_map["BFPRT (MoM)"], comps_map["Full Timsort"]),
            "BFPRT_vs_RandQS_ms": paired_t_df11(times_ms["BFPRT (MoM)"], times_ms["Quickselect (Rand)"]),
            "BFPRT_vs_FirstQS_ms": paired_t_df11(times_ms["BFPRT (MoM)"], times_ms["Quickselect (First)"]),
            "BFPRT_vs_Timsort_ms": paired_t_df11(times_ms["BFPRT (MoM)"], times_ms["Full Timsort"]),
        }
        results["regimes"][reg["name"]] = {"k": k, "summary": summary, "paired_tests": tests}

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.8), dpi=150)
    reg_names = [r["name"] for r in regimes]
    x = np.arange(len(reg_names))
    w = 0.16
    colors = ["#1b9e77", "#7570b3", "#d95f02", "#e7298a", "#66a61e"]

    for ax, metric, ylabel, title in [
        (axes[0], "mean_comps", "Exact Comparisons (log scale)", "Exact Element Comparisons Across Regimes (N=1500)"),
        (axes[1], "mean_ms", "Median-of-5 Wall-Clock Time (ms, log scale)", "Wall-Clock Runtime Across Regimes (N=1500)"),
    ]:
        for idx, m in enumerate(methods):
            vals = [results["regimes"][rn]["summary"][m][metric] for rn in reg_names]
            bars = ax.bar(x + (idx - 2) * w, vals, w, label=m, color=colors[idx], alpha=0.9)
            for bar, v in zip(bars, vals):
                if metric == "mean_comps":
                    lbl = f"{v/1000:.0f}k" if v >= 10000 else (f"{v/1000:.1f}k" if v >= 1000 else f"{v:.0f}")
                else:
                    lbl = f"{v:.2f}" if v < 10 else f"{v:.1f}"
                ax.text(bar.get_x() + bar.get_width() / 2, v * 1.12, lbl, ha="center", va="bottom", fontsize=6.5)
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(reg_names, fontsize=8.5)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.set_ylim(top=ax.get_ylim()[1] * 2.8)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.legend(fontsize=7.2, loc="upper right")

    fig.suptitle("BFPRT (Median-of-Medians) vs Quickselect vs Max-Heap vs Full Timsort (12 Seeds, N=1500)", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P12 DONE")
    for rn, data in results["regimes"].items():
        print(rn, {k: (v["mean_comps"], v["mean_ms"]) for k, v in data["summary"].items()})
        print("  tests:", data["paired_tests"])


if __name__ == "__main__":
    main()
