#!/usr/bin/env python3
"""Exploratory Benchmark (P11): Floater-Hormann (d=4) Barycentric Rational vs Chebyshev Barycentric, Cubic Spline & Equispaced Polynomial on N=25 nodes."""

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

from scipy.interpolate import CubicSpline

def fh_weights(x, d=4):
    n = len(x) - 1
    w = np.zeros(n + 1)
    for k in range(n + 1):
        s = 0.0
        for i in range(max(0, k - d), min(k, n - d) + 1):
            prod = 1.0
            for j in range(i, i + d + 1):
                if j != k:
                    prod /= (x[k] - x[j])
            s += ((-1.0) ** i) * prod
        w[k] = s
    return w

def barycentric_eval(x_nodes, y_nodes, w, x_eval):
    out = np.empty_like(x_eval, dtype=float)
    for idx, xv in enumerate(x_eval):
        diff = xv - x_nodes
        zero_idx = np.where(np.abs(diff) < 1e-14)[0]
        if len(zero_idx) > 0:
            out[idx] = y_nodes[zero_idx[0]]
        else:
            terms = w / diff
            out[idx] = np.dot(terms, y_nodes) / np.sum(terms)
    return out

def cheb_nodes_and_weights(n):
    k = np.arange(n)
    x = np.cos(np.pi * k / (n - 1))
    w = ((-1.0) ** k)
    w[0] *= 0.5
    w[-1] *= 0.5
    return x, w

def run():
    N = 25
    x_eq = np.linspace(-1.0, 1.0, N)
    w_fh = fh_weights(x_eq, d=4)
    w_eq_poly = fh_weights(x_eq, d=N - 1)
    x_cheb, w_cheb = cheb_nodes_and_weights(N)
    x_eval = np.linspace(-1.0, 1.0, 1001)

    methods = ["Floater_Hormann_d4", "Chebyshev_Barycentric", "Cubic_Spline", "Equispaced_Poly"]
    regimes = ["runge_equispaced", "rough_kinked"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    censor = {r: {m: 0 for m in methods} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # Regime 1: Runge-type analytic functions with nearby complex poles
        alpha = rng.uniform(14.0, 28.0)
        shift = rng.uniform(-0.18, 0.18)
        amp = rng.uniform(0.6, 1.4)
        freq = rng.uniform(1.5, 3.0)
        f1 = lambda x: amp / (1.0 + alpha * (x - shift) ** 2) + 0.15 * np.cos(freq * x)

        # Regime 2: Rough C^1 localized kink / abs-power function
        c0 = rng.uniform(-0.35, 0.35)
        beta = rng.uniform(1.3, 1.8)
        f2 = lambda x: np.abs(x - c0) ** beta + 0.25 * np.sin(2.5 * x)

        for reg, fn in [("runge_equispaced", f1), ("rough_kinked", f2)]:
            y_true = fn(x_eval)
            y_eq = fn(x_eq)
            y_ch = fn(x_cheb)
            preds = {
                "Floater_Hormann_d4": barycentric_eval(x_eq, y_eq, w_fh, x_eval),
                "Chebyshev_Barycentric": barycentric_eval(x_cheb, y_ch, w_cheb, x_eval),
                "Cubic_Spline": CubicSpline(x_eq, y_eq, bc_type="not-a-knot")(x_eval),
                "Equispaced_Poly": barycentric_eval(x_eq, y_eq, w_eq_poly, x_eval),
            }
            for m, yp in preds.items():
                err = float(np.max(np.abs(yp - y_true)))
                if err < 1e-14:
                    censor[reg][m] += 1
                    err = 1e-14
                raw[reg][m].append(math.log10(err))

    summary = {}
    ttests = {}
    wins = {}
    for reg in regimes:
        summary[reg] = {m: {"mean": float(np.mean(raw[reg][m])), "std": float(np.std(raw[reg][m], ddof=1)), "censored": censor[reg][m]} for m in methods}
        ttests[reg] = {}
        w_cnt = 0
        for b in methods[1:]:
            dm, ds, t = paired_t(raw[reg]["Floater_Hormann_d4"], raw[reg][b])
            sig_better = (dm < -1e-3 and t < -T_CRIT_DF11)
            if sig_better:
                w_cnt += 1
            ttests[reg][f"FH_vs_{b}"] = {"diff_mean": round(dm, 4), "t_stat": round(t, 3), "sig_better": sig_better}
        wins[reg] = f"{w_cnt}/3"

    # Verdict logic: lower log10(L_inf error) is better
    w1 = int(wins["runge_equispaced"].split("/")[0])
    w2 = int(wins["rough_kinked"].split("/")[0])
    if w1 == 3 and w2 == 3:
        verdict = "成立"
    elif w1 == 3 or w2 == 3:
        verdict = "有条件成立"
    elif w1 >= 1 or w2 >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    res = {
        "project": "P11_floater_hormann_vs_chebyshev",
        "budget": "N=25 interpolation nodes (equispaced for FH/Spline/Poly; Chebyshev-Lobatto for Chebyshev)",
        "seeds": SEEDS,
        "metric": "log10(L_inf_error) (lower is better)",
        "summary": summary,
        "paired_t_tests": ttests,
        "wins": wins,
        "methodology_note": "Evaluated on full [-1, 1] (1001 pts). At N=25 with poles near x=0, equispaced FH(d=4) has higher central node density than Chebyshev-Lobatto; asymptotically for entire functions as N->inf, Chebyshev achieves spectral convergence.",
        "official_verdict": verdict,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    plot_two_regime_bars(os.path.join(out_dir, "benchmark_plot.png"),
                         f"P11: Floater-Hormann (d=4) vs Baselines (N=25, 12 Seeds) - {VERDICT_EN[verdict]}",
                         "log10(L_inf Error) [lower is better]", regimes, methods, summary)
    print("P11:", verdict, wins, {r: {m: round(summary[r][m]["mean"], 2) for m in methods} for r in regimes})

if __name__ == "__main__":
    run()
