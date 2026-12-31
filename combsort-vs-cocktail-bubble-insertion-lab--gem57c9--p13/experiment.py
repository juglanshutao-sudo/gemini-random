#!/usr/bin/env python3
"""P13 Exploratory R&D: Comb Sort vs Cocktail Shaker vs Bubble vs Insertion Sort."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5701, 5713))
N = 600
T_CRIT_DF11 = 2.201


def gen_array(regime: str, seed: int) -> List[int]:
    rng = random.Random(seed)
    if regime == "Random":
        arr = list(range(N))
        rng.shuffle(arr)
        return arr
    if regime == "Turtle-Heavy":
        # Mostly sorted body with 15% smallest elements placed at the very tail ("turtles")
        k = int(N * 0.15)
        tail = list(range(k))
        rng.shuffle(tail)
        body = list(range(k, N))
        # Add mild local noise to body
        for _ in range(N // 10):
            i = rng.randrange(len(body) - 1)
            body[i], body[i + 1] = body[i + 1], body[i]
        return body + tail
    if regime == "Nearly-Sorted":
        arr = list(range(N))
        for _ in range(int(N * 0.02)):
            i = rng.randrange(N - 1)
            arr[i], arr[i + 1] = arr[i + 1], arr[i]
        return arr
    raise ValueError(regime)


def comb_sort(arr: List[int]) -> Tuple[List[int], int]:
    a = arr[:]
    n = len(a)
    gap = n
    shrink = 1.3
    sorted_flag = False
    comps = 0
    while not sorted_flag:
        gap = int(gap / shrink)
        if gap <= 1:
            gap = 1
            sorted_flag = True
        for i in range(n - gap):
            comps += 1
            if a[i] > a[i + gap]:
                a[i], a[i + gap] = a[i + gap], a[i]
                sorted_flag = False
    return a, comps


def cocktail_sort(arr: List[int]) -> Tuple[List[int], int]:
    a = arr[:]
    start, end = 0, len(a) - 1
    comps = 0
    while start < end:
        new_end = start
        for i in range(start, end):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                new_end = i
        end = new_end
        if start >= end:
            break
        new_start = end
        for i in range(end - 1, start - 1, -1):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                new_start = i + 1
        start = new_start
    return a, comps


def bubble_sort(arr: List[int]) -> Tuple[List[int], int]:
    a = arr[:]
    n = len(a)
    comps = 0
    while n > 1:
        new_n = 0
        for i in range(n - 1):
            comps += 1
            if a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
                new_n = i + 1
        n = new_n
    return a, comps


def insertion_sort(arr: List[int]) -> Tuple[List[int], int]:
    a = arr[:]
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


def paired_t(a: List[float], b: List[float]) -> Dict[str, float]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": round(mean_d, 2),
        "std_diff": round(math.sqrt(max(0.0, var_d)), 2),
        "t_stat": round(t_stat, 3),
        "significant": abs(t_stat) > T_CRIT_DF11,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    regimes = ["Random", "Turtle-Heavy", "Nearly-Sorted"]
    algos = ["CombSort", "Cocktail", "Bubble", "Insertion"]
    runners = {
        "CombSort": comb_sort, "Cocktail": cocktail_sort,
        "Bubble": bubble_sort, "Insertion": insertion_sort,
    }
    res: Dict[str, Dict[str, List[float]]] = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for seed in SEEDS:
            arr = gen_array(r, seed)
            expected = sorted(arr)
            for a in algos:
                out, comps = runners[a](arr)
                assert out == expected, f"{a} sort failed on {r} seed={seed}"
                res[r][a].append(float(comps))

    summary = {}
    for r in regimes:
        summary[r] = {
            "mean_comparisons": {a: round(sum(res[r][a]) / len(SEEDS), 1) for a in algos},
            "std_comparisons": {
                a: round(math.sqrt(sum((v - sum(res[r][a]) / len(SEEDS)) ** 2 for v in res[r][a]) / (len(SEEDS) - 1)), 1)
                for a in algos
            },
            "tests": {
                "Comb_vs_Bubble": paired_t(res[r]["CombSort"], res[r]["Bubble"]),
                "Comb_vs_Cocktail": paired_t(res[r]["CombSort"], res[r]["Cocktail"]),
                "Insertion_vs_Comb": paired_t(res[r]["Insertion"], res[r]["CombSort"]),
            },
        }

    h_rand_comb = summary["Random"]["mean_comparisons"]["CombSort"] < 0.20 * summary["Random"]["mean_comparisons"]["Bubble"] and summary["Random"]["tests"]["Comb_vs_Bubble"]["significant"]
    h_turtle_comb = summary["Turtle-Heavy"]["mean_comparisons"]["CombSort"] < 0.20 * summary["Turtle-Heavy"]["mean_comparisons"]["Cocktail"] and summary["Turtle-Heavy"]["tests"]["Comb_vs_Cocktail"]["significant"]
    h_nearly_ins = summary["Nearly-Sorted"]["tests"]["Insertion_vs_Comb"]["mean_diff"] < 0 and summary["Nearly-Sorted"]["tests"]["Insertion_vs_Comb"]["significant"]

    verdict = "成立" if (h_rand_comb and h_turtle_comb and h_nearly_ins) else "有条件成立"
    payload = {
        "seeds": SEEDS,
        "array_size": N,
        "t_crit_df11_alpha005": T_CRIT_DF11,
        "checks": {
            "random_comb_80pct_fewer_than_bubble": h_rand_comb,
            "turtle_comb_80pct_fewer_than_cocktail": h_turtle_comb,
            "nearly_sorted_insertion_beats_comb": h_nearly_ins,
        },
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "benchmark_results.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.5, 5.2), dpi=140)
    x = list(range(len(regimes)))
    w = 0.19
    colors = ["#2563eb", "#f59e0b", "#ef4444", "#10b981"]
    for i, a in enumerate(algos):
        means = [summary[r]["mean_comparisons"][a] for r in regimes]
        stds = [summary[r]["std_comparisons"][a] for r in regimes]
        offs = [xi + (i - 1.5) * w for xi in x]
        bars = ax.bar(offs, means, width=w, yerr=stds, capsize=3, label=a, color=colors[i], edgecolor="#0f172a", linewidth=0.6)
        for b, m, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, (m + sd) * 1.09, f"{int(round(m)):,}", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(regimes, fontsize=10)
    ax.set_ylabel("Comparisons (Log Scale, Lower is Better)", fontsize=10)
    ax.set_title("Comb Sort vs Cocktail vs Bubble vs Insertion Sort (N=600, 12 Seeds)", fontsize=11, fontweight="bold")
    ax.set_ylim(200, max(summary[r]["mean_comparisons"][a] for r in regimes for a in algos) * 2.8)
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    ax.legend(frameon=True, loc="upper right")
    plt.tight_layout()
    plt.savefig(out_dir / "benchmark_plot.png")
    plt.close()
    print(f"P13 DONE | verdict={verdict} | checks={payload['checks']}")
    for r in regimes:
        print(f"  {r}: {summary[r]['mean_comparisons']}")


if __name__ == "__main__":
    main()
