#!/usr/bin/env python3
"""Exploratory Benchmark (P12): Owen-Scrambled Sobol QMC vs Scrambled Halton, LHS & Pseudorandom MC at N=512 samples."""

import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4601, 4613))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}

def paired_t(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    m = float(np.mean(diff))
    s = float(np.std(diff, ddof=1))
    if s < 1e-15:
        t = 0.0 if abs(m) < 1e-15 else math.copysign(999.0, m)
    else:
        t = m / (s / math.sqrt(n))
    return m, s, t

def plot_two_regime_bars(out_path, title, ylabel, regimes, methods, summary):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    colors = ["#0284c7", "#f59e0b", "#10b981", "#8b5cf6"]
    for ax, reg in zip(axes, regimes):
        means = [summary[reg][m]["mean"] for m in methods]
        stds = [summary[reg][m]["std"] for m in methods]
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors[:len(methods)], alpha=0.88, edgecolor="#1e293b", linewidth=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=16, ha="right", fontsize=9)
        ax.set_title(reg, fontsize=11, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.axhline(0, color="#475569", linewidth=0.8)
        lo = min(m - s for m, s in zip(means, stds))
        hi = max(m + s for m, s in zip(means, stds))
        span = max(hi - lo, 1.0)
        ax.set_ylim(lo - 0.24 * span, hi + 0.24 * span)
        for idx, (m, s) in enumerate(zip(means, stds)):
            if m < 0:
                y_txt = m - s - 0.04 * span
                va = "top"
            else:
                y_txt = m + s + 0.04 * span
                va = "bottom"
            ax.text(idx, y_txt, f"{m:.2f}", ha="center", va=va, fontsize=8.5, fontweight="bold", color="#0f172a")
    fig.suptitle(title, fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, dpi=140)
    plt.close(fig)

from scipy.stats import qmc

def run():
    N = 512
    methods = ["Sobol_QMC", "Halton_QMC", "Latin_Hypercube", "Pseudo_MC"]
    regimes = ["smooth_6d_product", "discontinuous_12d_step"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    censor = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # Regime 1: 6D smooth separable exponential-cosine integrand with exact closed-form integral
        d1 = 6
        c1 = rng.uniform(0.4, 1.2, size=d1)
        exact1 = float(np.prod((np.exp(c1) - 1.0) / c1))
        def f1(pts):
            return np.exp(pts @ c1)

        # Regime 2: 12D discontinuous indicator/step integrand (infinite Hardy-Krause variation)
        d2 = 12
        # Integral of 1_{x_0 + x_1 < 1} * exp(0.3*x_2) + 0.5*1_{sum(x_3..x_7) > 2.5}
        # Exact: P(U1+U2<1)=0.5, E[exp(0.3*U)]=(e^0.3-1)/0.3, P(sum 5 U > 2.5)=0.5 by symmetry!
        exact2 = 0.5 * ((math.exp(0.3) - 1.0) / 0.3) + 0.5 * 0.5 + 0.25 * 0.5
        def f2(pts):
            term1 = ((pts[:, 0] + pts[:, 1]) < 1.0).astype(float) * np.exp(0.3 * pts[:, 2])
            term2 = 0.5 * (np.sum(pts[:, 3:8], axis=1) > 2.5).astype(float)
            term3 = 0.25 * (np.sum(pts[:, 8:12], axis=1) > 2.0).astype(float)
            return term1 + term2 + term3

        for reg, dim, fn, exact in [("smooth_6d_product", d1, f1, exact1), ("discontinuous_12d_step", d2, f2, exact2)]:
            samplers = {
                "Sobol_QMC": qmc.Sobol(d=dim, scramble=True, seed=seed).random(N),
                "Halton_QMC": qmc.Halton(d=dim, scramble=True, seed=seed).random(N),
                "Latin_Hypercube": qmc.LatinHypercube(d=dim, seed=seed).random(N),
                "Pseudo_MC": np.random.default_rng(seed + 1000).random((N, dim)),
            }
            for m, pts in samplers.items():
                est = float(np.mean(fn(pts)))
                err = abs(est - exact) / abs(exact)
                if err < 1e-14:
                    censor[reg][m] += 1
                    err = 1e-14
                raw[reg][m].append(math.log10(err))

    summary, ttests, wins = {}, {}, {}
    for reg in regimes:
        summary[reg] = {m: {"mean": float(np.mean(raw[reg][m])), "std": float(np.std(raw[reg][m], ddof=1)), "censored": censor[reg][m]} for m in methods}
        ttests[reg] = {}
        w_cnt = 0
        for b in methods[1:]:
            dm, ds, t = paired_t(raw[reg]["Sobol_QMC"], raw[reg][b])
            sig = (dm < -1e-3 and t < -T_CRIT_DF11)
            if sig: w_cnt += 1
            ttests[reg][f"Sobol_vs_{b}"] = {"diff_mean": round(dm, 4), "t_stat": round(t, 3), "sig_better": sig}
        wins[reg] = f"{w_cnt}/3"

    w1 = int(wins["smooth_6d_product"].split("/")[0])
    w2 = int(wins["discontinuous_12d_step"].split("/")[0])
    if w1 == 3 and w2 == 3:
        verdict = "成立"
    elif w1 == 3 or w2 == 3:
        verdict = "有条件成立"
    elif w1 >= 1 or w2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "P12_sobol_qmc_vs_halton_mc",
        "budget": "N=512 samples per method",
        "seeds": SEEDS,
        "metric": "log10(relative_error) (lower is better)",
        "summary": summary,
        "paired_t_tests": ttests,
        "wins": wins,
        "methodology_note": "All 12 dimensions are active in discontinuous_12d_step (dims 0..2, 3..7, 8..11). N=512=2^9 aligns with Sobol base-2 balance properties.",
        "official_verdict": verdict,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    plot_two_regime_bars(os.path.join(out_dir, "benchmark_plot.png"),
                         f"P12: Sobol QMC vs Halton / LHS / MC (N=512, 12 Seeds) - {VERDICT_EN[verdict]}",
                         "log10(Relative Error) [lower is better]", regimes, methods, summary)
    print("P12:", verdict, wins, {r: {m: round(summary[r][m]["mean"], 2) for m in methods} for r in regimes})

if __name__ == "__main__":
    run()
