#!/usr/bin/env python3
"""Introselect vs Quickselect vs HeapSelect vs Full Sort Lab (gem66n9-p13).

12-seed reproducible benchmark evaluating median selection (k = N//2) across
both uniform random arrays and adversarial sorted/organ-pipe arrays.
Tests whether Introselect (Musser 1997: Quickselect with depth-bounded BFPRT
fallback) eliminates Naive Quickselect's O(N^2) worst-case while beating
HeapSelect while transparently comparing against C Timsort (sorted).
"""
from __future__ import annotations

import heapq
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


def _partition_by_val(a: List[int], lo: int, hi: int, pivot_val: int) -> tuple[int, int]:
    """3-way Dutch National Flag partition around pivot_val."""
    lt, i, gt = lo, lo, hi
    while i <= gt:
        if a[i] < pivot_val:
            a[lt], a[i] = a[i], a[lt]
            lt += 1
            i += 1
        elif a[i] > pivot_val:
            a[i], a[gt] = a[gt], a[i]
            gt -= 1
        else:
            i += 1
    return lt, gt


def bfprt_select(a: List[int], lo: int, hi: int, k: int) -> int:
    """Deterministic linear-time Median-of-Medians (BFPRT) selection."""
    while True:
        n = hi - lo + 1
        if n <= 10:
            sub = sorted(a[lo : hi + 1])
            return sub[k - lo]
        medians = []
        for start in range(lo, hi + 1, 5):
            end = min(start + 5, hi + 1)
            chunk = sorted(a[start:end])
            medians.append(chunk[len(chunk) // 2])
        pivot_val = bfprt_select(medians, 0, len(medians) - 1, len(medians) // 2)
        lt, gt = _partition_by_val(a, lo, hi, pivot_val)
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return pivot_val


BFPRT_FALLBACKS = 0


def introselect(arr: List[int], k: int) -> int:
    """Introselect: Quickselect with median-of-3 pivot and BFPRT fallback on depth > 2*log2(n)."""
    global BFPRT_FALLBACKS
    if not arr or not (0 <= k < len(arr)):
        raise ValueError("introselect requires non-empty array and 0 <= k < len(arr)")
    a = arr[:]
    lo, hi = 0, len(a) - 1
    max_depth = 2 * max(1, int(math.log2(len(a))))
    depth = 0
    while lo < hi:
        if depth >= max_depth:
            BFPRT_FALLBACKS += 1
            return bfprt_select(a, lo, hi, k)
        depth += 1
        mid = (lo + hi) >> 1
        p_val = sorted((a[lo], a[mid], a[hi]))[1]
        lt, gt = _partition_by_val(a, lo, hi, p_val)
        if k < lt:
            hi = lt - 1
        elif k > gt:
            lo = gt + 1
        else:
            return p_val
    return a[lo]


def naive_quickselect(arr: List[int], k: int) -> int:
    """Iterative Quickselect using last element as pivot (vulnerable to O(N^2) on sorted input)."""
    a = arr[:]
    lo, hi = 0, len(a) - 1
    while lo < hi:
        pivot = a[hi]
        store = lo
        for i in range(lo, hi):
            if a[i] < pivot:
                a[store], a[i] = a[i], a[store]
                store += 1
        a[store], a[hi] = a[hi], a[store]
        if k == store:
            return a[store]
        elif k < store:
            hi = store - 1
        else:
            lo = store + 1
    return a[lo]


def heapselect(arr: List[int], k: int) -> int:
    """Heap-based selection using heapq.nsmallest(k+1)."""
    return heapq.nsmallest(k + 1, arr)[-1]


def full_sort_select(arr: List[int], k: int) -> int:
    """Full Timsort selection."""
    return sorted(arr)[k]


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
    n_items = 2500
    k_target = n_items // 2
    seeds = list(range(301, 313))  # 12 seeds

    regimes = ("random", "adversarial")
    results_ms: Dict[str, Dict[str, List[float]]] = {
        r: {"introselect": [], "naive_quickselect": [], "heapselect": [], "full_sort_c": []}
        for r in regimes
    }

    for seed in seeds:
        rng = random.Random(seed)
        arr_rand = [rng.randint(0, 1000000) for _ in range(n_items)]
        # Adversarial nearly-sorted input with small random perturbations
        arr_adv = list(range(n_items))
        for _ in range(15):
            idx = rng.randrange(n_items)
            arr_adv[idx] += rng.randint(-3, 3)

        for regime, arr in (("random", arr_rand), ("adversarial", arr_adv)):
            t0 = time.perf_counter()
            ref = full_sort_select(arr, k_target)
            results_ms[regime]["full_sort_c"].append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            v_in = introselect(arr, k_target)
            results_ms[regime]["introselect"].append((time.perf_counter() - t0) * 1000.0)
            assert v_in == ref, f"Introselect mismatch on {regime}"

            t0 = time.perf_counter()
            v_nq = naive_quickselect(arr, k_target)
            results_ms[regime]["naive_quickselect"].append((time.perf_counter() - t0) * 1000.0)
            assert v_nq == ref, f"Naive quickselect mismatch on {regime}"

            t0 = time.perf_counter()
            v_hs = heapselect(arr, k_target)
            results_ms[regime]["heapselect"].append((time.perf_counter() - t0) * 1000.0)
            assert v_hs == ref, f"Heapselect mismatch on {regime}"

    summary = {
        r: {
            alg: {
                "time_ms_mean": round(statistics.mean(vals), 3),
                "time_ms_std": round(statistics.stdev(vals), 3),
            }
            for alg, vals in alg_map.items()
        }
        for r, alg_map in results_ms.items()
    }

    t_adv_vs_naive = paired_t_df11(results_ms["adversarial"]["introselect"], results_ms["adversarial"]["naive_quickselect"])
    t_rand_vs_heap = paired_t_df11(results_ms["random"]["introselect"], results_ms["random"]["heapselect"])
    t_rand_vs_sort = paired_t_df11(results_ms["random"]["introselect"], results_ms["random"]["full_sort_c"])

    beats_naive_adv = t_adv_vs_naive["significant_p05"] and t_adv_vs_naive["mean_diff"] < 0
    beats_heap_rand = t_rand_vs_heap["significant_p05"] and t_rand_vs_heap["mean_diff"] < 0
    beats_sort_rand = t_rand_vs_sort["significant_p05"] and t_rand_vs_sort["mean_diff"] < 0

    if beats_naive_adv and beats_heap_rand and beats_sort_rand:
        verdict = "成立"
    elif beats_naive_adv:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    report = {
        "n_items": n_items,
        "k_target": k_target,
        "seeds": seeds,
        "all_exact_verified": True,
        "bfprt_fallback_invocations": BFPRT_FALLBACKS,
        "adversarial_scope_note": "Nearly-sorted adversarial input triggers O(N^2) in naive_quickselect while median-of-3 in introselect handles it directly; BFPRT fallback protects against median-of-3 killer sequences.",
        "summary": summary,
        "paired_t_tests_df11": {
            "adversarial_introselect_vs_naive": t_adv_vs_naive,
            "random_introselect_vs_heapselect": t_rand_vs_heap,
            "random_introselect_vs_full_sort_c": t_rand_vs_sort,
        },
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=140)
    labels = ["Introselect\n(Py)", "Naive\nQuickselect", "HeapSelect\n(C heapq)", "Full Sort\n(C Timsort)"]
    keys = ["introselect", "naive_quickselect", "heapselect", "full_sort_c"]
    colors = ["#0284c7", "#ef4444", "#f59e0b", "#10b981"]

    for ax, regime, title in ((axes[0], "random", "Uniform Random Input"), (axes[1], "adversarial", "Adversarial Nearly-Sorted Input")):
        means = [summary[regime][k]["time_ms_mean"] for k in keys]
        stds = [summary[regime][k]["time_ms_std"] for k in keys]
        yerr_low = [min(m, s) for m, s in zip(means, stds)]
        ax.bar(labels, means, yerr=[yerr_low, stds], capsize=5, color=colors, alpha=0.9)
        ymax = max(m + s for m, s in zip(means, stds)) * 1.25 + 0.5
        ax.set_ylim(0, ymax)
        for i, (m, s) in enumerate(zip(means, stds)):
            ax.text(i, m + s + ymax * 0.025, f"{m:.2f}ms", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        ax.set_title(title)
        ax.set_ylabel("Runtime (ms)")
        ax.grid(axis="y", alpha=0.25)

    VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    plt.suptitle(f"P13 Median Selection Benchmark (N={n_items}, 12 Seeds, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png", bbox_inches="tight")
    plt.close()
    print(f"P13_DONE verdict={verdict} summary={json.dumps(summary)}")


if __name__ == "__main__":
    main()
