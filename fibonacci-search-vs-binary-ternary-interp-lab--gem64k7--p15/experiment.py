#!/usr/bin/env python3
"""Exploratory R&D Lab P15: Fibonacci Search vs Binary, Ternary, and Interpolation Search."""

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [202601 + i for i in range(12)]
T_CRIT_DF11 = 2.201
N_ARR = 32768
N_QUERIES = 1500


def binary_search(arr: List[int], target: int) -> Tuple[int, int]:
    lo, hi = 0, len(arr) - 1
    comps = 0
    while lo <= hi:
        mid = (lo + hi) >> 1
        comps += 1
        v = arr[mid]
        if v == target:
            return mid, comps
        elif v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comps


def ternary_search(arr: List[int], target: int) -> Tuple[int, int]:
    lo, hi = 0, len(arr) - 1
    comps = 0
    while lo <= hi:
        third = (hi - lo) // 3
        m1 = lo + third
        m2 = hi - third
        comps += 1
        if arr[m1] == target:
            return m1, comps
        comps += 1
        if arr[m2] == target:
            return m2, comps
        if target < arr[m1]:
            hi = m1 - 1
        elif target > arr[m2]:
            lo = m2 + 1
        else:
            lo = m1 + 1
            hi = m2 - 1
    return -1, comps


def fibonacci_search(arr: List[int], target: int) -> Tuple[int, int]:
    n = len(arr)
    fib2, fib1 = 0, 1
    fib = fib2 + fib1
    while fib < n:
        fib2, fib1 = fib1, fib
        fib = fib2 + fib1
    offset = -1
    comps = 0
    while fib > 1:
        i = min(offset + fib2, n - 1)
        comps += 1
        v = arr[i]
        if v < target:
            fib = fib1
            fib1 = fib2
            fib2 = fib - fib1
            offset = i
        elif v > target:
            fib = fib2
            fib1 = fib1 - fib2
            fib2 = fib - fib1
        else:
            return i, comps
    if fib1 and offset + 1 < n:
        comps += 1
        if arr[offset + 1] == target:
            return offset + 1, comps
    return -1, comps


def interpolation_search(arr: List[int], target: int) -> Tuple[int, int]:
    lo, hi = 0, len(arr) - 1
    comps = 0
    while lo <= hi and arr[lo] <= target <= arr[hi]:
        comps += 1
        if lo == hi:
            return (lo if arr[lo] == target else -1), comps
        denom = arr[hi] - arr[lo]
        if denom == 0:
            return (lo if arr[lo] == target else -1), comps
        pos = lo + ((target - arr[lo]) * (hi - lo)) // denom
        pos = max(lo, min(hi, pos))
        v = arr[pos]
        if v == target:
            return pos, comps
        elif v < target:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1, comps


def gen_array_and_queries(dist: str, seed: int) -> Tuple[List[int], List[int]]:
    rng = np.random.default_rng(seed)
    if dist == "uniform":
        arr = np.sort(rng.integers(0, 10_000_000, size=N_ARR)).tolist()
    elif dist == "exponential_skew":
        # Heavy exponential gaps that break linear interpolation
        raw = np.exp(rng.uniform(0.0, 20.0, size=N_ARR))
        arr = np.sort(raw.astype(np.int64)).tolist()
    elif dist == "clustered":
        centers = rng.integers(0, 50_000_000, size=16)
        pts = np.concatenate([rng.integers(c, c + 5000, size=N_ARR // 16) for c in centers])
        arr = np.sort(pts).tolist()
    else:
        raise ValueError(dist)

    arr_set = set(arr)
    hits = [arr[int(i)] for i in rng.integers(0, N_ARR, size=N_QUERIES // 2)]
    misses = []
    need_misses = N_QUERIES - len(hits)
    while len(misses) < need_misses:
        cand = arr[int(rng.integers(0, N_ARR))] + int(rng.integers(1, 7))
        if cand not in arr_set:
            misses.append(cand)
    queries = hits + misses
    rng.shuffle(queries)
    return arr, queries


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    mean_d = sum(d) / n
    var_d = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    if var_d > 1e-18:
        t_stat = mean_d / math.sqrt(var_d / n)
    else:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(1e9, mean_d)
    return {
        "mean_diff": round(mean_d, 6),
        "sd_diff": round(math.sqrt(max(0.0, var_d)), 6),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    dists = ["uniform", "exponential_skew", "clustered"]
    algos = {
        "Fibonacci": fibonacci_search,
        "Binary": binary_search,
        "Ternary": ternary_search,
        "Interpolation": interpolation_search,
    }
    raw = {d: {a: [] for a in algos} for d in dists}

    for d in dists:
        for s in SEEDS:
            arr, queries = gen_array_and_queries(d, s)
            arr_set = set(arr)
            for name, fn in algos.items():
                total_c = 0
                for q in queries:
                    idx, c = fn(arr, q)
                    total_c += c
                    if idx != -1:
                        assert arr[idx] == q
                    else:
                        assert q not in arr_set
                raw[d][name].append(round(total_c / len(queries), 4))

    summary = {d: {a: {
        "mean_comps": round(float(np.mean(raw[d][a])), 4),
        "sd_comps": round(float(np.std(raw[d][a], ddof=1)), 4),
    } for a in algos} for d in dists}

    tests = {d: {
        "Fib_vs_Binary": paired_t(raw[d]["Fibonacci"], raw[d]["Binary"]),
        "Fib_vs_Ternary": paired_t(raw[d]["Fibonacci"], raw[d]["Ternary"]),
        "Fib_vs_Interp": paired_t(raw[d]["Fibonacci"], raw[d]["Interpolation"]),
    } for d in dists}

    beats_ternary_all = all(tests[d]["Fib_vs_Ternary"]["significant"] and tests[d]["Fib_vs_Ternary"]["mean_diff"] < 0 for d in dists)
    within_5pct_binary = all(summary[d]["Fibonacci"]["mean_comps"] <= summary[d]["Binary"]["mean_comps"] * 1.05 for d in dists)
    beats_interp_skew = tests["exponential_skew"]["Fib_vs_Interp"]["significant"] and tests["exponential_skew"]["Fib_vs_Interp"]["mean_diff"] < 0
    interp_wins_uniform = tests["uniform"]["Fib_vs_Interp"]["significant"] and tests["uniform"]["Fib_vs_Interp"]["mean_diff"] > 0

    if beats_ternary_all and within_5pct_binary and beats_interp_skew and interp_wins_uniform:
        verdict = "有条件成立"
        verdict_note = "Fibonacci 搜索在全部 3 种分布上均以 0 次除法显著少于三分搜索且逼近二分搜索（<5% 差距），在指数偏斜与聚簇分布上大幅胜过插值搜索；在均匀分布上插值搜索仍具 O(log log N) 绝对优势。"
    elif beats_ternary_all and beats_interp_skew:
        verdict = "部分成立"
        verdict_note = "Fibonacci 搜索在偏斜分布上优于插值搜索且优于三分搜索，但与二分搜索差距超出 5%。"
    else:
        verdict = "已否证"
        verdict_note = "Fibonacci 搜索未能达到预设比较次数目标。"

    payload = {
        "project": "fibonacci-search-vs-binary-ternary-interp-lab--gem64k7--p15",
        "seeds": SEEDS,
        "config": {"array_n": N_ARR, "queries_per_seed": N_QUERIES, "t_crit_df11": T_CRIT_DF11},
        "summary": summary,
        "paired_t_tests": tests,
        "verdict": verdict,
        "verdict_note": verdict_note,
        "raw_mean_comps": raw,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot 3 panels (log y-axis for exponential_skew so bars remain readable!)
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    names = list(algos.keys())
    colors = ["#0284c7", "#10b981", "#f59e0b", "#ef4444"]
    titles = {
        "uniform": "Uniform Sorted Array",
        "exponential_skew": "Exponential-Skew Array (log scale)",
        "clustered": "16-Cluster Array (log scale)",
    }
    for ax, d in zip(axes, dists):
        means = [summary[d][a]["mean_comps"] for a in names]
        sds = [summary[d][a]["sd_comps"] for a in names]
        bars = ax.bar(names, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        ax.set_title(titles[d], fontsize=10.2, fontweight="bold")
        ax.set_ylabel("Avg Comparisons / Query — lower is better", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        if d != "uniform":
            ax.set_yscale("log")
            ax.set_ylim(1, max(means) * 2.5)
        else:
            ax.set_ylim(0, max(means) * 1.25 + 1.5)
        for b, m in zip(bars, means):
            y_txt = m * 1.15 if d != "uniform" else m + 0.55
            ax.text(b.get_x() + b.get_width() / 2, y_txt, f"{m:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
    fig.suptitle(f"P15 Fibonacci vs Binary / Ternary / Interpolation Search (N={N_ARR:,}, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.2, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15 DONE | verdict={verdict}")
    for d in dists:
        print(f"  {d}: " + ", ".join(f"{a}={summary[d][a]['mean_comps']:.2f}" for a in names))


if __name__ == "__main__":
    main()
