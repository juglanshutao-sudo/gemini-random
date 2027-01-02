#!/usr/bin/env python3
"""
Exploratory R&D Experiment (P11, V3):
Strand Sort vs. Top-Down Merge Sort, Insertion Sort, and Natural Merge Sort
12-seed reproducible benchmark with exact comparison counts, median-of-5 wall-clock ms,
paired t-tests (df=11, t_crit=2.201), raw per-seed logs, and safe log-scale error bars.
"""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(202701, 202713))
T_CRIT_DF11 = 2.201
TIMING_REPEATS = 5

def strand_sort(arr):
    comps = 0
    ip = list(arr)
    op = []
    while ip:
        sub = [ip[0]]
        rem = []
        for x in ip[1:]:
            comps += 1
            if x >= sub[-1]:
                sub.append(x)
            else:
                rem.append(x)
        ip = rem
        merged = []
        i = j = 0
        while i < len(op) and j < len(sub):
            comps += 1
            if op[i] <= sub[j]:
                merged.append(op[i]); i += 1
            else:
                merged.append(sub[j]); j += 1
        merged.extend(op[i:])
        merged.extend(sub[j:])
        op = merged
    return op, comps

def merge_sort(arr):
    comps = [0]
    def _ms(a):
        if len(a) <= 1:
            return list(a)
        mid = len(a) // 2
        L = _ms(a[:mid])
        R = _ms(a[mid:])
        out = []
        i = j = 0
        while i < len(L) and j < len(R):
            comps[0] += 1
            if L[i] <= R[j]:
                out.append(L[i]); i += 1
            else:
                out.append(R[j]); j += 1
        out.extend(L[i:]); out.extend(R[j:])
        return out
    return _ms(arr), comps[0]

def insertion_sort(arr):
    a = list(arr)
    comps = 0
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0:
            comps += 1
            if a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            else:
                break
        a[j + 1] = key
    return a, comps

def natural_merge_sort(arr):
    a = list(arr)
    n = len(a)
    comps = 0
    if n <= 1:
        return a, 0
    runs = []
    i = 0
    while i < n:
        start = i
        i += 1
        while i < n:
            comps += 1
            if a[i] >= a[i - 1]:
                i += 1
            else:
                break
        runs.append(a[start:i])
    while len(runs) > 1:
        nxt = []
        for k in range(0, len(runs), 2):
            if k + 1 == len(runs):
                nxt.append(runs[k])
                continue
            L, R = runs[k], runs[k + 1]
            m = []
            x = y = 0
            while x < len(L) and y < len(R):
                comps += 1
                if L[x] <= R[y]:
                    m.append(L[x]); x += 1
                else:
                    m.append(R[y]); y += 1
            m.extend(L[x:]); m.extend(R[y:])
            nxt.append(m)
        runs = nxt
    return runs[0], comps

def make_workload(kind, n, seed):
    rng = random.Random(seed)
    if kind == "interleaved_runs":
        runs = [sorted(rng.randint(0, 100000) for _ in range(n // 3)) for _ in range(3)]
        arr = []
        for idx in range(n // 3):
            for r in runs:
                arr.append(r[idx])
        return arr
    elif kind == "uniform_random":
        return [rng.randint(0, 100000) for _ in range(n)]
    elif kind == "nearly_reverse_sorted":
        base = list(range(n, 0, -1))
        for _ in range(15):
            i, j = rng.randrange(n), rng.randrange(n)
            base[i], base[j] = base[j], base[i]
        return base
    raise ValueError(kind)

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    mean_d = statistics.mean(diffs)
    var_d = statistics.variance(diffs) if len(diffs) > 1 else 0.0
    if var_d <= 1e-18:
        t_stat = float("inf") if mean_d > 0 else (float("-inf") if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(diffs))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11}

def measure_median_ms(fn, arr):
    out, comps = fn(arr)  # warmup
    times = []
    for _ in range(TIMING_REPEATS):
        t0 = time.perf_counter()
        out2, comps2 = fn(arr)
        times.append((time.perf_counter() - t0) * 1000.0)
        assert out2 == out and comps2 == comps
    return out, comps, statistics.median(times)

def safe_log_yerr(vals, errs):
    lo = [min(sd, m * 0.65) for m, sd in zip(vals, errs)]
    return [lo, errs]

def main():
    n = 900
    algos = {
        "strand_sort": strand_sort,
        "merge_sort": merge_sort,
        "insertion_sort": insertion_sort,
        "natural_merge_sort": natural_merge_sort,
    }
    workloads = ["interleaved_runs", "uniform_random", "nearly_reverse_sorted"]
    summary = {}
    raw = {}
    for wl in workloads:
        raw[wl] = {k: {"comps": [], "ms": []} for k in algos}
        for seed in SEEDS:
            arr = make_workload(wl, n, seed)
            expected = sorted(arr)
            for name, fn in algos.items():
                out, c, dt = measure_median_ms(fn, arr)
                assert out == expected, f"{name} failed correctness on {wl}"
                raw[wl][name]["comps"].append(c)
                raw[wl][name]["ms"].append(round(dt, 4))
        summary[wl] = {}
        for name in algos:
            summary[wl][name] = {
                "comps_mean": round(statistics.mean(raw[wl][name]["comps"]), 2),
                "comps_std": round(statistics.stdev(raw[wl][name]["comps"]), 2),
                "ms_mean": round(statistics.mean(raw[wl][name]["ms"]), 3),
                "ms_std": round(statistics.stdev(raw[wl][name]["ms"]), 3),
            }

    tests = {
        "interleaved_merge_minus_strand_comps": paired_t(
            raw["interleaved_runs"]["merge_sort"]["comps"],
            raw["interleaved_runs"]["strand_sort"]["comps"],
        ),
        "interleaved_insertion_minus_strand_comps": paired_t(
            raw["interleaved_runs"]["insertion_sort"]["comps"],
            raw["interleaved_runs"]["strand_sort"]["comps"],
        ),
        "interleaved_natural_minus_strand_comps": paired_t(
            raw["interleaved_runs"]["natural_merge_sort"]["comps"],
            raw["interleaved_runs"]["strand_sort"]["comps"],
        ),
        "random_strand_minus_merge_comps": paired_t(
            raw["uniform_random"]["strand_sort"]["comps"],
            raw["uniform_random"]["merge_sort"]["comps"],
        ),
    }

    strand_beats_merge_interleaved = (
        tests["interleaved_merge_minus_strand_comps"]["mean_diff"] > 0
        and tests["interleaved_merge_minus_strand_comps"]["significant"]
    )
    strand_beats_ins_interleaved = (
        tests["interleaved_insertion_minus_strand_comps"]["mean_diff"] > 0
        and tests["interleaved_insertion_minus_strand_comps"]["significant"]
    )
    strand_worse_random = (
        tests["random_strand_minus_merge_comps"]["mean_diff"] > 0
        and tests["random_strand_minus_merge_comps"]["significant"]
    )
    if strand_beats_merge_interleaved and strand_beats_ins_interleaved and strand_worse_random:
        verdict = "有条件成立"
    elif strand_beats_ins_interleaved and strand_worse_random:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    result = {
        "project": "strand-sort-vs-merge-insertion-timsort-lab--gem112j9--p11",
        "n": n,
        "seeds": SEEDS,
        "timing_repeats_median": TIMING_REPEATS,
        "t_crit_df11": T_CRIT_DF11,
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests": tests,
        "raw_per_seed": raw,
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    names = ["Strand", "Merge", "Insertion", "Natural Merge"]
    keys = ["strand_sort", "merge_sort", "insertion_sort", "natural_merge_sort"]
    colors = ["#0284c7", "#16a34a", "#dc2626", "#9333ea"]
    x = list(range(len(workloads)))
    w = 0.19
    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["comps_mean"] for wl in workloads]
        errs = [summary[wl][k]["comps_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[0].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Interleaved\n3-Runs", "Uniform\nRandom", "Nearly Reverse\n(15 Swaps)"])
    axes[0].set_ylabel("Element Comparisons (log scale, n=900)")
    axes[0].set_title("Comparison Counts Across Workloads (12 Seeds)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8)

    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["ms_mean"] for wl in workloads]
        errs = [summary[wl][k]["ms_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[1].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Interleaved\n3-Runs", "Uniform\nRandom", "Nearly Reverse\n(15 Swaps)"])
    axes[1].set_ylabel("Median-of-5 Runtime (ms, log scale)")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    axes[1].set_title(f"Runtime Comparison | {verdict_en}")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].legend(fontsize=8)

    fig.suptitle("P11: Strand Sort vs Merge, Insertion & Natural Merge Sort (12 Seeds, n=900)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11 V3 DONE | verdict={verdict}")
    for wl in workloads:
        print(f"  {wl}: " + ", ".join(f"{k}={summary[wl][k]['comps_mean']} ({summary[wl][k]['ms_mean']}ms)" for k in keys))

if __name__ == "__main__":
    main()
