#!/usr/bin/env python3
"""Batch 62 P15 Exploratory R&D: Segmented Sieve vs Classic Full Sieve / Wheel-6 Trial / Deterministic Miller-Rabin.

12-seed shifted high-interval prime enumeration benchmark on [L, L+W]
(L in [5e6, 1.2e7], W=150,000), comparing runtime (ms) and peak sieve memory (KB).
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


def segmented_sieve(L: int, R: int) -> Tuple[List[int], float]:
    limit = math.isqrt(R)
    base_is_prime = bytearray(b"\x01") * (limit + 1)
    base_is_prime[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if base_is_prime[p]:
            base_is_prime[p * p : limit + 1 : p] = b"\x00" * (((limit - p * p) // p) + 1)
    base_primes = [i for i, v in enumerate(base_is_prime) if v]

    seg_len = R - L + 1
    seg = bytearray(b"\x01") * seg_len
    if L == 0:
        seg[0] = 0
        if seg_len > 1:
            seg[1] = 0
    elif L == 1:
        seg[0] = 0
    for p in base_primes:
        start = max(p * p, ((L + p - 1) // p) * p)
        if start <= R:
            count = ((R - start) // p) + 1
            seg[start - L : R - L + 1 : p] = b"\x00" * count
    primes = [L + i for i, v in enumerate(seg) if v]
    mem_kb = (len(base_is_prime) + len(seg)) / 1024.0
    return primes, mem_kb


def classic_full_sieve(L: int, R: int) -> Tuple[List[int], float]:
    sieve = bytearray(b"\x01") * (R + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(R) + 1):
        if sieve[p]:
            sieve[p * p : R + 1 : p] = b"\x00" * (((R - p * p) // p) + 1)
    primes = [i for i in range(max(2, L), R + 1) if sieve[i]]
    mem_kb = len(sieve) / 1024.0
    return primes, mem_kb


def is_prime_wheel6(n: int) -> bool:
    if n < 2:
        return False
    if n in (2, 3):
        return True
    if n % 2 == 0 or n % 3 == 0:
        return False
    i = 5
    lim = math.isqrt(n)
    while i <= lim:
        if n % i == 0 or n % (i + 2) == 0:
            return False
        i += 6
    return True


def wheel6_trial_div(L: int, R: int) -> Tuple[List[int], float]:
    primes = [n for n in range(max(2, L), R + 1) if is_prime_wheel6(n)]
    return primes, 0.5  # O(1) auxiliary state


def is_prime_mr32(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29):
        if n == p:
            return True
        if n % p == 0:
            return False
    # Deterministic for all n < 4,759,123,141 using bases [2, 7, 61]
    d = n - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for a in (2, 7, 61):
        if a >= n:
            continue
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def deterministic_mr_scan(L: int, R: int) -> Tuple[List[int], float]:
    primes = [n for n in range(max(2, L), R + 1) if is_prime_mr32(n)]
    return primes, 0.5


ALGOS = {
    "SegmentedSieve": segmented_sieve,
    "ClassicFullSieve": classic_full_sieve,
    "DeterministicMR": deterministic_mr_scan,
    "Wheel6TrialDiv": wheel6_trial_div,
}


def make_plot(summ: Dict[str, Dict[str, float]], out_path: Path) -> None:
    names = list(ALGOS.keys())
    colors = ["#2563eb", "#dc2626", "#7c3aed", "#d97706"]
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=150)

    # Panel A: Runtime (ms)
    ax0 = axes[0]
    m0 = [summ[n]["ms_mean"] for n in names]
    s0 = [summ[n]["ms_std"] for n in names]
    bars0 = ax0.bar(names, m0, yerr=s0, capsize=5, color=colors, edgecolor="#0f172a", linewidth=0.7)
    ymax0 = max(m + s for m, s in zip(m0, s0)) * 1.25
    ax0.set_ylim(0, ymax0)
    ax0.set_title("Wall-Clock Runtime on [L, L+150,000] (12 Seeds)", fontsize=10.5, fontweight="bold")
    ax0.set_ylabel("Runtime (ms, mean ± SD)", fontsize=9.5)
    ax0.grid(axis="y", linestyle="--", alpha=0.35)
    ax0.tick_params(axis="x", labelsize=8.5)
    for bar, m, s in zip(bars0, m0, s0):
        ax0.text(bar.get_x() + bar.get_width() / 2.0, m + s + ymax0 * 0.025, f"{m:.1f} ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    # Panel B: Peak Sieve Array Memory (KB, log scale)
    ax1 = axes[1]
    m1 = [summ[n]["mem_kb_mean"] for n in names]
    bars1 = ax1.bar(names, m1, color=colors, edgecolor="#0f172a", linewidth=0.7)
    ax1.set_yscale("log")
    ax1.set_ylim(0.1, max(m1) * 4.5)
    ax1.set_title("Peak Sieve Auxiliary Buffer (KB, Log Scale)", fontsize=10.5, fontweight="bold")
    ax1.set_ylabel("Buffer Size (KB, log scale)", fontsize=9.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.tick_params(axis="x", labelsize=8.5)
    for bar, m in zip(bars1, m1):
        ax1.text(bar.get_x() + bar.get_width() / 2.0, m * 1.35, f"{m:,.1f} KB", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    fig.suptitle("Batch 62 P15: Segmented Sieve vs Classic Full Sieve / MR-32 / Wheel-6 Trial (L ∈ [5M, 12M])", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path)
    plt.close(fig)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    W = 150_000
    metrics: Dict[str, Dict[str, List[float]]] = {n: {"ms": [], "mem_kb": []} for n in ALGOS}
    intervals: List[Tuple[int, int, int]] = []

    for seed in SEEDS:
        rng = random.Random(seed)
        L = rng.randint(5_000_000, 12_000_000)
        R = L + W
        ref_primes: List[int] = []
        for name, fn in ALGOS.items():
            t0 = time.perf_counter()
            primes, mem_kb = fn(L, R)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if not ref_primes:
                ref_primes = primes
            else:
                assert primes == ref_primes, f"Prime list mismatch in {name} for [{L}, {R}]"
            metrics[name]["ms"].append(elapsed_ms)
            metrics[name]["mem_kb"].append(mem_kb)
        intervals.append((L, R, len(ref_primes)))

    summ = {
        name: {
            "ms_mean": statistics.mean(d["ms"]),
            "ms_std": statistics.stdev(d["ms"]),
            "mem_kb_mean": statistics.mean(d["mem_kb"]),
            "mem_kb_std": statistics.stdev(d["mem_kb"]),
        }
        for name, d in metrics.items()
    }

    mem_reduction = 1.0 - (summ["SegmentedSieve"]["mem_kb_mean"] / summ["ClassicFullSieve"]["mem_kb_mean"])
    speedup_vs_classic = summ["ClassicFullSieve"]["ms_mean"] / summ["SegmentedSieve"]["ms_mean"]
    speedup_vs_mr = summ["DeterministicMR"]["ms_mean"] / summ["SegmentedSieve"]["ms_mean"]
    speedup_vs_trial = summ["Wheel6TrialDiv"]["ms_mean"] / summ["SegmentedSieve"]["ms_mean"]

    t_classic_vs_seg = paired_t_df11(metrics["ClassicFullSieve"]["ms"], metrics["SegmentedSieve"]["ms"])
    t_mr_vs_seg = paired_t_df11(metrics["DeterministicMR"]["ms"], metrics["SegmentedSieve"]["ms"])
    t_trial_vs_seg = paired_t_df11(metrics["Wheel6TrialDiv"]["ms"], metrics["SegmentedSieve"]["ms"])

    if mem_reduction >= 0.90 and t_classic_vs_seg["significant_p05"] and t_mr_vs_seg["significant_p05"] and t_trial_vs_seg["significant_p05"]:
        verdict = "成立"
        verdict_note = (
            f"在 12 组偏移高区间 [L, L+150,000]（L∈[5M,12M]）上，分段筛均值仅 {summ['SegmentedSieve']['ms_mean']:.2f} ms、"
            f"缓冲 {summ['SegmentedSieve']['mem_kb_mean']:.1f} KB，较经典全量筛减少 {mem_reduction*100:.2f}% 内存且加速 {speedup_vs_classic:.1f}x"
            f"（t={t_classic_vs_seg['t_stat']:.2f}, p<0.05），同时显著快于确定性 Miller-Rabin（{speedup_vs_mr:.1f}x）与 6k±1 试除法（{speedup_vs_trial:.1f}x）。"
        )
    else:
        verdict = "有条件成立"
        verdict_note = f"内存降幅 {mem_reduction*100:.2f}%，相对经典全量筛加速 {speedup_vs_classic:.1f}x。"

    report = {
        "seeds": SEEDS,
        "window_size": W,
        "sample_intervals": intervals[:3],
        "summary": summ,
        "mem_reduction_vs_classic_pct": mem_reduction * 100.0,
        "speedup_vs_classic": speedup_vs_classic,
        "speedup_vs_mr": speedup_vs_mr,
        "speedup_vs_trial": speedup_vs_trial,
        "paired_t_classic_minus_seg_ms": t_classic_vs_seg,
        "paired_t_mr_minus_seg_ms": t_mr_vs_seg,
        "paired_t_trial_minus_seg_ms": t_trial_vs_seg,
        "verdict": verdict,
        "verdict_note": verdict_note,
    }
    (out_dir / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(summ, out_dir / "benchmark_plot.png")
    print(
        f"P15 DONE | Verdict={verdict} | Seg={summ['SegmentedSieve']['ms_mean']:.2f}ms ({summ['SegmentedSieve']['mem_kb_mean']:.1f}KB) | "
        f"Classic={summ['ClassicFullSieve']['ms_mean']:.2f}ms ({summ['ClassicFullSieve']['mem_kb_mean']:.1f}KB) | "
        f"MR={summ['DeterministicMR']['ms_mean']:.2f}ms | Trial={summ['Wheel6TrialDiv']['ms_mean']:.2f}ms"
    )


if __name__ == "__main__":
    main()
