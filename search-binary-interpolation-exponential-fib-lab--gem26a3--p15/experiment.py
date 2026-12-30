#!/usr/bin/env python3
"""
Exploratory Lab P15: Sorted Array Search Algorithms (Binary vs Interpolation vs Exponential vs Fibonacci).
Evaluates mean array probes per query across 12 fixed seeds on N=60,000 sorted arrays under:
(1) Uniform integer distribution and (2) Cubic/Clustered non-uniform integer distribution.
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [1511 + i * 31 for i in range(12)]
N_ARR = 60000
Q_QUERIES = 3000


def search_binary(arr: List[int], target: int) -> Tuple[int, int]:
    lo, hi = 0, len(arr) - 1
    probes = 0
    while lo <= hi:
        mid = (lo + hi) >> 1
        probes += 1
        v = arr[mid]
        if v == target:
            return mid, probes
        if v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, probes


def search_interpolation(arr: List[int], target: int) -> Tuple[int, int]:
    lo, hi = 0, len(arr) - 1
    probes = 0
    while lo <= hi and arr[lo] <= target <= arr[hi]:
        if arr[lo] == arr[hi]:
            probes += 1
            return (lo if arr[lo] == target else -1), probes
        pos = lo + ((target - arr[lo]) * (hi - lo)) // (arr[hi] - arr[lo])
        probes += 1
        v = arr[pos]
        if v == target:
            return pos, probes
        if v < target:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1, probes


def search_exponential(arr: List[int], target: int) -> Tuple[int, int]:
    n = len(arr)
    probes = 1
    if arr[0] == target:
        return 0, probes
    bound = 1
    while bound < n:
        probes += 1
        if arr[bound] >= target:
            break
        bound <<= 1
    lo = bound >> 1
    hi = min(bound, n - 1)
    while lo <= hi:
        mid = (lo + hi) >> 1
        probes += 1
        v = arr[mid]
        if v == target:
            return mid, probes
        if v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, probes


def search_fibonacci(arr: List[int], target: int) -> Tuple[int, int]:
    n = len(arr)
    fib2, fib1 = 0, 1
    fib = fib2 + fib1
    while fib < n:
        fib2, fib1 = fib1, fib
        fib = fib2 + fib1
    offset = -1
    probes = 0
    while fib > 1:
        i = min(offset + fib2, n - 1)
        probes += 1
        v = arr[i]
        if v < target:
            fib, fib1 = fib1, fib2
            fib2 = fib - fib1
            offset = i
        elif v > target:
            fib = fib2
            fib1 = fib1 - fib2
            fib2 = fib - fib1
        else:
            return i, probes
    if fib1 and offset + 1 < n:
        probes += 1
        if arr[offset + 1] == target:
            return offset + 1, probes
    return -1, probes


def gen_dataset(seed: int, cubic: bool) -> Tuple[List[int], List[int]]:
    rng = np.random.default_rng(seed)
    if cubic:
        # Strongly skewed cubic distribution (dense near 0, sparse near top)
        u = rng.random(N_ARR)
        arr = np.sort((u ** 3 * 10_000_000_000).astype(np.int64)).tolist()
    else:
        arr = np.sort(rng.integers(0, 1_000_000_000, size=N_ARR, dtype=np.int64)).tolist()
    q_idx = rng.integers(0, N_ARR, size=Q_QUERIES)
    queries = [arr[int(i)] for i in q_idx]
    return arr, queries


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {
        "Binary": search_binary,
        "Interpolation": search_interpolation,
        "Exponential": search_exponential,
        "Fibonacci": search_fibonacci,
    }
    gc.collect()
    probes_raw = {"uniform": {a: [] for a in algos}, "cubic": {a: [] for a in algos}}

    for s in SEEDS:
        for wname, is_c in (("uniform", False), ("cubic", True)):
            arr, queries = gen_dataset(s, is_c)
            for aname, afn in algos.items():
                tot = 0
                for q in queries:
                    idx, pr = afn(arr, q)
                    assert idx >= 0 and arr[idx] == q
                    tot += pr
                probes_raw[wname][aname].append(tot / len(queries))

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in probes_raw:
        summary[wname] = {}
        for aname in algos:
            arr = np.array(probes_raw[wname][aname], dtype=np.float64)
            summary[wname][aname] = {
                "probes_mean": round(float(arr.mean()), 3),
                "probes_std": round(float(arr.std(ddof=1)), 3),
            }

    bin_u = summary["uniform"]["Binary"]["probes_mean"]
    int_u = summary["uniform"]["Interpolation"]["probes_mean"]
    bin_c = summary["cubic"]["Binary"]["probes_mean"]
    int_c = summary["cubic"]["Interpolation"]["probes_mean"]

    h1_interp_cuts_40pct_uniform = (bin_u - int_u) / bin_u >= 0.40
    h2_interp_beats_binary_cubic = int_c < bin_c

    checks = {
        "H1_interpolation_cuts_40pct_probes_uniform": h1_interp_cuts_40pct_uniform,
        "H2_interpolation_beats_binary_cubic": h2_interp_beats_binary_cubic,
        "uniform_probe_reduction_pct": round((bin_u - int_u) / bin_u * 100.0, 2),
        "cubic_interp_to_binary_ratio": round(int_c / bin_c, 2),
    }

    if h1_interp_cuts_40pct_uniform and h2_interp_beats_binary_cubic:
        verdict, verdict_en = "成立", "Supported"
    elif h1_interp_cuts_40pct_uniform or h2_interp_beats_binary_cubic:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "Sorted Array Search (N=60k): Binary vs Interpolation vs Exponential vs Fibonacci",
        "seeds": SEEDS,
        "parameters": {"n_elements": N_ARR, "q_queries": Q_QUERIES},
        "hypothesis": "Interpolation Search cuts probes by >=40% vs Binary Search on Uniform sorted arrays AND continues to beat Binary Search on Cubic non-uniform arrays.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["Binary", "Interpolation", "Exponential", "Fibonacci"]
    colors = ["#2563eb", "#059669", "#f59e0b", "#64748b"]

    for ax, (wkey, wtitle) in zip(axes, [("uniform", "Uniform Sorted Array (N=60,000)"), ("cubic", "Cubic Skewed Array (N=60,000)")]):
        means = [summary[wkey][n]["probes_mean"] for n in names]
        stds = [summary[wkey][n]["probes_std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Mean Array Probes per Query (Lower is Better)", fontsize=9.5)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + max(means) * 0.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + max(means) * 0.03, f"{m:.1f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"Sorted Search 12-Seed Benchmark (N={N_ARR}, Q={Q_QUERIES}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    arr = [2, 5, 8, 12, 19, 25, 33, 41]
    for fn in (search_binary, search_interpolation, search_exponential, search_fibonacci):
        idx, pr = fn(arr, 19)
        assert idx == 4 and pr >= 1
        idx2, _ = fn(arr, 20)
        assert idx2 == -1
    print("[PASS] P15 sorted search self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P15 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
