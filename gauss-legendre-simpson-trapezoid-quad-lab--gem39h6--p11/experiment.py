#!/usr/bin/env python3
"""Batch 39 P11 Exploratory R&D: Numerical Quadrature Precision at N=16 Evaluations.

Compares Gauss-Legendre, Clenshaw-Curtis, Composite Simpson (N=17/15 matched to 16 evals via
15-point Simpson + 16-point GL/CC/Trap), and Composite Trapezoid across 12 randomized smooth
analytic integrands and 12 C^0 kinked integrands (seeds 3901..3912).
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3901, 3913))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "FALSIFIED"}


def clenshaw_curtis_nodes_weights(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Return n Clenshaw-Curtis nodes and weights on [-1, 1] (n >= 2)."""
    N = n - 1
    theta = np.pi * np.arange(n) / N
    x = np.cos(theta)
    w = np.zeros(n)
    ii = np.arange(1, N)
    v = np.ones(N - 1)
    if N % 2 == 0:
        w[0] = 1.0 / (N * N - 1.0)
        w[N] = w[0]
        for k in range(1, N // 2):
            v -= 2.0 * np.cos(2.0 * k * theta[ii]) / (4.0 * k * k - 1.0)
        v -= np.cos(N * theta[ii]) / (N * N - 1.0)
    else:
        w[0] = 1.0 / (N * N)
        w[N] = w[0]
        for k in range(1, (N - 1) // 2 + 1):
            v -= 2.0 * np.cos(2.0 * k * theta[ii]) / (4.0 * k * k - 1.0)
    w[ii] = 2.0 * v / N
    return x, w


def quad_gauss_legendre(f, n: int = 16) -> float:
    x, w = np.polynomial.legendre.leggauss(n)
    return float(np.sum(w * f(x)))


def quad_clenshaw_curtis(f, n: int = 16) -> float:
    x, w = clenshaw_curtis_nodes_weights(n)
    return float(np.sum(w * f(x)))


def quad_composite_simpson(f, n: int = 15) -> float:
    """Composite Simpson with odd n <= 16 (n=15 => 14 panels, 15 evals)."""
    x = np.linspace(-1.0, 1.0, n)
    h = 2.0 / (n - 1)
    y = f(x)
    w = np.ones(n)
    w[1:-1:2] = 4.0
    w[2:-1:2] = 2.0
    return float((h / 3.0) * np.sum(w * y))


def quad_composite_trapezoid(f, n: int = 16) -> float:
    x = np.linspace(-1.0, 1.0, n)
    h = 2.0 / (n - 1)
    y = f(x)
    return float(h * (0.5 * y[0] + np.sum(y[1:-1]) + 0.5 * y[-1]))


def paired_t_test(a: np.ndarray, b: np.ndarray) -> dict[str, float | bool]:
    diff = b - a  # positive means a has lower error than b
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(diff))) if sd_d > 1e-15 else (float("inf") if mean_d > 0 else 0.0)
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11 and mean_d > 0}


def make_smooth_integrand(seed: int):
    rng = np.random.default_rng(seed)
    a = rng.uniform(0.6, 1.8)
    w1 = rng.uniform(2.0, 4.5)
    phi = rng.uniform(-0.8, 0.8)
    c = rng.uniform(0.3, 0.9)
    # Exact integral via analytical antiderivative of exp(a*x) + c*cos(w1*x + phi) + 0.4/(1 + 0.5*x^2)
    # Exact integral of 1/(1 + 0.5*x^2) on [-1,1] = 2*sqrt(2)*atan(1/sqrt(2))
    exact = (
        (math.exp(a) - math.exp(-a)) / a
        + c * (math.sin(w1 + phi) - math.sin(-w1 + phi)) / w1
        + 0.4 * 2.0 * math.sqrt(2.0) * math.atan(1.0 / math.sqrt(2.0))
    )

    def f(x: np.ndarray) -> np.ndarray:
        return np.exp(a * x) + c * np.cos(w1 * x + phi) + 0.4 / (1.0 + 0.5 * x * x)

    return f, exact


def make_kink_integrand(seed: int):
    rng = np.random.default_rng(seed + 1000)
    c = float(rng.uniform(-0.65, 0.65))
    # Exact integral of |x - c| on [-1, 1] = 0.5*(1+c)^2 + 0.5*(1-c)^2 = 1 + c^2
    exact = 1.0 + c * c

    def f(x: np.ndarray) -> np.ndarray:
        return np.abs(x - c)

    return f, exact


def run_benchmark() -> dict:
    methods = ["gauss_legendre", "clenshaw_curtis", "simpson", "trapezoid"]
    smooth_errs = {m: [] for m in methods}
    kink_errs = {m: [] for m in methods}
    smooth_log = {m: [] for m in methods}
    kink_log = {m: [] for m in methods}

    for seed in SEEDS:
        fs, ex_s = make_smooth_integrand(seed)
        fk, ex_k = make_kink_integrand(seed)
        for m, fn in [
            ("gauss_legendre", lambda g: quad_gauss_legendre(g, 16)),
            ("clenshaw_curtis", lambda g: quad_clenshaw_curtis(g, 16)),
            ("simpson", lambda g: quad_composite_simpson(g, 15)),
            ("trapezoid", lambda g: quad_composite_trapezoid(g, 16)),
        ]:
            es = max(abs(fn(fs) - ex_s), 1e-16)
            ek = max(abs(fn(fk) - ex_k), 1e-16)
            smooth_errs[m].append(es)
            kink_errs[m].append(ek)
            smooth_log[m].append(math.log10(es))
            kink_log[m].append(math.log10(ek))

    gl_s = np.array(smooth_log["gauss_legendre"])
    tests_smooth = {
        b: paired_t_test(gl_s, np.array(smooth_log[b]))
        for b in ("clenshaw_curtis", "simpson", "trapezoid")
    }
    gl_k = np.array(kink_log["gauss_legendre"])
    tests_kink = {
        b: paired_t_test(gl_k, np.array(kink_log[b]))
        for b in ("clenshaw_curtis", "simpson", "trapezoid")
    }

    all_smooth_sig = all(t["significant"] for t in tests_smooth.values())
    kink_collapsed = not any(t["significant"] for t in tests_kink.values())
    if all_smooth_sig and kink_collapsed:
        verdict = "成立"
    elif all_smooth_sig:
        verdict = "有条件成立"
    else:
        verdict = "部分成立"

    summary = {
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit": T_CRIT_DF11,
        "verdict": verdict,
        "smooth_mean_log10_err": {m: float(np.mean(smooth_log[m])) for m in methods},
        "smooth_median_abs_err": {m: float(np.median(smooth_errs[m])) for m in methods},
        "kink_mean_log10_err": {m: float(np.mean(kink_log[m])) for m in methods},
        "kink_median_abs_err": {m: float(np.median(kink_errs[m])) for m in methods},
        "paired_t_smooth_gl_vs": tests_smooth,
        "paired_t_kink_gl_vs": tests_kink,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), dpi=150)
    labels = ["Gauss-\nLegendre\n(N=16)", "Clenshaw-\nCurtis\n(N=16)", "Composite\nSimpson\n(N=15)", "Composite\nTrapezoid\n(N=16)"]
    colors = ["#2563eb", "#0891b2", "#d97706", "#dc2626"]

    for ax, title, data_dict in [
        (axes[0], "Smooth Analytic Integrands (12 seeds)", smooth_log),
        (axes[1], "Non-Smooth C0 Kink |x - c| (12 seeds)", kink_log),
    ]:
        means = [np.mean(data_dict[m]) for m in methods]
        sds = [np.std(data_dict[m], ddof=1) for m in methods]
        bars = ax.bar(labels, means, yerr=sds, capsize=4, color=colors, alpha=0.88)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean log10(|Error|)  (lower is better)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        low_lim = min(m - s for m, s in zip(means, sds))
        pad = max(0.35, 0.14 * abs(low_lim))
        ax.set_ylim(low_lim - pad * 1.45, 0.2)
        for bar, val, sd in zip(bars, means, sds):
            ax.text(bar.get_x() + bar.get_width() / 2, val - sd - pad * 0.2,
                    f"{val:.2f}", ha="center", va="top", fontsize=8.5, color="#111")

    fig.suptitle(f"Numerical Quadrature Precision Benchmark (df=11, Verdict: {VERDICT_EN[verdict]})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return summary


def run_self_test() -> None:
    # Exactness on polynomial x^6: integral on [-1,1] = 2/7
    exact = 2.0 / 7.0
    assert abs(quad_gauss_legendre(lambda x: x**6, 16) - exact) < 1e-14
    assert abs(quad_clenshaw_curtis(lambda x: x**6, 16) - exact) < 1e-14
    assert abs(quad_composite_simpson(lambda x: x**2, 15) - 2.0 / 3.0) < 1e-14
    assert abs(quad_composite_trapezoid(lambda x: x + 1.0, 16) - 2.0) < 1e-14
    print("[PASS] P11 Quadrature self-test (4/4 assertions)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        res = run_benchmark()
        print(json.dumps(res, indent=2, ensure_ascii=False))
