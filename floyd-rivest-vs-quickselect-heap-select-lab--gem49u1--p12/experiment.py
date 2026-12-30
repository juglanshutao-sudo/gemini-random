#!/usr/bin/env python3
"""
Batch 49 - P12 (V3): Floyd-Rivest SELECT vs 2-Way Hoare Median-of-3 Quickselect, BFPRT, and Max-Heap Top-k.
12-seed reproducible benchmark (seeds 4901..4912) measuring exact element comparisons and runtime.
V3 fixes: deduplicated _fr_rec, bounds validation, and apples-to-apples 2-way Hoare Quickselect-Med3
(avoiding 3-way double-comparison inflation on distinct keys).
"""
import argparse
import json
import math
import pathlib
import random
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


class CmpCounter:
    __slots__ = ("count",)
    def __init__(self):
        self.count = 0


def floyd_rivest_select(arr, k, counter):
    if not (0 <= k < len(arr)):
        raise IndexError(f"k={k} out of range for len={len(arr)}")
    a = list(arr)
    _fr_rec(a, 0, len(a) - 1, k, counter)
    return a[k]


def _fr_rec(a, left, right, k, counter):
    while right > left:
        if right - left > 600:
            n = right - left + 1
            i = k - left + 1
            z = math.log(n)
            s = 0.5 * math.exp(2.0 * z / 3.0)
            sd = 0.5 * math.sqrt(z * s * (n - s) / n) * (-1.0 if (i - n / 2.0) < 0 else 1.0)
            new_left = max(left, int(k - i * s / n + sd))
            new_right = min(right, int(k + (n - i) * s / n + sd))
            _fr_rec(a, new_left, new_right, k, counter)
        t = a[k]
        i = left
        j = right
        a[left], a[k] = a[k], a[left]
        counter.count += 1
        if a[right] > t:
            a[left], a[right] = a[right], a[left]
        while i < j:
            a[i], a[j] = a[j], a[i]
            i += 1
            j -= 1
            while i <= right:
                counter.count += 1
                if not (a[i] < t):
                    break
                i += 1
            while j >= left:
                counter.count += 1
                if not (a[j] > t):
                    break
                j -= 1
        counter.count += 1
        if a[left] == t:
            a[left], a[j] = a[j], a[left]
        else:
            j += 1
            a[j], a[right] = a[right], a[j]
        if j <= k:
            left = j + 1
        if k <= j:
            right = j - 1


def quickselect_med3(arr, k, counter):
    """Fair 2-way Hoare Median-of-3 Quickselect (matches Floyd-Rivest's 2-way comparison semantics)."""
    if not (0 <= k < len(arr)):
        raise IndexError(f"k={k} out of range")
    a = list(arr)
    left, right = 0, len(a) - 1
    while left < right:
        mid = (left + right) // 2
        counter.count += 1
        if a[mid] < a[left]:
            a[left], a[mid] = a[mid], a[left]
        counter.count += 1
        if a[right] < a[left]:
            a[left], a[right] = a[right], a[left]
        counter.count += 1
        if a[right] < a[mid]:
            a[mid], a[right] = a[right], a[mid]
        pivot = a[mid]
        i, j = left - 1, right + 1
        while True:
            i += 1
            while True:
                counter.count += 1
                if not (a[i] < pivot):
                    break
                i += 1
            j -= 1
            while True:
                counter.count += 1
                if not (a[j] > pivot):
                    break
                j -= 1
            if i >= j:
                break
            a[i], a[j] = a[j], a[i]
        if k <= j:
            right = j
        else:
            left = j + 1
    return a[left]


def bfprt_select(arr, k, counter):
    if not (0 <= k < len(arr)):
        raise IndexError(f"k={k} out of range")
    a = list(arr)
    return _bfprt_rec(a, 0, len(a) - 1, k, counter)


def _insertion_sort_sub(a, lo, hi, counter):
    for i in range(lo + 1, hi + 1):
        key = a[i]
        j = i - 1
        while j >= lo:
            counter.count += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key


def _bfprt_rec(a, left, right, k, counter):
    while True:
        if right - left + 1 <= 10:
            _insertion_sort_sub(a, left, right, counter)
            return a[k]
        medians = []
        i = left
        while i <= right:
            sub_hi = min(i + 4, right)
            _insertion_sort_sub(a, i, sub_hi, counter)
            medians.append(a[(i + sub_hi) // 2])
            i += 5
        pivot = _bfprt_rec(medians, 0, len(medians) - 1, len(medians) // 2, counter)
        lt, idx, gt = left, left, right
        while idx <= gt:
            counter.count += 1
            if a[idx] < pivot:
                a[lt], a[idx] = a[idx], a[lt]
                lt += 1
                idx += 1
            else:
                counter.count += 1
                if a[idx] > pivot:
                    a[idx], a[gt] = a[gt], a[idx]
                    gt -= 1
                else:
                    idx += 1
        if k < lt:
            right = lt - 1
        elif k > gt:
            left = gt + 1
        else:
            return a[k]


def heap_topk_select(arr, k, counter):
    """Size-(k+1) Max-Heap for 0-indexed k-th smallest element with exact comparison counting."""
    m = k + 1
    h = list(arr[:m])
    for i in range(m // 2 - 1, -1, -1):
        _sift_down_max(h, i, m, counter)
    for x in arr[m:]:
        counter.count += 1
        if x < h[0]:
            h[0] = x
            _sift_down_max(h, 0, m, counter)
    return h[0]


def _sift_down_max(h, i, n, counter):
    while True:
        l = 2 * i + 1
        if l >= n:
            break
        largest = l
        r = l + 1
        if r < n:
            counter.count += 1
            if h[r] > h[l]:
                largest = r
        counter.count += 1
        if h[largest] > h[i]:
            h[i], h[largest] = h[largest], h[i]
            i = largest
        else:
            break


def paired_t_test(a, b):
    d = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(d)
    mean_d = float(np.mean(d))
    std_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (std_d / math.sqrt(n)) if std_d > 0 else (float("inf") if mean_d != 0 else 0.0)
    return mean_d, std_d, t_stat


def run_benchmark(out_dir: pathlib.Path):
    n = 10000
    seeds = list(range(4901, 4913))
    regimes = [
        ("R1_Random_Median", 5000),
        ("R2_Extreme_TopK", 10),
        ("R3_Heavy_Duplicates", 5000),
    ]
    methods = [
        ("Floyd-Rivest", floyd_rivest_select),
        ("Quickselect-Med3", quickselect_med3),
        ("BFPRT", bfprt_select),
        ("Heap-TopK", heap_topk_select),
    ]
    raw = {r: {m: {"cmps": [], "time_ms": []} for m, _ in methods} for r, _ in regimes}

    for r_idx, (regime, k) in enumerate(regimes):
        for seed in seeds:
            rng = random.Random(seed * 100 + r_idx)
            if regime in ("R1_Random_Median", "R2_Extreme_TopK"):
                arr = [rng.random() for _ in range(n)]
            else:
                arr = [rng.randint(0, 9) for _ in range(n)]
            expected = sorted(arr)[k]
            for m_name, fn in methods:
                c = CmpCounter()
                t0 = time.perf_counter()
                ans = fn(arr, k, c)
                t_ms = (time.perf_counter() - t0) * 1000.0
                assert ans == expected, f"Mismatch in {regime} {m_name}: got {ans}, expected {expected}"
                raw[regime][m_name]["cmps"].append(c.count)
                raw[regime][m_name]["time_ms"].append(t_ms)

    summary = {}
    stats = {}
    for regime, k in regimes:
        summary[regime] = {}
        for m_name, _ in methods:
            d = raw[regime][m_name]
            summary[regime][m_name] = {
                "mean_cmps": round(float(np.mean(d["cmps"])), 1),
                "std_cmps": round(float(np.std(d["cmps"], ddof=1)), 1),
                "cmps_per_n": round(float(np.mean(d["cmps"])) / n, 3),
                "mean_time_ms": round(float(np.mean(d["time_ms"])), 2),
                "floor_censored_count": 0,
            }
        md_q, _, t_q = paired_t_test(raw[regime]["Floyd-Rivest"]["cmps"], raw[regime]["Quickselect-Med3"]["cmps"])
        md_h, _, t_h = paired_t_test(raw[regime]["Floyd-Rivest"]["cmps"], raw[regime]["Heap-TopK"]["cmps"])
        red_vs_q = 100.0 * (1.0 - summary[regime]["Floyd-Rivest"]["mean_cmps"] / summary[regime]["Quickselect-Med3"]["mean_cmps"])
        red_vs_h = 100.0 * (1.0 - summary[regime]["Floyd-Rivest"]["mean_cmps"] / summary[regime]["Heap-TopK"]["mean_cmps"])
        stats[regime] = {
            "k": k,
            "cmp_reduction_vs_qselect_pct": round(red_vs_q, 2),
            "t_stat_vs_qselect": round(t_q, 3),
            "significant_better_than_qselect": abs(t_q) > 2.201 and md_q < 0,
            "cmp_reduction_vs_heap_pct": round(red_vs_h, 2),
            "t_stat_vs_heap": round(t_h, 3),
            "heap_beats_fr": abs(t_h) > 2.201 and md_h > 0,
        }

    r1_ok = stats["R1_Random_Median"]["cmp_reduction_vs_qselect_pct"] >= 25.0 and stats["R1_Random_Median"]["significant_better_than_qselect"]
    r2_fr_wins = stats["R2_Extreme_TopK"]["significant_better_than_qselect"] and not stats["R2_Extreme_TopK"]["heap_beats_fr"]
    r3_fr_wins = stats["R3_Heavy_Duplicates"]["significant_better_than_qselect"]
    if r1_ok and r2_fr_wins and r3_fr_wins:
        verdict = "成立"
        verdict_en = "SUPPORTED"
    elif r1_ok and (not r2_fr_wins or not r3_fr_wins):
        verdict = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif stats["R1_Random_Median"]["significant_better_than_qselect"]:
        verdict = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict = "已否证"
        verdict_en = "REFUTED"

    results = {
        "batch": "20261231-gem-49u1",
        "project": "P12",
        "n": n,
        "seeds": seeds,
        "summary": summary,
        "paired_t_tests_df11_tcrit2_201": stats,
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = [
        "R1: Random Median (k=5000)",
        "R2: Extreme Top-k (k=10)",
        "R3: Heavy Duplicates (10 keys, k=5000)",
    ]
    m_names = [m for m, _ in methods]
    for ax, (regime, _), title in zip(axes, regimes, titles):
        x = np.arange(len(m_names))
        vals = [summary[regime][m]["cmps_per_n"] for m in m_names]
        bars = ax.bar(x, vals, color=colors, width=0.62, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(["Floyd-Rivest", "QSelect-M3", "BFPRT", "Heap-TopK"], fontsize=9)
        ax.set_ylabel("Comparisons / n", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.margins(y=0.18)
        mx = max(vals)
        for bar, v in zip(bars, vals):
            h = bar.get_height()
            if h >= mx * 0.22:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h * 0.5,
                    f"{v:.2f}n",
                    ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold"
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + mx * 0.03,
                    f"{v:.2f}n",
                    ha="center", va="bottom",
                    color="#0f172a", fontsize=8.8, fontweight="bold"
                )
    fig.suptitle(f"Floyd-Rivest SELECT vs 2-Way Quickselect, BFPRT & Heap-TopK (n=10,000, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.8, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    out = pathlib.Path(__file__).resolve().parent
    res = run_benchmark(out)
    print(json.dumps({
        "verdict": res["verdict"],
        "verdict_en": res["verdict_en"],
        "summary": res["summary"],
        "stats": res["paired_t_tests_df11_tcrit2_201"],
    }, indent=2, ensure_ascii=False))
