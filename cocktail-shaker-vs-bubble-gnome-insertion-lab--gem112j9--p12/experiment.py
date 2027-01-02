#!/usr/bin/env python3
"""
Exploratory R&D Experiment (P12, V3):
Cocktail Shaker Sort vs. Bubble Sort, Gnome Sort, and Insertion Sort
on Turtle-Heavy, Uniform Random, and K-Swapped workloads (12 seeds, n=500)
with median-of-5 wall-clock ms, safe log-scale error bars, and raw per-seed logs.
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

def cocktail_shaker(arr):
    a = list(arr)
    n = len(a)
    comps = swaps = 0
    start, end = 0, n - 1
    while start < end:
        new_end = start
        for i in range(start, end):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                swaps += 1
                new_end = i
        end = new_end
        if start >= end:
            break
        new_start = end
        for i in range(end - 1, start - 1, -1):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                swaps += 1
                new_start = i + 1
        start = new_start
    return a, comps, swaps

def bubble_sort(arr):
    a = list(arr)
    n = len(a)
    comps = swaps = 0
    end = n - 1
    while end > 0:
        new_end = 0
        for i in range(end):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                swaps += 1
                new_end = i
        end = new_end
    return a, comps, swaps

def gnome_sort(arr):
    a = list(arr)
    n = len(a)
    comps = swaps = 0
    i = 1
    while i < n:
        comps += 1
        if a[i] >= a[i - 1]:
            i += 1
        else:
            a[i], a[i - 1] = a[i - 1], a[i]
            swaps += 1
            i = i - 1 if i > 1 else 1
    return a, comps, swaps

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

def make_workload(kind, n, seed):
    rng = random.Random(seed)
    if kind == "turtle_tail":
        base = list(range(12, n))
        turtles = list(range(12))
        rng.shuffle(turtles)
        arr = base + turtles
        for _ in range(8):
            idx = rng.randrange(n - 1)
            arr[idx], arr[idx + 1] = arr[idx + 1], arr[idx]
        return arr
    elif kind == "uniform_random":
        return [rng.randint(0, 100000) for _ in range(n)]
    elif kind == "k_swapped":
        arr = list(range(n))
        for _ in range(25):
            i = rng.randrange(n)
            j = min(n - 1, max(0, i + rng.randint(-15, 15)))
            arr[i], arr[j] = arr[j], arr[i]
        return arr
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
    out, comps, moves = fn(arr)
    times = []
    for _ in range(TIMING_REPEATS):
        t0 = time.perf_counter()
        out2, c2, m2 = fn(arr)
        times.append((time.perf_counter() - t0) * 1000.0)
        assert out2 == out and c2 == comps and m2 == moves
    return out, comps, moves, statistics.median(times)

def safe_log_yerr(vals, errs):
    lo = [min(sd, m * 0.65) for m, sd in zip(vals, errs)]
    return [lo, errs]

def main():
    n = 500
    algos = {
        "cocktail_shaker": cocktail_shaker,
        "bubble_sort": bubble_sort,
        "gnome_sort": gnome_sort,
        "insertion_sort": insertion_sort,
    }
    workloads = ["turtle_tail", "uniform_random", "k_swapped"]
    raw = {}
    summary = {}
    for wl in workloads:
        raw[wl] = {k: {"comps": [], "swaps_or_shifts": [], "ms": []} for k in algos}
        for seed in SEEDS:
            arr = make_workload(wl, n, seed)
            expected = sorted(arr)
            for name, fn in algos.items():
                out, c, s, dt = measure_median_ms(fn, arr)
                assert out == expected, f"{name} failed on {wl}"
                raw[wl][name]["comps"].append(c)
                raw[wl][name]["swaps_or_shifts"].append(s)
                raw[wl][name]["ms"].append(round(dt, 4))
        summary[wl] = {}
        for name in algos:
            summary[wl][name] = {
                "comps_mean": round(statistics.mean(raw[wl][name]["comps"]), 2),
                "comps_std": round(statistics.stdev(raw[wl][name]["comps"]), 2),
                "swaps_or_shifts_mean": round(statistics.mean(raw[wl][name]["swaps_or_shifts"]), 2),
                "ms_mean": round(statistics.mean(raw[wl][name]["ms"]), 3),
                "ms_std": round(statistics.stdev(raw[wl][name]["ms"]), 3),
            }

    tests = {
        "turtle_bubble_minus_cocktail_comps": paired_t(
            raw["turtle_tail"]["bubble_sort"]["comps"],
            raw["turtle_tail"]["cocktail_shaker"]["comps"],
        ),
        "turtle_cocktail_minus_insertion_comps": paired_t(
            raw["turtle_tail"]["cocktail_shaker"]["comps"],
            raw["turtle_tail"]["insertion_sort"]["comps"],
        ),
        "random_bubble_minus_cocktail_comps": paired_t(
            raw["uniform_random"]["bubble_sort"]["comps"],
            raw["uniform_random"]["cocktail_shaker"]["comps"],
        ),
    }

    red_pct = (
        100.0
        * (summary["turtle_tail"]["bubble_sort"]["comps_mean"] - summary["turtle_tail"]["cocktail_shaker"]["comps_mean"])
        / summary["turtle_tail"]["bubble_sort"]["comps_mean"]
    )
    ins_beats_cocktail = (
        tests["turtle_cocktail_minus_insertion_comps"]["mean_diff"] > 0
        and tests["turtle_cocktail_minus_insertion_comps"]["significant"]
    )
    if red_pct > 25.0 and tests["turtle_bubble_minus_cocktail_comps"]["significant"] and ins_beats_cocktail:
        verdict = "有条件成立"
    elif red_pct > 10.0 and tests["turtle_bubble_minus_cocktail_comps"]["significant"]:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).resolve().parent
    result = {
        "project": "cocktail-shaker-vs-bubble-gnome-insertion-lab--gem112j9--p12",
        "n": n,
        "seeds": SEEDS,
        "timing_repeats_median": TIMING_REPEATS,
        "t_crit_df11": T_CRIT_DF11,
        "metric_note": "swaps_or_shifts_mean records adjacent swaps for Cocktail/Bubble/Gnome and element shifts for Insertion Sort.",
        "turtle_comp_reduction_pct": round(red_pct, 2),
        "verdict": verdict,
        "summary": summary,
        "paired_t_tests": tests,
        "raw_per_seed": raw,
    }
    (out_dir / "results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=150)
    names = ["Cocktail", "Bubble", "Gnome", "Insertion"]
    keys = ["cocktail_shaker", "bubble_sort", "gnome_sort", "insertion_sort"]
    colors = ["#0284c7", "#f59e0b", "#8b5cf6", "#16a34a"]
    x = list(range(len(workloads)))
    w = 0.19
    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["comps_mean"] for wl in workloads]
        errs = [summary[wl][k]["comps_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[0].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[0].set_yscale("log")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Turtle Tail", "Uniform Random", "K-Swapped"])
    axes[0].set_ylabel("Element Comparisons (log scale, n=500)")
    axes[0].set_title(f"Comparisons (Turtle Reduction: {red_pct:.1f}%)")
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)
    axes[0].legend(fontsize=8)

    for idx, (lbl, k, col) in enumerate(zip(names, keys, colors)):
        vals = [summary[wl][k]["ms_mean"] for wl in workloads]
        errs = [summary[wl][k]["ms_std"] for wl in workloads]
        pos = [xi + (idx - 1.5) * w for xi in x]
        axes[1].bar(pos, vals, width=w, yerr=safe_log_yerr(vals, errs), capsize=3, label=lbl, color=col, alpha=0.88)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(["Turtle Tail", "Uniform Random", "K-Swapped"])
    axes[1].set_ylabel("Median-of-5 Runtime (ms, log scale)")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    axes[1].set_title(f"Runtime Comparison | {verdict_en}")
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)
    axes[1].legend(fontsize=8)

    fig.suptitle("P12: Cocktail Shaker vs Bubble, Gnome & Insertion Sort (12 Seeds, n=500)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P12 V3 DONE | verdict={verdict} | turtle_reduction={red_pct:.2f}%")
    for wl in workloads:
        print(f"  {wl}: " + ", ".join(f"{k}={summary[wl][k]['comps_mean']} ({summary[wl][k]['ms_mean']}ms)" for k in keys))

if __name__ == "__main__":
    main()
