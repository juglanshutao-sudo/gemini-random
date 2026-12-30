#!/usr/bin/env python3
"""
Exploratory Lab P13: Discrete Distribution Sampling (Linear Scan vs Binary CDF vs Vose Alias vs Rejection).
Compares total wall-clock time (preprocessing + Q=30,000 draws) and Total Variation Distance (TVD)
across 12 fixed seeds on K=256 Uniform-Perturbed and Zipfian (alpha=1.2) discrete distributions.
"""

from __future__ import annotations

import argparse
import bisect
import gc
import json
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [1307 + i * 29 for i in range(12)]
K_CATS = 256
Q_DRAWS = 30000


def sample_linear(probs: List[float], q: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    cdf = []
    acc = 0.0
    for p in probs:
        acc += p
        cdf.append(acc)
    cdf[-1] = 1.0
    out = [0] * q
    for i in range(q):
        u = rng.random()
        idx = 0
        while cdf[idx] < u:
            idx += 1
        out[i] = idx
    return out


def sample_binary(probs: List[float], q: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    cdf = []
    acc = 0.0
    for p in probs:
        acc += p
        cdf.append(acc)
    cdf[-1] = 1.0
    bl = bisect.bisect_left
    out = [0] * q
    for i in range(q):
        out[i] = bl(cdf, rng.random())
    return out


def sample_alias(probs: List[float], q: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    n = len(probs)
    scaled = [p * n for p in probs]
    small = [i for i, v in enumerate(scaled) if v < 1.0]
    large = [i for i, v in enumerate(scaled) if v >= 1.0]
    prob = [0.0] * n
    alias = [0] * n
    while small and large:
        s = small.pop()
        l = large.pop()
        prob[s] = scaled[s]
        alias[s] = l
        scaled[l] = (scaled[l] + scaled[s]) - 1.0
        if scaled[l] < 1.0:
            small.append(l)
        else:
            large.append(l)
    for l in large:
        prob[l] = 1.0
    for s in small:
        prob[s] = 1.0

    rnd = rng.random
    out = [0] * q
    for i in range(q):
        u = rnd() * n
        col = int(u)
        if col == n:
            col = n - 1
        out[i] = col if (u - col) < prob[col] else alias[col]
    return out


def sample_rejection(probs: List[float], q: int, seed: int) -> List[int]:
    rng = random.Random(seed)
    n = len(probs)
    pmax = max(probs)
    rnd = rng.random
    out = [0] * q
    for i in range(q):
        while True:
            cand = int(rnd() * n)
            if cand == n:
                cand = n - 1
            if rnd() * pmax <= probs[cand]:
                out[i] = cand
                break
    return out


def make_dist(seed: int, zipf: bool) -> List[float]:
    rng = np.random.default_rng(seed)
    if zipf:
        ranks = np.arange(1, K_CATS + 1, dtype=np.float64)
        w = ranks ** (-1.2) * rng.uniform(0.85, 1.15, size=K_CATS)
    else:
        w = rng.uniform(0.7, 1.3, size=K_CATS)
    w /= w.sum()
    return w.tolist()


def tvd(probs: List[float], samples: List[int]) -> float:
    counts = np.bincount(samples, minlength=len(probs)) / len(samples)
    return 0.5 * float(np.abs(counts - np.array(probs)).sum())


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    algos = {
        "Linear": sample_linear,
        "BinaryCDF": sample_binary,
        "VoseAlias": sample_alias,
        "Rejection": sample_rejection,
    }
    # Warmup
    wp = make_dist(1, False)
    for fn in algos.values():
        fn(wp, 500, 1)
    gc.collect()

    times = {"uniform": {a: [] for a in algos}, "zipf": {a: [] for a in algos}}
    tvds = {"uniform": {a: [] for a in algos}, "zipf": {a: [] for a in algos}}

    for s in SEEDS:
        for wname, is_z in (("uniform", False), ("zipf", True)):
            probs = make_dist(s, is_z)
            for idx, (aname, afn) in enumerate(algos.items()):
                t0 = time.perf_counter()
                samp = afn(probs, Q_DRAWS, s * 31 + idx)
                dt = (time.perf_counter() - t0) * 1000.0
                times[wname][aname].append(dt)
                tvds[wname][aname].append(tvd(probs, samp))

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for wname in times:
        summary[wname] = {}
        for aname in algos:
            tarr = np.array(times[wname][aname])
            varr = np.array(tvds[wname][aname])
            summary[wname][aname] = {
                "time_ms_mean": round(float(tarr.mean()), 3),
                "time_ms_std": round(float(tarr.std(ddof=1)), 3),
                "tvd_max": round(float(varr.max()), 4),
            }

    al_z = summary["zipf"]["VoseAlias"]["time_ms_mean"]
    bi_z = summary["zipf"]["BinaryCDF"]["time_ms_mean"]
    rj_z = summary["zipf"]["Rejection"]["time_ms_mean"]
    al_u = summary["uniform"]["VoseAlias"]["time_ms_mean"]
    bi_u = summary["uniform"]["BinaryCDF"]["time_ms_mean"]
    max_tvd = max(summary[w][a]["tvd_max"] for w in summary for a in algos)

    h1_alias_vs_bin_zipf = (bi_z / al_z) >= 1.5
    h2_alias_vs_rej_zipf = (rj_z / al_z) >= 5.0
    h3_tvd_accurate = max_tvd < 0.05

    checks = {
        "H1_alias_1_5x_faster_than_binary_zipf": h1_alias_vs_bin_zipf,
        "H2_alias_5x_faster_than_rejection_zipf": h2_alias_vs_rej_zipf,
        "H3_all_tvd_under_0_05": h3_tvd_accurate,
        "zipf_binary_to_alias_speedup": round(bi_z / al_z, 2),
        "zipf_rejection_to_alias_speedup": round(rj_z / al_z, 2),
        "uniform_binary_to_alias_speedup": round(bi_u / al_u, 2),
    }

    if h1_alias_vs_bin_zipf and h2_alias_vs_rej_zipf and h3_tvd_accurate:
        verdict, verdict_en = "成立", "Supported"
    elif h1_alias_vs_bin_zipf or h2_alias_vs_rej_zipf or h3_tvd_accurate:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "Discrete Distribution Sampling (K=256, Q=30k): Linear vs BinaryCDF vs VoseAlias vs Rejection",
        "seeds": SEEDS,
        "parameters": {"k_categories": K_CATS, "q_draws": Q_DRAWS},
        "hypothesis": "Vose's Alias Method is >=1.5x faster than Binary CDF Search and >=5x faster than Rejection Sampling on Zipfian distributions while all samplers keep max TVD < 0.05.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["Linear", "BinaryCDF", "VoseAlias", "Rejection"]
    colors = ["#ef4444", "#0284c7", "#059669", "#f59e0b"]

    for ax, (wkey, wtitle) in zip(axes, [("uniform", "Uniform-Perturbed (K=256)"), ("zipf", "Zipfian Skewed alpha=1.2 (K=256)")]):
        means = [summary[wkey][n]["time_ms_mean"] for n in names]
        stds = [summary[wkey][n]["time_ms_std"] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9.5, fontweight="bold")
        ax.set_ylabel("Total Time for 30k Draws (ms)", fontsize=10)
        ax.set_title(wtitle, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + max(means) * 0.25)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + max(means) * 0.03, f"{m:.1f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"Discrete Sampling 12-Seed Benchmark (K={K_CATS}, Q={Q_DRAWS}) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    p = [0.1, 0.2, 0.3, 0.4]
    for fn in (sample_linear, sample_binary, sample_alias, sample_rejection):
        s = fn(p, 4000, 42)
        assert tvd(p, s) < 0.03
    print("[PASS] P13 discrete sampling self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P13 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
