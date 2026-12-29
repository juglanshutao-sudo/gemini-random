#!/usr/bin/env python3
"""
P12 Exploratory R&D: Differential Privacy Mechanism Utility–Privacy Tradeoff Lab.

Refutable Hypotheses:
- H1 (Laplace vs Gaussian Utility Crossover under Composition): For k=20 repeated mean queries with
  target delta=1e-5, Gaussian mechanism under Advanced/zCDP composition achieves >= 35% lower RMSE
  than Laplace under Basic composition at total budget eps_total=2.0 (12 seeds).
  Failure criterion: Gaussian zCDP RMSE reduction over Laplace Basic is < 35%.
- H2 (Heavy-Tail Clipping Bias Dominance): On heavy-tailed Pareto(alpha=2.5) income data (N=2000),
  naive high-bound clipping (C=50) loses to optimal clipping (C=6) by >= 3x RMSE at eps=0.5, while at
  high budget (eps=8.0) tight clipping (C=3) suffers >= 2x higher RMSE than C=15 due to bias dominance.
  Failure criterion: Either regime fails to show the predicted >= 3x / >= 2x RMSE separation.
"""
import argparse
import json
import math
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def gaussian_sigma_zcdp(sens: float, eps_total: float, delta: float, k: int) -> float:
    """Exact zCDP conversion: rho_total such that eps = rho + 2*sqrt(rho*log(1/delta)), split across k queries."""
    log_inv_d = math.log(1.0 / delta)
    # Solve sqrt(rho)^2 + 2*sqrt(log_inv_d)*sqrt(rho) - eps_total = 0
    sqrt_rho = -math.sqrt(log_inv_d) + math.sqrt(log_inv_d + eps_total)
    rho_total = max(1e-12, sqrt_rho * sqrt_rho)
    rho_per_q = rho_total / k
    # Gaussian with variance sigma^2 satisfies rho = sens^2 / (2*sigma^2)
    return sens / math.sqrt(2.0 * rho_per_q)


def run_composition_experiment(seeds: int = 12, n: int = 1000, k: int = 20, delta: float = 1e-5):
    eps_grid = [0.5, 1.0, 2.0, 4.0, 8.0]
    methods = ["Laplace_Basic", "Gaussian_Basic", "Gaussian_zCDP"]
    rmse = {m: {e: [] for e in eps_grid} for m in methods}

    for s in range(seeds):
        rng = np.random.default_rng(100 + s)
        # k bounded [0, 1] queries (each is mean of N records -> sensitivity 1/N)
        X = rng.beta(2.0, 5.0, size=(k, n))
        true_means = X.mean(axis=1)
        sens = 1.0 / n
        for eps_tot in eps_grid:
            eps_q = eps_tot / k
            # 1. Laplace under Basic Composition
            lap_noise = rng.laplace(0.0, sens / eps_q, size=k)
            rmse["Laplace_Basic"][eps_tot].append(float(np.sqrt(np.mean(lap_noise ** 2))))

            # 2. Gaussian under Basic Composition (delta_q = delta / k)
            sigma_basic = sens * math.sqrt(2.0 * math.log(1.25 / (delta / k))) / eps_q
            g_basic = rng.normal(0.0, sigma_basic, size=k)
            rmse["Gaussian_Basic"][eps_tot].append(float(np.sqrt(np.mean(g_basic ** 2))))

            # 3. Gaussian under zCDP Composition
            sigma_zcdp = gaussian_sigma_zcdp(sens, eps_tot, delta, k)
            g_zcdp = rng.normal(0.0, sigma_zcdp, size=k)
            rmse["Gaussian_zCDP"][eps_tot].append(float(np.sqrt(np.mean(g_zcdp ** 2))))

    summary = {
        m: {str(e): round(float(np.mean(rmse[m][e])), 6) for e in eps_grid}
        for m in methods
    }
    return eps_grid, summary


def run_clipping_experiment(seeds: int = 12, n: int = 2000):
    eps_grid = [0.25, 0.5, 1.0, 2.0, 4.0, 8.0]
    clips = [3.0, 6.0, 15.0, 50.0]
    rmse = {c: {e: [] for e in eps_grid} for c in clips}

    for s in range(seeds):
        rng = np.random.default_rng(700 + s)
        # Heavy-tailed Pareto(alpha=2.5) shifted to >= 0 (finite mean = 1/(alpha-1) = 0.6667, heavy tail)
        data = rng.pareto(2.5, size=n)
        true_mean = float(np.mean(data))
        for c in clips:
            clipped_mean = float(np.mean(np.minimum(data, c)))
            sens = c / n
            for e in eps_grid:
                noisy = clipped_mean + rng.laplace(0.0, sens / e, size=25)
                rmse[c][e].append(float(np.sqrt(np.mean((noisy - true_mean) ** 2))))

    summary = {
        f"C={int(c)}": {str(e): round(float(np.mean(rmse[c][e])), 6) for e in eps_grid}
        for c in clips
    }
    return eps_grid, summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        _, s1 = run_composition_experiment(seeds=2)
        _, s2 = run_clipping_experiment(seeds=2)
        assert s1["Gaussian_zCDP"]["2.0"] < s1["Laplace_Basic"]["2.0"]
        assert "C=6" in s2
        print("dp_lab self-test: PASS")
        return 0

    eps1, comp_sum = run_composition_experiment(seeds=args.seeds)
    eps2, clip_sum = run_clipping_experiment(seeds=args.seeds)

    lap2 = comp_sum["Laplace_Basic"]["2.0"]
    zcdp2 = comp_sum["Gaussian_zCDP"]["2.0"]
    h1_reduction_pct = (1.0 - zcdp2 / lap2) * 100.0

    ratio_low_eps = clip_sum["C=50"]["0.5"] / clip_sum["C=6"]["0.5"]
    ratio_high_eps = clip_sum["C=3"]["8.0"] / clip_sum["C=15"]["8.0"]

    results = {
        "seeds": args.seeds,
        "composition_k20_delta1e-5": comp_sum,
        "heavy_tail_clipping_pareto2_5": clip_sum,
        "derived_metrics": {
            "h1_zcdp_vs_laplace_reduction_pct_at_eps2": round(h1_reduction_pct, 2),
            "h2_c50_over_c6_rmse_ratio_at_eps0_5": round(ratio_low_eps, 2),
            "h2_c3_over_c15_rmse_ratio_at_eps8_0": round(ratio_high_eps, 2),
        },
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)
    for m, col in [("Laplace_Basic", "#e74c3c"), ("Gaussian_Basic", "#f39c12"), ("Gaussian_zCDP", "#27ae60")]:
        ys = [comp_sum[m][str(e)] for e in eps1]
        axes[0].plot(eps1, ys, marker="o", label=m, color=col, linewidth=2)
    axes[0].set_xscale("log")
    axes[0].set_yscale("log")
    axes[0].set_title("20-Query Composition RMSE vs Total ε (δ=1e-5)")
    axes[0].set_xlabel("Total Privacy Budget ε")
    axes[0].set_ylabel("Mean Query RMSE (log scale)")
    axes[0].grid(alpha=0.25, which="both")
    axes[0].legend(fontsize=8)

    for label, col in [("C=3", "#8e44ad"), ("C=6", "#2980b9"), ("C=15", "#27ae60"), ("C=50", "#e74c3c")]:
        ys = [clip_sum[label][str(e)] for e in eps2]
        axes[1].plot(eps2, ys, marker="s", label=label, color=col, linewidth=2)
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_title("Heavy-Tail Pareto(2.5) Clipping Bias vs DP Noise")
    axes[1].set_xlabel("Privacy Budget ε")
    axes[1].set_ylabel("Mean Estimation RMSE (log scale)")
    axes[1].grid(alpha=0.25, which="both")
    axes[1].legend(fontsize=8)

    fig.suptitle(f"P12 Differential Privacy Utility–Privacy Tradeoffs ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
