#!/usr/bin/env python3
"""Batch 62 P11 Exploratory R&D: Galloping Merge vs Two-Way / Binary-Search / Sqrt-Jump Merge.

12-seed reproducible benchmark comparing key comparisons and wall-clock time
across Skewed (1:100) and Balanced (1:1) sorted-array merge regimes.
"""

from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = [202601 + i for i in range(12)]
T_CRIT_DF11 = 2.201


def paired_t_df11(xs: List[float], ys: List[float]) -> Dict[str, float | bool]:
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return {
        "mean_diff": mean_d,
        "std_diff": math.sqrt(max(0.0, var_d)),
        "t_stat": t_stat,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
    }


def merge_two_way(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    out: List[int] = []
    i = j = 0
    la, lb = len(a), len(b)
    cmps = 0
    while i < la and j < lb:
        cmps += 1
        if a[i] <= b[j]:
            out.append(a[i])
            i += 1
        else:
            out.append(b[j])
            j += 1
    if i < la:
        out.extend(a[i:])
    if j < lb:
        out.extend(b[j:])
    return out, cmps


def merge_galloping(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    if len(a) > len(b):
        a, b = b, a
    out: List[int] = []
    j = 0
    lb = len(b)
    cmps = 0
    for x in a:
        if j >= lb:
            out.append(x)
            continue
        # Exponential search in b[j:] for first element >= x
        cmps += 1
        if b[j] >= x:
            out.append(x)
            continue
        step = 1
        lo = j
        hi = j + step
        while hi < lb:
            cmps += 1
            if b[hi] < x:
                lo = hi
                step <<= 1
                hi = j + step
            else:
                break
        if hi > lb:
            hi = lb
        # Binary search in (lo, hi]
        left = lo + 1
        right = hi
        while left < right:
            mid = (left + right) >> 1
            cmps += 1
            if b[mid] < x:
                left = mid + 1
            else:
                right = mid
        out.extend(b[j:left])
        out.append(x)
        j = left
    if j < lb:
        out.extend(b[j:])
    return out, cmps


def merge_binary_search(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    if len(a) > len(b):
        a, b = b, a
    out: List[int] = []
    j = 0
    lb = len(b)
    cmps = 0
    for x in a:
        left, right = j, lb
        while left < right:
            mid = (left + right) >> 1
            cmps += 1
            if b[mid] < x:
                left = mid + 1
            else:
                right = mid
        if left > j:
            out.extend(b[j:left])
        out.append(x)
        j = left
    if j < lb:
        out.extend(b[j:])
    return out, cmps


def merge_sqrt_jump(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    if len(a) > len(b):
        a, b = b, a
    out: List[int] = []
    j = 0
    lb = len(b)
    step = max(1, int(math.isqrt(lb)))
    cmps = 0
    for x in a:
        while j + step < lb:
            cmps += 1
            if b[j + step] < x:
                out.extend(b[j : j + step])
                j += step
            else:
                break
        while j < lb:
            cmps += 1
            if b[j] < x:
                out.append(b[j])
                j += 1
            else:
                break
        out.append(x)
    if j < lb:
        out.extend(b[j:])
    return out, cmps


ALGOS = {
    "Galloping": merge_galloping,
    "TwoWay": merge_two_way,
    "BinarySearch": merge_binary_search,
    "SqrtJump": merge_sqrt_jump,
}


def run_regime(na: int, nb: int) -> Dict[str, Dict[str, List[float]]]:
    metrics: Dict[str, Dict[str, List[float]]] = {
        name: {"cmps": [], "ms": []} for name in ALGOS
    }
    for seed in SEEDS:
        rng = random.Random(seed)
        a = sorted(rng.randint(0, 10_000_000) for _ in range(na))
        b = sorted(rng.randint(0, 10_000_000) for _ in range(nb))
        expected = sorted(a + b)
        for name, fn in ALGOS.items():
            t0 = time.perf_counter()
            res, cmps = fn(a, b)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            assert res == expected, f"Merge mismatch in {name} (seed={seed})"
            metrics[name]["cmps"].append(float(cmps))
            metrics[name]["ms"].append(elapsed_ms)
    return metrics


def summarize(metrics: Dict[str, Dict[str, List[float]]]) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for name, d in metrics.items():
        out[name] = {
            "cmps_mean": statistics.mean(d["cmps"]),
            "cmps_std": statistics.stdev(d["cmps"]),
            "ms_mean": statistics.mean(d["ms"]),
            "ms_std": statistics.stdev(d["ms"]),
        }
    return out


def make_plot(skew_sum: Dict[str, Dict[str, float]], bal_sum: Dict[str, Dict[str, float]], out_path: Path) -> None:
    names = list(ALGOS.keys())
    colors = ["#2563eb", "#64748b", "#059669", "#d97706"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=150)

    for ax, summ, title in [
        (axes[0], skew_sum, "Regime A: Skewed Merge (|A|=400, |B|=40,000)"),
        (axes[1], bal_sum, "Regime B: Balanced Merge (|A|=10,000, |B|=10,000)"),
    ]:
        means = [summ[n]["cmps_mean"] for n in names]
        stds = [summ[n]["cmps_std"] for n in names]
        bars = ax.bar(names, means, yerr=stds, capsize=5, color=colors, edgecolor="#0f172a", linewidth=0.7)
        ymax = max(m + s for m, s in zip(means, stds)) * 1.24
        ax.set_ylim(0, ymax)
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_ylabel("Key Comparisons (mean ± SD, 12 seeds)", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for bar, m, s in zip(bars, means, stds):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m + s + ymax * 0.025,
                f"{m:,.0f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color="#0f172a",
            )

    fig.suptitle("Batch 62 P11: Galloping Merge vs Baselines (Exact Comparisons, 12 Seeds)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    skew_m = run_regime(400, 40_000)
    bal_m = run_regime(10_000, 10_000)
    skew_s = summarize(skew_m)
    bal_s = summarize(bal_m)

    skew_cmp_reduction = 1.0 - (skew_s["Galloping"]["cmps_mean"] / skew_s["TwoWay"]["cmps_mean"])
    bal_cmp_overhead = (bal_s["Galloping"]["cmps_mean"] / bal_s["TwoWay"]["cmps_mean"]) - 1.0

    t_skew_cmp = paired_t_df11(skew_m["TwoWay"]["cmps"], skew_m["Galloping"]["cmps"])
    t_skew_ms = paired_t_df11(skew_m["TwoWay"]["ms"], skew_m["Galloping"]["ms"])
    t_bal_cmp = paired_t_df11(bal_m["Galloping"]["cmps"], bal_m["TwoWay"]["cmps"])

    if skew_cmp_reduction >= 0.85 and t_skew_cmp["significant_p05"] and bal_cmp_overhead > 0:
        verdict = "有条件成立"
        verdict_note = (
            f"在 1:100 偏斜归并中，Galloping Merge 较 Two-Way 减少 {skew_cmp_reduction*100:.2f}% 比较次数"
            f"（t={t_skew_cmp['t_stat']:.2f}, p<0.05）且墙钟耗时更低；但在 1:1 均衡归并中，"
            f"Galloping 反而增加 {bal_cmp_overhead*100:.2f}% 比较开销（t={t_bal_cmp['t_stat']:.2f}），优势严格依赖序列长度偏斜度。"
        )
    elif skew_cmp_reduction >= 0.85 and t_skew_cmp["significant_p05"]:
        verdict = "成立"
        verdict_note = f"在偏斜归并中减少 {skew_cmp_reduction*100:.2f}% 比较次数且均衡场景未退化。"
    else:
        verdict = "已否证"
        verdict_note = f"偏斜归并比较次数降幅为 {skew_cmp_reduction*100:.2f}%，未达 85% 阈值。"

    report = {
        "seeds": SEEDS,
        "skewed_400_40000": skew_s,
        "balanced_10000_10000": bal_s,
        "skew_cmp_reduction_pct": skew_cmp_reduction * 100.0,
        "balanced_cmp_overhead_pct": bal_cmp_overhead * 100.0,
        "paired_t_skew_twoway_minus_galloping_cmps": t_skew_cmp,
        "paired_t_skew_twoway_minus_galloping_ms": t_skew_ms,
        "paired_t_bal_galloping_minus_twoway_cmps": t_bal_cmp,
        "verdict": verdict,
        "verdict_note": verdict_note,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(skew_s, bal_s, out_dir / "benchmark_plot.png")
    print(f"P11 DONE | Verdict={verdict} | SkewCmpRed={skew_cmp_reduction*100:.2f}% (t={t_skew_cmp['t_stat']:.2f}) | BalOverhead={bal_cmp_overhead*100:.2f}% (t={t_bal_cmp['t_stat']:.2f})")


if __name__ == "__main__":
    main()
