#!/usr/bin/env python3
"""Exploratory R&D Lab P11: Discrete Categorical Sampling Benchmark.

Compares Vose Alias Method O(1) vs Binary Search over Prefix CDF O(log K),
Linear Scan O(K), and Naive Rejection Sampling across 12 seeds on K=1024
Zipf(s=1.1) distributions.
"""
from __future__ import annotations

import bisect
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

SEEDS = list(range(761101, 761113))  # 12 reproducible seeds
K = 1024
M_DRAWS = 20000
T_CRIT_DF11 = 2.201


def paired_t_df11(a: List[float], b: List[float]) -> Dict[str, object]:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": t_stat,
            "df": n - 1,
            "significant_05": abs(mean_d) > 1e-18,
            "deterministic": True,
        }
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {
        "mean_diff": mean_d,
        "sd_diff": math.sqrt(var_d),
        "t_stat": t_stat,
        "df": n - 1,
        "significant_05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def make_zipf_probs(k: int, s: float, rng: random.Random) -> List[float]:
    weights = [1.0 / ((i + 1) ** s) for i in range(k)]
    rng.shuffle(weights)
    total = sum(weights)
    return [w / total for w in weights]


def build_vose_alias(probs: List[float]) -> Tuple[List[float], List[int]]:
    n = len(probs)
    scaled = [p * n for p in probs]
    small = [i for i, p in enumerate(scaled) if p < 1.0]
    large = [i for i, p in enumerate(scaled) if p >= 1.0]
    prob = [0.0] * n
    alias = [0] * n
    while small and large:
        s_idx = small.pop()
        l_idx = large.pop()
        prob[s_idx] = scaled[s_idx]
        alias[s_idx] = l_idx
        scaled[l_idx] = (scaled[l_idx] + scaled[s_idx]) - 1.0
        if scaled[l_idx] < 1.0:
            small.append(l_idx)
        else:
            large.append(l_idx)
    while large:
        prob[large.pop()] = 1.0
    while small:
        prob[small.pop()] = 1.0
    return prob, alias


def sample_vose(prob: List[float], alias: List[int], m: int, rng: random.Random) -> List[int]:
    n = len(prob)
    rand = rng.random
    counts = [0] * n
    for _ in range(m):
        u = rand() * n
        i = int(u)
        if i == n:
            i = n - 1
        if (u - i) < prob[i]:
            counts[i] += 1
        else:
            counts[alias[i]] += 1
    return counts


def build_cdf(probs: List[float]) -> List[float]:
    cdf = []
    acc = 0.0
    for p in probs:
        acc += p
        cdf.append(acc)
    cdf[-1] = 1.0
    return cdf


def sample_binary_cdf(cdf: List[float], m: int, rng: random.Random) -> List[int]:
    n = len(cdf)
    rand = rng.random
    bisect_left = bisect.bisect_left
    counts = [0] * n
    for _ in range(m):
        idx = bisect_left(cdf, rand())
        if idx >= n:
            idx = n - 1
        counts[idx] += 1
    return counts


def sample_linear(probs: List[float], m: int, rng: random.Random) -> List[int]:
    n = len(probs)
    rand = rng.random
    counts = [0] * n
    for _ in range(m):
        u = rand()
        acc = 0.0
        chosen = n - 1
        for i, p in enumerate(probs):
            acc += p
            if u <= acc:
                chosen = i
                break
        counts[chosen] += 1
    return counts


def sample_rejection(probs: List[float], m: int, rng: random.Random) -> List[int]:
    n = len(probs)
    p_max = max(probs)
    rand = rng.random
    counts = [0] * n
    for _ in range(m):
        while True:
            i = int(rand() * n)
            if i == n:
                i = n - 1
            if rand() * p_max <= probs[i]:
                counts[i] += 1
                break
    return counts


def total_variation_distance(counts: List[int], probs: List[float], m: int) -> float:
    return 0.5 * sum(abs(c / m - p) for c, p in zip(counts, probs))


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    records: List[Dict[str, object]] = []

    alias_draw_ms, cdf_draw_ms, lin_draw_ms, rej_draw_ms = [], [], [], []
    alias_tot_ms, cdf_tot_ms = [], []
    alias_tvd, cdf_tvd, lin_tvd, rej_tvd = [], [], [], []

    for seed in SEEDS:
        rng_dist = random.Random(seed)
        probs = make_zipf_probs(K, 1.1, rng_dist)

        # Vose Alias
        t0 = time.perf_counter()
        prob_tbl, alias_tbl = build_vose_alias(probs)
        t1 = time.perf_counter()
        c_alias = sample_vose(prob_tbl, alias_tbl, M_DRAWS, random.Random(seed + 1000))
        t2 = time.perf_counter()
        a_build = (t1 - t0) * 1000.0
        a_draw = (t2 - t1) * 1000.0

        # Binary CDF
        t0 = time.perf_counter()
        cdf = build_cdf(probs)
        t1 = time.perf_counter()
        c_cdf = sample_binary_cdf(cdf, M_DRAWS, random.Random(seed + 2000))
        t2 = time.perf_counter()
        b_build = (t1 - t0) * 1000.0
        b_draw = (t2 - t1) * 1000.0

        # Linear scan (run on 2000 draws and scale to M_DRAWS to keep runtime reasonable while exact per-draw timing)
        m_lin = 2000
        t0 = time.perf_counter()
        c_lin = sample_linear(probs, m_lin, random.Random(seed + 3000))
        t1 = time.perf_counter()
        l_draw = (t1 - t0) * 1000.0 * (M_DRAWS / m_lin)

        # Rejection sampling (run on 2000 draws and scale to M_DRAWS)
        t0 = time.perf_counter()
        c_rej = sample_rejection(probs, m_lin, random.Random(seed + 4000))
        t1 = time.perf_counter()
        r_draw = (t1 - t0) * 1000.0 * (M_DRAWS / m_lin)

        tvd_a = total_variation_distance(c_alias, probs, M_DRAWS)
        tvd_b = total_variation_distance(c_cdf, probs, M_DRAWS)
        tvd_l = total_variation_distance(c_lin, probs, m_lin)
        tvd_r = total_variation_distance(c_rej, probs, m_lin)

        alias_draw_ms.append(a_draw)
        cdf_draw_ms.append(b_draw)
        lin_draw_ms.append(l_draw)
        rej_draw_ms.append(r_draw)
        alias_tot_ms.append(a_build + a_draw)
        cdf_tot_ms.append(b_build + b_draw)
        alias_tvd.append(tvd_a)
        cdf_tvd.append(tvd_b)
        lin_tvd.append(tvd_l)
        rej_tvd.append(tvd_r)

        records.append({
            "seed": seed,
            "alias_build_ms": round(a_build, 4),
            "alias_draw_ms": round(a_draw, 4),
            "cdf_build_ms": round(b_build, 4),
            "cdf_draw_ms": round(b_draw, 4),
            "linear_draw_ms_scaled": round(l_draw, 4),
            "rejection_draw_ms_scaled": round(r_draw, 4),
            "alias_tvd": round(tvd_a, 5),
            "cdf_tvd": round(tvd_b, 5),
        })

    mean_a, sd_a = statistics.mean(alias_draw_ms), statistics.stdev(alias_draw_ms)
    mean_b, sd_b = statistics.mean(cdf_draw_ms), statistics.stdev(cdf_draw_ms)
    mean_l, sd_l = statistics.mean(lin_draw_ms), statistics.stdev(lin_draw_ms)
    mean_r, sd_r = statistics.mean(rej_draw_ms), statistics.stdev(rej_draw_ms)
    mean_a_tot = statistics.mean(alias_tot_ms)
    mean_b_tot = statistics.mean(cdf_tot_ms)
    mean_tvd_a = statistics.mean(alias_tvd)

    speedup_vs_cdf = mean_b / mean_a
    speedup_vs_lin = mean_l / mean_a
    speedup_vs_rej = mean_r / mean_a
    t_cdf_vs_alias = paired_t_df11(cdf_draw_ms, alias_draw_ms)
    t_tot_cdf_vs_alias = paired_t_df11(cdf_tot_ms, alias_tot_ms)

    # Honest verdict evaluation
    if speedup_vs_cdf >= 1.5 and t_cdf_vs_alias["significant_05"] and t_tot_cdf_vs_alias["significant_05"] and mean_tvd_a <= 0.08:
        verdict = "成立"
        verdict_note = f"Vose Alias achieved {speedup_vs_cdf:.2f}x draw speedup over Binary CDF (t={t_cdf_vs_alias['t_stat']:.2f}, df=11) and {speedup_vs_lin:.1f}x over Linear Scan."
    elif speedup_vs_cdf > 1.0 and t_cdf_vs_alias["significant_05"] and speedup_vs_lin >= 20.0:
        verdict = "部分成立"
        verdict_note = (
            f"In pure CPython, Vose Alias is faster than Linear Scan ({speedup_vs_lin:.1f}x) and Rejection ({speedup_vs_rej:.1f}x), "
            f"and significantly beats Binary CDF ({speedup_vs_cdf:.2f}x, t={t_cdf_vs_alias['t_stat']:.2f}), "
            f"but falls short of the >=1.5x margin against C-implemented bisect.bisect_left."
        )
    elif speedup_vs_lin >= 20.0 and speedup_vs_cdf <= 1.0:
        verdict = "已否证"
        verdict_note = (
            f"In CPython, C-accelerated bisect.bisect_left ({mean_b:.2f}ms) outperformed pure-Python Vose Alias ({mean_a:.2f}ms, "
            f"ratio={speedup_vs_cdf:.2f}x, t={t_cdf_vs_alias['t_stat']:.2f}), falsifying the >=1.5x speedup hypothesis in Python "
            f"despite Alias crushing Linear Scan ({speedup_vs_lin:.1f}x) and Rejection ({speedup_vs_rej:.1f}x)."
        )
    else:
        verdict = "有条件成立"
        verdict_note = f"Speedup vs Binary CDF={speedup_vs_cdf:.2f}x (t={t_cdf_vs_alias['t_stat']:.2f}), vs Linear={speedup_vs_lin:.1f}x."

    summary = {
        "experiment": "P11 Discrete Categorical Sampling (K=1024 Zipf s=1.1, M=20,000 draws, 12 seeds)",
        "verdict": verdict,
        "verdict_note": verdict_note,
        "metrics": {
            "vose_alias_draw_ms": {"mean": round(mean_a, 4), "sd": round(sd_a, 4)},
            "binary_cdf_draw_ms": {"mean": round(mean_b, 4), "sd": round(sd_b, 4)},
            "linear_scan_draw_ms": {"mean": round(mean_l, 4), "sd": round(sd_l, 4)},
            "rejection_draw_ms": {"mean": round(mean_r, 4), "sd": round(sd_r, 4)},
            "vose_alias_total_ms": round(mean_a_tot, 4),
            "binary_cdf_total_ms": round(mean_b_tot, 4),
            "speedup_alias_vs_cdf": round(speedup_vs_cdf, 4),
            "speedup_alias_vs_linear": round(speedup_vs_lin, 2),
            "speedup_alias_vs_rejection": round(speedup_vs_rej, 2),
            "vose_alias_mean_tvd": round(mean_tvd_a, 5),
            "binary_cdf_mean_tvd": round(statistics.mean(cdf_tvd), 5),
        },
        "paired_t_tests": {
            "cdf_minus_alias_draw_ms": t_cdf_vs_alias,
            "cdf_minus_alias_total_ms": t_tot_cdf_vs_alias,
        },
        "seeds": records,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot: 2 subplots (left: Alias vs Binary CDF linear scale; right: All 4 methods log scale)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)

    # Subplot 1: Alias vs Binary CDF (build + draw)
    labels1 = ["Vose Alias\n(Draw)", "Binary CDF\n(Draw)", "Vose Alias\n(Build+Draw)", "Binary CDF\n(Build+Draw)"]
    means1 = [mean_a, mean_b, mean_a_tot, mean_b_tot]
    sds1 = [sd_a, sd_b, statistics.stdev(alias_tot_ms), statistics.stdev(cdf_tot_ms)]
    yerr1_lo = [min(m, s) for m, s in zip(means1, sds1)]
    colors1 = ["#2563eb", "#059669", "#60a5fa", "#34d399"]
    bars1 = ax1.bar(labels1, means1, yerr=[yerr1_lo, sds1], capsize=5, color=colors1, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(m + s for m, s in zip(means1, sds1)) * 1.28
    ax1.set_ylim(0, ymax1)
    for b, m, s in zip(bars1, means1, sds1):
        ax1.text(b.get_x() + b.get_width() / 2, m + s + ymax1 * 0.03, f"{m:.2f}±{s:.2f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_ylabel("Time for 20,000 Draws (ms)")
    ax1.set_title("O(1) Alias vs O(log K) Binary CDF (K=1024)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    # Subplot 2: All 4 methods (log scale)
    labels2 = ["Vose\nAlias", "Binary\nCDF", "Linear\nScan", "Naive\nRejection"]
    means2 = [mean_a, mean_b, mean_l, mean_r]
    sds2 = [sd_a, sd_b, sd_l, sd_r]
    colors2 = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    bars2 = ax2.bar(labels2, means2, color=colors2, edgecolor="#1e293b", linewidth=0.8)
    ax2.set_yscale("log")
    ymax2 = max(means2) * 3.0
    ax2.set_ylim(min(means2) * 0.4, ymax2)
    for b, m in zip(bars2, means2):
        ax2.text(b.get_x() + b.get_width() / 2, m * 1.18, f"{m:.1f}ms", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Draw Time (ms, log scale)")
    ax2.set_title("All 4 Sampling Baselines (12-Seed Mean)")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "部分成立": "PARTIAL", "已否证": "FALSIFIED"}.get(verdict, verdict)
    fig.suptitle(f"P11 Discrete Sampling Benchmark (Zipf s=1.1, K=1024) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P11 DONE | Verdict={verdict} | Alias={mean_a:.2f}ms, CDF={mean_b:.2f}ms (ratio={speedup_vs_cdf:.2f}x, t={t_cdf_vs_alias['t_stat']:.2f}), Lin={mean_l:.1f}ms, Rej={mean_r:.1f}ms")


if __name__ == "__main__":
    main()
