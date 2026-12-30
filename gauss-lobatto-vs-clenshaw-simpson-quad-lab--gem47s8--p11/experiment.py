#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Gauss-Lobatto Quadrature vs Clenshaw-Curtis,
Composite Simpson, and Composite Trapezoidal Rule.

Evaluates 12 fixed seeds (4701..4712) across two regimes:
1. smooth_analytic: smooth shifted exponential-trigonometric integrands with exact antiderivatives.
2. nonsmooth_kink: C^0 piecewise-linear kink integrands |x - c|*(1 + a*x) with exact integrals.
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(4701, 4713))
T_CRIT = 2.201  # two-sided paired t-test, df=11, alpha=0.05
FLOOR = 1e-14


def gauss_lobatto_nodes_weights(n: int):
    """Return n Gauss-Lobatto nodes and weights on [-1, 1] (exact degree 2n-3)."""
    if n < 2:
        raise ValueError("n must be >= 2")
    # Interior nodes are roots of P'_{n-1}(x)
    # Build companion/Legendre derivative polynomial via numpy.polynomial.legendre
    coeffs = np.zeros(n)
    coeffs[-1] = 1.0
    dcoeffs = np.polynomial.legendre.legder(coeffs)
    interior = np.sort(np.polynomial.legendre.legroots(dcoeffs).real)
    x = np.concatenate(([-1.0], interior, [1.0]))
    p_vals = np.polynomial.legendre.legval(x, coeffs)
    w = 2.0 / (n * (n - 1) * (p_vals ** 2))
    return x, w


def clenshaw_curtis_nodes_weights(n: int):
    """Return n Clenshaw-Curtis nodes and weights on [-1, 1] (n = M + 1, M even)."""
    m = n - 1
    theta = np.pi * np.arange(m + 1) / m
    x = np.cos(theta)
    w = np.zeros(m + 1)
    v = np.ones(m - 1)
    if m % 2 == 0:
        w[0] = 1.0 / (m * m - 1.0)
        w[m] = w[0]
        for k in range(1, m // 2):
            v -= 2.0 * np.cos(2.0 * k * theta[1:-1]) / (4.0 * k * k - 1.0)
        v -= np.cos(m * theta[1:-1]) / (m * m - 1.0)
    else:
        w[0] = 1.0 / (m * m)
        w[m] = w[0]
        for k in range(1, (m - 1) // 2 + 1):
            v -= 2.0 * np.cos(2.0 * k * theta[1:-1]) / (4.0 * k * k - 1.0)
    w[1:-1] = 2.0 * v / m
    return x, w


def simpson_nodes_weights(n: int):
    """Composite Simpson rule on [-1, 1] with odd n nodes (n-1 even subintervals)."""
    assert n % 2 == 1 and n >= 3
    x = np.linspace(-1.0, 1.0, n)
    h = 2.0 / (n - 1)
    w = np.ones(n)
    w[1:-1:2] = 4.0
    w[2:-2:2] = 2.0
    w *= h / 3.0
    return x, w


def trap_nodes_weights(n: int):
    """Composite Trapezoidal rule on [-1, 1] with n nodes."""
    x = np.linspace(-1.0, 1.0, n)
    h = 2.0 / (n - 1)
    w = np.full(n, h)
    w[0] *= 0.5
    w[-1] *= 0.5
    return x, w


def exact_smooth_integral(freq: float, phase: float, alpha: float) -> float:
    """Exact integral of exp(alpha * x) * cos(freq * x + phase) on [-1, 1]."""
    denom = alpha * alpha + freq * freq

    def F(x):
        return math.exp(alpha * x) * (alpha * math.cos(freq * x + phase) + freq * math.sin(freq * x + phase)) / denom

    return F(1.0) - F(-1.0)


def exact_kink_integral(c: float, slope: float) -> float:
    """Exact integral of |x - c| * (1 + slope * x) on [-1, 1], with c in (-1, 1)."""
    # For x <= c: (c - x)(1 + slope*x) = c + (c*slope - 1)x - slope*x^2
    def F_left(x):
        return c * x + 0.5 * (c * slope - 1.0) * x * x - (slope / 3.0) * x ** 3

    # For x >= c: (x - c)(1 + slope*x) = -F_left(x)
    left = F_left(c) - F_left(-1.0)
    right = (-F_left(1.0)) - (-F_left(c))
    return left + right


def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    dm = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    if abs(dm) < 1e-9 or sd < 1e-12:
        return dm, 0.0
    t_val = dm / (sd / math.sqrt(len(d)))
    return dm, float(t_val)


def run_experiment():
    n_nodes = 11  # odd so Simpson is exact composite; moderate N avoids machine-eps censoring
    rules = {
        "gl": gauss_lobatto_nodes_weights(n_nodes),
        "cc": clenshaw_curtis_nodes_weights(n_nodes),
        "simpson": simpson_nodes_weights(n_nodes),
        "trap": trap_nodes_weights(n_nodes),
    }
    regimes = {"smooth_analytic": {}, "nonsmooth_kink": {}}
    for reg in regimes:
        regimes[reg] = {m: [] for m in rules}
        regimes[reg]["censored"] = {m: 0 for m in rules}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # Regime 1: Smooth analytic oscillatory-exponential integrand
        freq = float(rng.uniform(5.5, 7.2))
        phase = float(rng.uniform(-0.8, 0.8))
        alpha = float(rng.uniform(0.8, 1.4))
        exact1 = exact_smooth_integral(freq, phase, alpha)
        for m, (x, w) in rules.items():
            est = float(np.dot(w, np.exp(alpha * x) * np.cos(freq * x + phase)))
            err = abs(est - exact1)
            if err <= FLOOR:
                regimes["smooth_analytic"]["censored"][m] += 1
            regimes["smooth_analytic"][m].append(math.log10(max(err, FLOOR)))

        # Regime 2: Non-smooth kink integrand |x - c|*(1 + slope*x)
        c = float(rng.uniform(-0.65, 0.65))
        slope = float(rng.uniform(-0.6, 0.6))
        exact2 = exact_kink_integral(c, slope)
        for m, (x, w) in rules.items():
            est = float(np.dot(w, np.abs(x - c) * (1.0 + slope * x)))
            err = abs(est - exact2)
            if err <= FLOOR:
                regimes["nonsmooth_kink"]["censored"][m] += 1
            regimes["nonsmooth_kink"][m].append(math.log10(max(err, FLOOR)))

    stats = {}
    for reg in ("smooth_analytic", "nonsmooth_kink"):
        stats[reg] = {
            "means": {m: round(float(np.mean(regimes[reg][m])), 4) for m in rules},
            "stds": {m: round(float(np.std(regimes[reg][m], ddof=1)), 4) for m in rules},
            "censored": regimes[reg]["censored"],
            "paired_vs_gl": {},
        }
        for b in ("cc", "simpson", "trap"):
            dm, tv = paired_t(regimes[reg]["gl"], regimes[reg][b])
            sig_better = (dm < -1e-3 and tv < -T_CRIT)
            sig_worse = (dm > 1e-3 and tv > T_CRIT)
            stats[reg]["paired_vs_gl"][b] = {
                "diff_mean": round(dm, 4),
                "t_stat": round(tv, 4),
                "gl_beats": sig_better,
                "gl_loses": sig_worse,
            }

    smooth_wins = all(stats["smooth_analytic"]["paired_vs_gl"][b]["gl_beats"] for b in ("cc", "simpson", "trap"))
    kink_wins = all(stats["nonsmooth_kink"]["paired_vs_gl"][b]["gl_beats"] for b in ("cc", "simpson", "trap"))
    if smooth_wins and kink_wins:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif smooth_wins and not kink_wins:
        verdict, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif any(stats["smooth_analytic"]["paired_vs_gl"][b]["gl_beats"] for b in ("cc", "simpson", "trap")):
        verdict, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict, verdict_en = "已否证", "REFUTED"

    out = {
        "n_nodes": n_nodes,
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT,
        "verdict": verdict,
        "verdict_en": verdict_en,
        "regimes": stats,
    }
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    methods = ["gl", "cc", "simpson", "trap"]
    labels = ["Gauss-Lobatto", "Clenshaw-Curtis", "Simpson", "Trapezoidal"]
    colors = ["#2563eb", "#0891b2", "#f59e0b", "#ef4444"]
    titles = ["Regime 1: Smooth Analytic Integrand", "Regime 2: Non-Smooth Kink |x - c|"]
    for ax, reg, title in zip(axes, ("smooth_analytic", "nonsmooth_kink"), titles):
        means = [stats[reg]["means"][m] for m in methods]
        stds = [stats[reg]["stds"][m] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=5, color=colors, alpha=0.88, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean log10(|error|)  (lower is better)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=14)
        for bar, val in zip(bars, means):
            ax.text(bar.get_x() + bar.get_width() / 2, val - 0.35 if val < -1 else val + 0.15,
                    f"{val:.2f}", ha="center", va="top" if val < -1 else "bottom", fontsize=8.5, fontweight="bold")
    fig.suptitle(f"P11 Quadrature Benchmark (N={n_nodes}, 12 Seeds) — Verdict: {verdict_en}", fontsize=12.5, fontweight="bold")
    plt.tight_layout()
    plt.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11 DONE | Verdict={verdict} ({verdict_en})")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_experiment()
