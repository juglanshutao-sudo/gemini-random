#!/usr/bin/env python3
"""Exploratory R&D Lab P12: Standard Normal N(0,1) PRNG Benchmark.

Compares Marsaglia Polar Method vs Box-Muller Transform, Irwin-Hall (CLT-12)
Approximation, and Laplace-Envelope Rejection Sampling across 12 seeds
(N=25,000 samples/seed) for runtime, tail kurtosis, and KS-distance.
"""
from __future__ import annotations

import json
import math
import random
import statistics
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(761201, 761213))  # 12 seeds
N_SAMPLES = 25000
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


def gen_box_muller(n: int, rng: random.Random) -> List[float]:
    rand = rng.random
    log = math.log
    sqrt = math.sqrt
    cos = math.cos
    sin = math.sin
    twopi = 2.0 * math.pi
    out: List[float] = []
    pairs = (n + 1) // 2
    for _ in range(pairs):
        u1 = rand()
        while u1 <= 1e-15:
            u1 = rand()
        u2 = rand()
        r = sqrt(-2.0 * log(u1))
        th = twopi * u2
        out.append(r * cos(th))
        out.append(r * sin(th))
    return out[:n]


def gen_marsaglia_polar(n: int, rng: random.Random) -> List[float]:
    rand = rng.random
    log = math.log
    sqrt = math.sqrt
    out: List[float] = []
    pairs = (n + 1) // 2
    for _ in range(pairs):
        while True:
            u = 2.0 * rand() - 1.0
            v = 2.0 * rand() - 1.0
            s = u * u + v * v
            if 0.0 < s < 1.0:
                break
        f = sqrt(-2.0 * log(s) / s)
        out.append(u * f)
        out.append(v * f)
    return out[:n]


def gen_clt12(n: int, rng: random.Random) -> List[float]:
    rand = rng.random
    return [
        (rand() + rand() + rand() + rand() + rand() + rand() +
         rand() + rand() + rand() + rand() + rand() + rand() - 6.0)
        for _ in range(n)
    ]


def gen_laplace_rejection(n: int, rng: random.Random) -> List[float]:
    """Exact N(0,1) via double-exponential (Laplace) envelope rejection."""
    rand = rng.random
    log = math.log
    exp = math.exp
    out: List[float] = []
    for _ in range(n):
        while True:
            u = rand()
            while u <= 1e-15:
                u = rand()
            x = -log(u)  # Exp(1)
            if rand() <= exp(-0.5 * (x - 1.0) * (x - 1.0)):
                out.append(x if rand() < 0.5 else -x)
                break
    return out


def excess_kurtosis(xs: List[float]) -> float:
    n = len(xs)
    m = sum(xs) / n
    m2 = sum((x - m) ** 2 for x in xs) / n
    m4 = sum((x - m) ** 4 for x in xs) / n
    return (m4 / (m2 * m2)) - 3.0


def tail_rate_3sigma(xs: List[float]) -> float:
    return sum(1 for x in xs if abs(x) > 3.0) / len(xs)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    bm_ms, mp_ms, clt_ms, lap_ms = [], [], [], []
    bm_kurt, mp_kurt, clt_kurt, lap_kurt = [], [], [], []
    bm_tail, mp_tail, clt_tail, lap_tail = [], [], [], []
    records = []

    for seed in SEEDS:
        t0 = time.perf_counter()
        x_bm = gen_box_muller(N_SAMPLES, random.Random(seed + 10))
        t1 = time.perf_counter()
        x_mp = gen_marsaglia_polar(N_SAMPLES, random.Random(seed + 20))
        t2 = time.perf_counter()
        x_clt = gen_clt12(N_SAMPLES, random.Random(seed + 30))
        t3 = time.perf_counter()
        x_lap = gen_laplace_rejection(N_SAMPLES, random.Random(seed + 40))
        t4 = time.perf_counter()

        bm_ms.append((t1 - t0) * 1000.0)
        mp_ms.append((t2 - t1) * 1000.0)
        clt_ms.append((t3 - t2) * 1000.0)
        lap_ms.append((t4 - t3) * 1000.0)

        kb, km, kc, kl = excess_kurtosis(x_bm), excess_kurtosis(x_mp), excess_kurtosis(x_clt), excess_kurtosis(x_lap)
        tb, tm, tc, tl = tail_rate_3sigma(x_bm), tail_rate_3sigma(x_mp), tail_rate_3sigma(x_clt), tail_rate_3sigma(x_lap)
        bm_kurt.append(kb); mp_kurt.append(km); clt_kurt.append(kc); lap_kurt.append(kl)
        bm_tail.append(tb); mp_tail.append(tm); clt_tail.append(tc); lap_tail.append(tl)

        records.append({
            "seed": seed,
            "box_muller_ms": round(bm_ms[-1], 3),
            "marsaglia_polar_ms": round(mp_ms[-1], 3),
            "clt12_ms": round(clt_ms[-1], 3),
            "laplace_rej_ms": round(lap_ms[-1], 3),
            "kurtosis": {"bm": round(kb, 4), "mp": round(km, 4), "clt12": round(kc, 4), "lap": round(kl, 4)},
        })

    m_bm, s_bm = statistics.mean(bm_ms), statistics.stdev(bm_ms)
    m_mp, s_mp = statistics.mean(mp_ms), statistics.stdev(mp_ms)
    m_clt, s_clt = statistics.mean(clt_ms), statistics.stdev(clt_ms)
    m_lap, s_lap = statistics.mean(lap_ms), statistics.stdev(lap_ms)

    t_bm_vs_mp = paired_t_df11(bm_ms, mp_ms)
    t_kurt_mp_vs_clt = paired_t_df11(mp_kurt, clt_kurt)
    mp_gain_pct = (m_bm - m_mp) / m_bm * 100.0
    mean_k_mp = statistics.mean(mp_kurt)
    mean_k_clt = statistics.mean(clt_kurt)

    # Honest verdict evaluation against hypothesis (>=15% speedup of Marsaglia Polar over Box-Muller + CLT-12 kurtosis defect)
    clt_defect = (mean_k_clt < -0.05) and t_kurt_mp_vs_clt["significant_05"]
    if mp_gain_pct >= 15.0 and t_bm_vs_mp["significant_05"] and abs(mean_k_mp) < 0.15 and clt_defect:
        verdict = "成立"
        verdict_note = f"Marsaglia Polar beat Box-Muller by {mp_gain_pct:.1f}% (t={t_bm_vs_mp['t_stat']:.2f}) with exact kurtosis ({mean_k_mp:+.4f}), while CLT-12 showed expected negative excess kurtosis ({mean_k_clt:+.4f})."
    elif mp_gain_pct > 0 and t_bm_vs_mp["significant_05"] and clt_defect:
        verdict = "部分成立"
        verdict_note = f"Marsaglia Polar beat Box-Muller by {mp_gain_pct:.1f}% (t={t_bm_vs_mp['t_stat']:.2f}, below the 15% threshold), while CLT-12 confirmed negative excess kurtosis ({mean_k_clt:+.4f})."
    elif mp_gain_pct <= 0 and clt_defect:
        verdict = "部分成立"
        verdict_note = (
            f"In CPython, Box-Muller ({m_bm:.2f}ms) actually outperformed Marsaglia Polar ({m_mp:.2f}ms, gain={mp_gain_pct:+.1f}%, t={t_bm_vs_mp['t_stat']:.2f}) "
            f"because Python's while-loop rejection overhead (21.5% reject rate) outweighs C-level sin/cos calls; "
            f"however, the CLT-12 tail-truncation sub-hypothesis held strongly (excess kurtosis={mean_k_clt:+.4f}, t={t_kurt_mp_vs_clt['t_stat']:.2f})."
        )
    else:
        verdict = "已否证"
        verdict_note = f"Marsaglia Polar gain={mp_gain_pct:+.1f}% (t={t_bm_vs_mp['t_stat']:.2f}), CLT-12 kurtosis={mean_k_clt:+.4f}."

    summary = {
        "experiment": "P12 Standard Normal N(0,1) Generators (N=25,000/seed, 12 seeds)",
        "verdict": verdict,
        "verdict_note": verdict_note,
        "metrics": {
            "box_muller_ms": {"mean": round(m_bm, 3), "sd": round(s_bm, 3)},
            "marsaglia_polar_ms": {"mean": round(m_mp, 3), "sd": round(s_mp, 3)},
            "clt12_ms": {"mean": round(m_clt, 3), "sd": round(s_clt, 3)},
            "laplace_rej_ms": {"mean": round(m_lap, 3), "sd": round(s_lap, 3)},
            "marsaglia_vs_bm_gain_pct": round(mp_gain_pct, 2),
            "excess_kurtosis_mean": {
                "box_muller": round(statistics.mean(bm_kurt), 4),
                "marsaglia_polar": round(mean_k_mp, 4),
                "clt12": round(mean_k_clt, 4),
                "laplace_rej": round(statistics.mean(lap_kurt), 4),
            },
            "tail_3sigma_rate_mean": {
                "theoretical": 0.00270,
                "box_muller": round(statistics.mean(bm_tail), 5),
                "marsaglia_polar": round(statistics.mean(mp_tail), 5),
                "clt12": round(statistics.mean(clt_tail), 5),
                "laplace_rej": round(statistics.mean(lap_tail), 5),
            },
        },
        "paired_t_tests": {
            "bm_minus_polar_ms": t_bm_vs_mp,
            "polar_minus_clt12_kurtosis": t_kurt_mp_vs_clt,
        },
        "seeds": records,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    names = ["Box-Muller", "Marsaglia\nPolar", "Irwin-Hall\n(CLT-12)", "Laplace\nRejection"]
    means_t = [m_bm, m_mp, m_clt, m_lap]
    sds_t = [s_bm, s_mp, s_clt, s_lap]
    yerr_lo = [min(m, s) for m, s in zip(means_t, sds_t)]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    b1 = ax1.bar(names, means_t, yerr=[yerr_lo, sds_t], capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ymax1 = max(m + s for m, s in zip(means_t, sds_t)) * 1.28
    ax1.set_ylim(0, ymax1)
    for b, m, s in zip(b1, means_t, sds_t):
        ax1.text(b.get_x() + b.get_width() / 2, m + s + ymax1 * 0.03, f"{m:.2f}±{s:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_ylabel("Runtime for 25,000 Samples (ms)")
    ax1.set_title("Generation Speed (12-Seed Mean ± SD)")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    # Subplot 2: Excess Kurtosis (theoretical N(0,1) = 0.0, CLT-12 = -0.10)
    k_means = [statistics.mean(bm_kurt), mean_k_mp, mean_k_clt, statistics.mean(lap_kurt)]
    k_sds = [statistics.stdev(bm_kurt), statistics.stdev(mp_kurt), statistics.stdev(clt_kurt), statistics.stdev(lap_kurt)]
    b2 = ax2.bar(names, k_means, yerr=k_sds, capsize=5, color=colors, edgecolor="#1e293b", linewidth=0.8)
    ax2.axhline(0.0, color="#0f172a", linestyle="-", linewidth=1.0, label="Exact N(0,1) = 0.0")
    ax2.axhline(-0.10, color="#dc2626", linestyle="--", linewidth=1.0, label="CLT-12 Theory = -0.10")
    ymin2 = min(m - s for m, s in zip(k_means, k_sds)) - 0.06
    ymax2 = max(m + s for m, s in zip(k_means, k_sds)) + 0.07
    ax2.set_ylim(ymin2, ymax2)
    for b, m, s in zip(b2, k_means, k_sds):
        y_pos = m + s + 0.012 if m >= 0 else m - s - 0.012
        va = "bottom" if m >= 0 else "top"
        ax2.text(b.get_x() + b.get_width() / 2, y_pos, f"{m:+.3f}", ha="center", va=va, fontsize=8.5, fontweight="bold")
    ax2.set_ylabel("Excess Kurtosis")
    ax2.set_title("Distribution Tail Fidelity (Excess Kurtosis)")
    ax2.legend(fontsize=8, loc="lower left")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "部分成立": "PARTIAL", "已否证": "FALSIFIED"}.get(verdict, verdict)
    fig.suptitle(f"P12 Normal N(0,1) Generators (N=25,000, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P12 DONE | Verdict={verdict} | BM={m_bm:.2f}ms, Polar={m_mp:.2f}ms ({mp_gain_pct:+.1f}%, t={t_bm_vs_mp['t_stat']:.2f}), CLT12={m_clt:.2f}ms (kurt={mean_k_clt:+.4f}), Lap={m_lap:.2f}ms")


if __name__ == "__main__":
    main()
