#!/usr/bin/env python3
"""
Batch 48 P11 Exploratory Lab:
Gauss-Hermite Quadrature vs Truncated Trapezoid, Truncated Simpson, and Gaussian Importance Sampling
on Unbounded Gaussian-Weighted Integrals int_{-inf}^{inf} exp(-x^2) f(x) dx.
"""
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4801, 4813))
T_CRIT = 2.201  # two-sided 95% t critical value for df = 11
N_EVALS = 21    # strictly equal function evaluation budget per method
TRUNC_L = 6.0   # truncation domain [-L, L] for Trapezoid & Simpson


def exact_regime_a(omega, phi, c, alpha):
    """High-precision reference via 20,000-node composite Simpson on [-14, 14]."""
    L = 14.0
    n = 20000
    x = np.linspace(-L, L, n + 1)
    h = (2.0 * L) / n
    y = np.exp(-x * x) * (np.cos(omega * x + phi) + c / (1.0 + alpha * x * x))
    w = np.ones(n + 1)
    w[1:n:2] = 4.0
    w[2:n - 1:2] = 2.0
    return float((h / 3.0) * np.dot(w, y))


def exact_regime_b(x0, x1, b):
    """Closed-form exact integral for f(x) = |x - x0| + b * 1_{x > x1} * exp(-0.1 x^2)."""
    sqrt_pi = math.sqrt(math.pi)
    # Part 1: int_{-inf}^{inf} exp(-x^2) |x - x0| dx
    # = exp(-x0^2) + x0 * sqrt(pi) * erf(x0)
    part1 = math.exp(-x0 * x0) + x0 * sqrt_pi * math.erf(x0)
    # Part 2: b * int_{x1}^{inf} exp(-1.1 x^2) dx
    # Let u = sqrt(1.1) x -> du = sqrt(1.1) dx
    # = b * (sqrt(pi) / (2 * sqrt(1.1))) * erfc(sqrt(1.1) * x1)
    part2 = b * (sqrt_pi / (2.0 * math.sqrt(1.1))) * math.erfc(math.sqrt(1.1) * x1)
    return float(part1 + part2)


def eval_methods(f_func, exact_val, rng_mc):
    """Evaluate all 4 methods under strictly equal N_EVALS = 21 function evaluations."""
    # 1. Gauss-Hermite (21 nodes)
    gh_x, gh_w = np.polynomial.hermite.hermgauss(N_EVALS)
    gh_est = float(np.dot(gh_w, f_func(gh_x)))

    # 2. Truncated Trapezoid on [-TRUNC_L, TRUNC_L] (21 nodes)
    tx = np.linspace(-TRUNC_L, TRUNC_L, N_EVALS)
    th = (2.0 * TRUNC_L) / (N_EVALS - 1)
    ty = np.exp(-tx * tx) * f_func(tx)
    tw = np.ones(N_EVALS)
    tw[0] = 0.5
    tw[-1] = 0.5
    trap_est = float(th * np.dot(tw, ty))

    # 3. Truncated Composite Simpson on [-TRUNC_L, TRUNC_L] (21 nodes, 20 intervals)
    sw = np.ones(N_EVALS)
    sw[1:N_EVALS - 1:2] = 4.0
    sw[2:N_EVALS - 2:2] = 2.0
    simp_est = float((th / 3.0) * np.dot(sw, ty))

    # 4. Gaussian Importance Sampling MC: exp(-x^2) = sqrt(pi) * N(0, 1/2)
    mc_x = rng_mc.normal(loc=0.0, scale=1.0 / math.sqrt(2.0), size=N_EVALS)
    mc_est = float(math.sqrt(math.pi) * np.mean(f_func(mc_x)))

    denom = max(abs(exact_val), 1e-12)
    errs = {}
    for name, est in [
        ("gauss_hermite", gh_est),
        ("trunc_trapezoid", trap_est),
        ("trunc_simpson", simp_est),
        ("importance_mc", mc_est),
    ]:
        rel_err = abs(est - exact_val) / denom
        errs[name] = rel_err
    return errs


def paired_t_stats(vals_a, vals_b):
    """Compute paired difference (a - b), mean diff, std, t-stat (df=11), win flag."""
    diff = np.array(vals_a, dtype=float) - np.array(vals_b, dtype=float)
    dm = float(np.mean(diff))
    sd = float(np.std(diff, ddof=1))
    if abs(dm) < 1e-9:
        t_stat = 0.0
    elif sd < 1e-12:
        t_stat = -999.0 if dm < 0 else 999.0
    else:
        t_stat = dm / (sd / math.sqrt(len(diff)))
    # Lower log10(rel_err) is better -> a beats b if dm < -1e-3 and t < -T_CRIT
    a_beats_b = bool(dm < -1e-3 and t_stat < -T_CRIT)
    b_beats_a = bool(dm > 1e-3 and t_stat > T_CRIT)
    return {
        "mean_diff": round(dm, 4),
        "std_diff": round(sd, 4),
        "t_stat": round(t_stat, 3),
        "df": len(diff) - 1,
        "t_crit": T_CRIT,
        "gh_significantly_better": a_beats_b,
        "baseline_significantly_better": b_beats_a,
    }


def run_experiment():
    t0 = time.perf_counter()
    methods = ["gauss_hermite", "trunc_trapezoid", "trunc_simpson", "importance_mc"]
    regimes_data = {"regime_a_smooth": {m: [] for m in methods}, "regime_b_nonsmooth": {m: [] for m in methods}}
    floor_hits = {"regime_a_smooth": {m: 0 for m in methods}, "regime_b_nonsmooth": {m: 0 for m in methods}}
    FLOOR = 1e-14

    for seed in SEEDS:
        # Distinct RNG streams per regime
        rng_a = np.random.default_rng(seed * 10 + 1)
        rng_a_mc = np.random.default_rng(seed * 10 + 2)
        omega = float(rng_a.uniform(1.6, 2.8))
        phi = float(rng_a.uniform(0.0, 2.0 * math.pi))
        c = float(rng_a.uniform(0.5, 1.2))
        alpha = float(rng_a.uniform(0.35, 0.85))
        ref_a = exact_regime_a(omega, phi, c, alpha)
        errs_a = eval_methods(lambda x: np.cos(omega * x + phi) + c / (1.0 + alpha * x * x), ref_a, rng_a_mc)
        for m in methods:
            if errs_a[m] <= FLOOR:
                floor_hits["regime_a_smooth"][m] += 1
            regimes_data["regime_a_smooth"][m].append(math.log10(max(errs_a[m], FLOOR)))

        rng_b = np.random.default_rng(seed * 10 + 3)
        rng_b_mc = np.random.default_rng(seed * 10 + 4)
        x0 = float(rng_b.uniform(-0.85, 0.85))
        x1 = float(rng_b.uniform(-0.75, 0.75))
        b = float(rng_b.uniform(0.4, 1.1))
        ref_b = exact_regime_b(x0, x1, b)
        errs_b = eval_methods(lambda x: np.abs(x - x0) + b * (x > x1).astype(float) * np.exp(-0.1 * x * x), ref_b, rng_b_mc)
        for m in methods:
            if errs_b[m] <= FLOOR:
                floor_hits["regime_b_nonsmooth"][m] += 1
            regimes_data["regime_b_nonsmooth"][m].append(math.log10(max(errs_b[m], FLOOR)))

    summary = {}
    for reg_name, m_dict in regimes_data.items():
        means = {m: round(float(np.mean(v)), 4) for m, v in m_dict.items()}
        stds = {m: round(float(np.std(v, ddof=1)), 4) for m, v in m_dict.items()}
        comps = {}
        for base in ["trunc_trapezoid", "trunc_simpson", "importance_mc"]:
            comps[f"gh_vs_{base}"] = paired_t_stats(m_dict["gauss_hermite"], m_dict[base])
        summary[reg_name] = {
            "mean_log10_rel_err": means,
            "std_log10_rel_err": stds,
            "floor_censoring_hits": floor_hits[reg_name],
            "paired_tests": comps,
        }

    # Determine official verdict strictly from paired tests
    a_wins_all = all(v["gh_significantly_better"] for v in summary["regime_a_smooth"]["paired_tests"].values())
    b_wins_all = all(v["gh_significantly_better"] for v in summary["regime_b_nonsmooth"]["paired_tests"].values())
    a_wins_any = any(v["gh_significantly_better"] for v in summary["regime_a_smooth"]["paired_tests"].values())
    b_wins_any = any(v["gh_significantly_better"] for v in summary["regime_b_nonsmooth"]["paired_tests"].values())

    if a_wins_all and b_wins_all:
        verdict_zh, verdict_en = "成立", "SUPPORTED"
    elif a_wins_all and not b_wins_all:
        verdict_zh, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif a_wins_any or b_wins_any:
        verdict_zh, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_zh, verdict_en = "已否证", "REFUTED"

    elapsed = round(time.perf_counter() - t0, 3)
    out = {
        "project_id": "gauss-hermite-vs-trapezoid-mc-unbounded-lab--gem48t9--p11",
        "budget": {"n_evals": N_EVALS, "trunc_domain": [-TRUNC_L, TRUNC_L], "seeds": SEEDS},
        "verdict_zh": verdict_zh,
        "verdict_en": verdict_en,
        "elapsed_sec": elapsed,
        "summary": summary,
    }

    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    # Plot benchmark_plot.png (ASCII-only labels)
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    labels = ["Gauss-Hermite", "Trunc Trapezoid", "Trunc Simpson", "Importance MC"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    titles = [
        "Regime A: Smooth Analytic (N=21 evals)",
        "Regime B: Non-Smooth Kink+Jump (N=21 evals)",
    ]
    for ax, (reg_key, title) in zip(axes, zip(["regime_a_smooth", "regime_b_nonsmooth"], titles)):
        m_means = [summary[reg_key]["mean_log10_rel_err"][m] for m in methods]
        m_stds = [summary[reg_key]["std_log10_rel_err"][m] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, m_means, yerr=m_stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        ax.axhline(0, color="#64748b", linewidth=0.7, linestyle="--")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9, rotation=12)
        ax.set_ylabel("Mean log10(Relative Error) (Lower is Better)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle=":", alpha=0.5)
        for bar, val in zip(bars, m_means):
            y_txt = val - 0.35 if val < -0.6 else val + 0.12
            ax.text(bar.get_x() + bar.get_width() / 2.0, y_txt, f"{val:.2f}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#0f172a")

    fig.suptitle(f"P11 Unbounded Gaussian Quadrature Benchmark | Verdict: {verdict_en} (12 seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    run_experiment()
