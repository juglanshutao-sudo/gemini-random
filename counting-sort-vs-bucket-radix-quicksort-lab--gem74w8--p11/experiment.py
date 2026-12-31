#!/usr/bin/env python3
"""P11 Exploratory R&D: Counting Sort vs Bucket, LSD Radix, and Quicksort."""
import argparse
import json
import math
import os
import random
import statistics
import time
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [741101 + i * 37 for i in range(12)]
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
ALGORITHMS = ["counting_sort", "bucket_sort", "lsd_radix_sort", "quicksort"]


def counting_sort(arr: List[int]) -> Tuple[List[int], int]:
    if not arr:
        return [], 0
    if min(arr) < 0:
        raise ValueError("counting_sort requires non-negative integers")
    max_val = max(arr)
    counts = [0] * (max_val + 1)
    for x in arr:
        counts[x] += 1
    out = [0] * len(arr)
    idx = 0
    for val, c in enumerate(counts):
        if c:
            out[idx:idx + c] = [val] * c
            idx += c
    return out, (max_val + 1) + len(arr)


def bucket_sort(arr: List[int]) -> Tuple[List[int], int]:
    n = len(arr)
    if n <= 1:
        return list(arr), n
    if min(arr) < 0:
        raise ValueError("bucket_sort requires non-negative integers")
    max_val = max(arr)
    num_buckets = max(1, min(n, 256))
    buckets: List[List[int]] = [[] for _ in range(num_buckets)]
    scale = num_buckets / (max_val + 1)
    for x in arr:
        buckets[int(x * scale)].append(x)
    out: List[int] = []
    for b in buckets:
        if len(b) > 1:
            b.sort()
        out.extend(b)
    return out, num_buckets + n


def lsd_radix_sort(arr: List[int]) -> Tuple[List[int], int]:
    n = len(arr)
    if n <= 1:
        return list(arr), n
    if min(arr) < 0:
        raise ValueError("lsd_radix_sort requires non-negative integers")
    max_val = max(arr)
    cur = list(arr)
    base = 256
    shift = 0
    while (max_val >> shift) > 0:
        counts = [0] * base
        for x in cur:
            counts[(x >> shift) & 0xFF] += 1
        pos = 0
        for i in range(base):
            c = counts[i]
            counts[i] = pos
            pos += c
        nxt = [0] * n
        for x in cur:
            d = (x >> shift) & 0xFF
            nxt[counts[d]] = x
            counts[d] += 1
        cur = nxt
        shift += 8
    return cur, base + 2 * n


def quicksort(arr: List[int], seed: int) -> Tuple[List[int], int]:
    rng = random.Random(seed ^ 0x5A5A)
    a = list(arr)
    stack = [(0, len(a) - 1)]
    max_stack = 1
    while stack:
        lo, hi = stack.pop()
        while lo < hi:
            if hi - lo <= 16:
                for i in range(lo + 1, hi + 1):
                    key = a[i]
                    j = i - 1
                    while j >= lo and a[j] > key:
                        a[j + 1] = a[j]
                        j -= 1
                    a[j + 1] = key
                break
            piv_idx = rng.randint(lo, hi)
            pivot = a[piv_idx]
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
            if lt - lo < hi - gt:
                if gt + 1 < hi:
                    stack.append((gt + 1, hi))
                hi = lt - 1
            else:
                if lo < lt - 1:
                    stack.append((lo, lt - 1))
                lo = gt + 1
            if len(stack) > max_stack:
                max_stack = len(stack)
    return a, len(a) + max_stack * 2


def generate_dataset(regime: str, n: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "R1_SmallRange_K256":
        return [rng.randint(0, 255) for _ in range(n)]
    if regime == "R2_Skewed_PowerLaw_K4096":
        return [min(4095, int((rng.random() ** 3.2) * 4096)) for _ in range(n)]
    if regime == "R3_Sparse_WideRange_K500k":
        return [rng.randint(0, 500000) for _ in range(n)]
    raise ValueError(regime)


def paired_t_test(xs: List[float], ys: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if n > 1 else 0.0
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff_ms": round(mean_d, 4),
        "t_stat": round(t_stat, 3),
        "df": n - 1,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def run_benchmark(n: int = 12000) -> Dict:
    regimes = [
        "R1_SmallRange_K256",
        "R2_Skewed_PowerLaw_K4096",
        "R3_Sparse_WideRange_K500k",
    ]
    summary = {}
    for regime in regimes:
        per_algo_ms: Dict[str, List[float]] = {a: [] for a in ALGORITHMS}
        per_algo_mem: Dict[str, List[int]] = {a: [] for a in ALGORITHMS}
        for seed in SEEDS:
            data = generate_dataset(regime, n, seed)
            expected = sorted(data)
            for algo in ALGORITHMS:
                t0 = time.perf_counter()
                if algo == "counting_sort":
                    out, aux = counting_sort(data)
                elif algo == "bucket_sort":
                    out, aux = bucket_sort(data)
                elif algo == "lsd_radix_sort":
                    out, aux = lsd_radix_sort(data)
                else:
                    out, aux = quicksort(data, seed)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                assert out == expected, f"Sort mismatch in {regime}/{algo}/seed={seed}"
                per_algo_ms[algo].append(dt_ms)
                per_algo_mem[algo].append(aux)
        stats_block = {}
        for algo in ALGORITHMS:
            stats_block[algo] = {
                "mean_ms": round(statistics.mean(per_algo_ms[algo]), 3),
                "std_ms": round(statistics.stdev(per_algo_ms[algo]), 3),
                "aux_elements_mean": round(statistics.mean(per_algo_mem[algo]), 1),
            }
        paired = {}
        for base in ALGORITHMS[1:]:
            paired[f"counting_vs_{base}"] = paired_t_test(
                per_algo_ms["counting_sort"], per_algo_ms[base]
            )
        winner = min(ALGORITHMS, key=lambda a: stats_block[a]["mean_ms"])
        summary[regime] = {
            "stats": stats_block,
            "paired_t_tests": paired,
            "fastest": winner,
        }

    # Evaluate hypothesis: Counting Sort significantly beats all 3 baselines in all 3 regimes
    regimes_won_all = 0
    for r in regimes:
        pt = summary[r]["paired_t_tests"]
        if all(v["mean_diff_ms"] < 0 and v["significant_p05"] for v in pt.values()):
            regimes_won_all += 1
    if regimes_won_all == len(regimes):
        verdict = "成立"
    elif regimes_won_all >= 1:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    return {
        "project": "counting-sort-vs-bucket-radix-quicksort-lab--gem74w8--p11",
        "n_elements": n,
        "seeds": SEEDS,
        "hypothesis": "Counting Sort achieves significantly lower runtime than Bucket Sort, LSD Radix Sort, and 3-way Quicksort across all 3 integer regimes (K=256, K=4096 skewed, K=500k sparse).",
        "verdict": verdict,
        "regimes_counting_won_all": regimes_won_all,
        "regimes": summary,
    }


def make_plot(res: Dict, out_path: str) -> None:
    regimes = list(res["regimes"].keys())
    short_labels = ["R1: Small\n(K=256)", "R2: Skewed\n(K=4096)", "R3: Sparse\n(K=500k)"]
    colors = ["#2563eb", "#16a34a", "#ea580c", "#7c3aed"]
    names = ["Counting Sort", "Bucket Sort", "LSD Radix", "Quicksort"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.4), dpi=150)
    x = list(range(len(regimes)))
    w = 0.19
    for idx, algo in enumerate(ALGORITHMS):
        means = [res["regimes"][r]["stats"][algo]["mean_ms"] for r in regimes]
        stds = [res["regimes"][r]["stats"][algo]["std_ms"] for r in regimes]
        offs = [xi + (idx - 1.5) * w for xi in x]
        bars = ax1.bar(offs, means, width=w, yerr=stds, capsize=3, color=colors[idx], label=names[idx], alpha=0.9)
        for b, m, sd in zip(bars, means, stds):
            ax1.text(b.get_x() + b.get_width() / 2, m + sd + 0.35, f"{m:.1f}", ha="center", va="bottom", fontsize=7.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels(short_labels, fontsize=9.5)
    ax1.set_ylabel("Wall-Clock Runtime (ms, lower is better)", fontsize=10)
    ax1.set_title(f"Runtime Across 3 Regimes (n={res['n_elements']:,}, {len(res['seeds'])} Seeds, df=11, t_crit=2.201)", fontsize=10.5, fontweight="bold")
    ax1.set_ylim(0, ax1.get_ylim()[1] * 1.15)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(frameon=True, fontsize=8.5, loc="upper left")

    # Right panel: Auxiliary array footprint (log scale)
    for idx, algo in enumerate(ALGORITHMS):
        mems = [res["regimes"][r]["stats"][algo]["aux_elements_mean"] / 1000.0 for r in regimes]
        offs = [xi + (idx - 1.5) * w for xi in x]
        ax2.bar(offs, mems, width=w, color=colors[idx], label=names[idx], alpha=0.9)
    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short_labels, fontsize=9.5)
    ax2.set_ylabel("Auxiliary Elements (thousands, log scale)", fontsize=10)
    ax2.set_title("Auxiliary Memory Footprint vs Key Range K", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"P11 Counting Sort vs Baselines — Verdict: {VERDICT_EN.get(res['verdict'], res['verdict'])} (df=11, t_crit=2.201)", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=12000)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    n = 2000 if args.self_test else args.n
    res = run_benchmark(n=n)
    if args.self_test:
        print(f"P11 SELF-TEST PASS: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} regimes={len(res['regimes'])}")
        return
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(here, "benchmark_plot.png"))
    print(f"P11 BENCHMARK DONE: verdict={VERDICT_EN.get(res['verdict'], res['verdict'])} won_all={res['regimes_counting_won_all']}/3")
    for r, blk in res["regimes"].items():
        s = blk["stats"]
        print(f"  {r}: fast={blk['fastest']} | count={s['counting_sort']['mean_ms']}ms bucket={s['bucket_sort']['mean_ms']}ms radix={s['lsd_radix_sort']['mean_ms']}ms qsort={s['quicksort']['mean_ms']}ms")


if __name__ == "__main__":
    main()
