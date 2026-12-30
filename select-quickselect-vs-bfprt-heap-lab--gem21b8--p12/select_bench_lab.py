#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 21 P12):
Order Statistics (k-th Smallest) — Naive Lomuto Quickselect vs Median-of-3 Quickselect
vs Deterministic BFPRT (Median-of-Medians) vs heapq.nsmallest across Random, Nearly-Sorted, and Small-k Regimes.
"""
import argparse
import heapq
import json
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Falsified",
}


def quickselect_lomuto(arr, k: int):
    """Iterative Lomuto Quickselect (last element pivot) — O(n) avg, O(n^2) worst."""
    a = list(arr)
    lo, hi = 0, len(a) - 1
    while lo < hi:
        pivot = a[hi]
        i = lo
        for j in range(lo, hi):
            if a[j] <= pivot:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[hi] = a[hi], a[i]
        if i == k:
            return a[i]
        elif k < i:
            hi = i - 1
        else:
            lo = i + 1
    return a[lo]


def quickselect_med3(arr, k: int):
    """Iterative 3-way Dutch-flag Quickselect with median-of-3 pivot."""
    a = list(arr)
    lo, hi = 0, len(a) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[mid] < a[hi]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[hi]
        lt, i, gt = lo, lo, hi
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return pivot
    return a[lo]


def select_bfprt(arr, k: int):
    """Deterministic BFPRT (Median-of-Medians) guaranteed O(n) worst-case selection."""
    a = list(arr)

    def _bfprt(lo, hi, target):
        while True:
            n = hi - lo + 1
            if n <= 10:
                sub = sorted(a[lo : hi + 1])
                return sub[target - lo]
            # Find medians of groups of 5
            med_idx = lo
            for g in range(lo, hi + 1, 5):
                gend = min(g + 5, hi + 1)
                grp = sorted(a[g:gend])
                a[g:gend] = grp
                m = g + (gend - g) // 2
                a[med_idx], a[m] = a[m], a[med_idx]
                med_idx += 1
            num_meds = med_idx - lo
            pivot = _bfprt(lo, med_idx - 1, lo + num_meds // 2)
            # 3-way partition around pivot
            lt, i, gt = lo, lo, hi
            while i <= gt:
                if a[i] < pivot:
                    a[lt], a[i] = a[i], a[lt]
                    lt += 1
                    i += 1
                elif a[i] > pivot:
                    a[i], a[gt] = a[gt], a[i]
                    gt -= 1
                else:
                    i += 1
            if target < lt:
                hi = lt - 1
            elif target > gt:
                lo = gt + 1
            else:
                return pivot

    return _bfprt(0, len(a) - 1, k)


def select_heap(arr, k: int):
    return heapq.nsmallest(k + 1, arr)[-1]


def _iqr(xs):
    q = statistics.quantiles(xs, n=4)
    return round(q[2] - q[0], 3)


def self_test():
    for seed in range(1, 16):
        rng = random.Random(seed)
        arr = [rng.randint(-50, 50) for _ in range(120)]
        k = rng.randrange(len(arr))
        exp = sorted(arr)[k]
        assert quickselect_lomuto(arr, k) == exp
        assert quickselect_med3(arr, k) == exp
        assert select_bfprt(arr, k) == exp
        assert select_heap(arr, k) == exp
    print(json.dumps({"self_test": "PASS", "cases_verified": 15}))


def run_benchmark(out_dir: Path):
    seeds = list(range(601, 613))  # 12 seeds
    n = 3000
    regimes = ["random_uniform", "nearly_sorted", "small_k_top10"]
    summary = {}
    raw_ms = {}

    for r in regimes:
        timings = {"lomuto": [], "med3": [], "bfprt": [], "heap": []}
        for s in seeds:
            rng = random.Random(s)
            if r == "random_uniform":
                arr = [rng.randint(0, 100000) for _ in range(n)]
                k = n // 2
            elif r == "nearly_sorted":
                arr = list(range(n))
                for _ in range(20):
                    i, j = rng.randrange(n), rng.randrange(n)
                    arr[i], arr[j] = arr[j], arr[i]
                k = n // 2
            else:
                arr = [rng.randint(0, 100000) for _ in range(n)]
                k = 10

            expected = None
            order = ["lomuto", "med3", "bfprt", "heap"]
            rng.shuffle(order)
            funcs = {
                "lomuto": quickselect_lomuto,
                "med3": quickselect_med3,
                "bfprt": select_bfprt,
                "heap": select_heap,
            }
            for alg in order:
                t0 = time.perf_counter()
                val = funcs[alg](arr, k)
                dt = (time.perf_counter() - t0) * 1000.0
                if expected is None:
                    expected = val
                else:
                    assert val == expected, f"Mismatch in {r} seed={s} alg={alg}"
                timings[alg].append(dt)

        summary[r] = {
            "lomuto_median_ms": round(statistics.median(timings["lomuto"]), 3),
            "lomuto_iqr_ms": _iqr(timings["lomuto"]),
            "med3_median_ms": round(statistics.median(timings["med3"]), 3),
            "med3_iqr_ms": _iqr(timings["med3"]),
            "bfprt_median_ms": round(statistics.median(timings["bfprt"]), 3),
            "bfprt_iqr_ms": _iqr(timings["bfprt"]),
            "heap_median_ms": round(statistics.median(timings["heap"]), 3),
            "heap_iqr_ms": _iqr(timings["heap"]),
        }
        raw_ms[r] = {alg: [round(v, 3) for v in timings[alg]] for alg in timings}

    ns = summary["nearly_sorted"]
    ru = summary["random_uniform"]
    sk = summary["small_k_top10"]
    h1_pass = (ns["lomuto_median_ms"] / max(ns["bfprt_median_ms"], 1e-6) >= 5.0) and (ns["lomuto_median_ms"] / max(ns["med3_median_ms"], 1e-6) >= 5.0)
    h2_pass = (ru["bfprt_median_ms"] / max(ru["med3_median_ms"], 1e-6) >= 2.0)
    h3_pass = (sk["med3_median_ms"] / max(sk["heap_median_ms"], 1e-6) >= 1.5)

    if h1_pass and h2_pass and h3_pass:
        verdict = "成立"
    elif h1_pass or h2_pass or h3_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "k-th Selection Solvers: Lomuto Quickselect vs Median-of-3 vs BFPRT vs heapq.nsmallest",
        "n": n,
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "On nearly_sorted (N=3000, k=N/2), both BFPRT and Median-of-3 beat naive Lomuto Quickselect by >=5.0x.",
            "H2": "On random_uniform (N=3000, k=N/2), Median-of-3 Quickselect beats BFPRT by >=2.0x due to constant factors.",
            "H3": "On small_k_top10 (N=3000, k=10), heapq.nsmallest beats Median-of-3 Quickselect by >=1.5x.",
        },
        "checks": {"H1_pass": h1_pass, "H2_pass": h2_pass, "H3_pass": h3_pass},
        "verdict": verdict,
        "summary": summary,
        "raw_ms": raw_ms,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    x = [0, 1, 2]
    labels = ["Random Uniform\n(N=3000, k=1500)", "Nearly Sorted\n(N=3000, k=1500)", "Small-k Top-10\n(N=3000, k=10)"]
    w = 0.2

    ax = axes[0]
    b1 = ax.bar([i - 1.5*w for i in x], [summary[r]["lomuto_median_ms"] for r in regimes], w, label="Lomuto Quickselect", color="#ef4444")
    b2 = ax.bar([i - 0.5*w for i in x], [summary[r]["med3_median_ms"] for r in regimes], w, label="Median-of-3 Quickselect", color="#10b981")
    b3 = ax.bar([i + 0.5*w for i in x], [summary[r]["bfprt_median_ms"] for r in regimes], w, label="BFPRT (Median-of-5)", color="#6366f1")
    b4 = ax.bar([i + 1.5*w for i in x], [summary[r]["heap_median_ms"] for r in regimes], w, label="heapq.nsmallest", color="#f59e0b")
    ax.set_yscale("log")
    ax.set_ylabel("Median Runtime (ms, log scale)")
    ax.set_title("Order Statistics Runtime across 12 Seeds")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8)
    for bars in (b1, b2, b3, b4):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=6.8, xytext=(0, 2), textcoords="offset points")

    ax2 = axes[1]
    ratios = [
        ns["lomuto_median_ms"] / max(ns["med3_median_ms"], 1e-6),
        ns["lomuto_median_ms"] / max(ns["bfprt_median_ms"], 1e-6),
        ru["bfprt_median_ms"] / max(ru["med3_median_ms"], 1e-6),
        sk["med3_median_ms"] / max(sk["heap_median_ms"], 1e-6),
    ]
    rlabels = ["Nearly-Sorted:\nLomuto / Med3", "Nearly-Sorted:\nLomuto / BFPRT", "Random:\nBFPRT / Med3", "Top-10:\nMed3 / Heap"]
    colors = ["#10b981", "#6366f1", "#38bdf8", "#f59e0b"]
    bars2 = ax2.bar(rlabels, ratios, color=colors, width=0.55)
    ax2.set_yscale("log")
    ax2.set_ylabel("Speedup Ratio (log scale)")
    ax2.set_title("Key Hypothesis Ratios (H1 / H2 / H3)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in bars2:
        h = bar.get_height()
        ax2.annotate(f"{h:.2f}x", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=8.5, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"k-th Selection Regime Lab (Quickselect vs BFPRT vs Heap) — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
