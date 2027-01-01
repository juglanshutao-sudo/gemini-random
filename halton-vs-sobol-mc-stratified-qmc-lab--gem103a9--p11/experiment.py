#!/usr/bin/env python3
"""Exploratory R&D: Halton vs Sobol vs Latin-Hypercube Stratified vs Crude Monte Carlo QMC Integration."""
import json, math, os, random
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import qmc

SEEDS = list(range(10301, 10313))
T_CRIT_11 = 2.201
N_SAMPLES = 2048

def paired_t_stat(a, b):
    diffs = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_d = float(np.mean(diffs))
    sd = float(np.std(diffs, ddof=1))
    t_val = mean_d / (sd / math.sqrt(len(diffs))) if sd > 1e-15 else 0.0
    return mean_d, sd, float(t_val)

def genz_product_integrand(pts):
    """Smooth separable integrand: prod_{j=1}^d (1 + c_j * (cos(pi*x_j) + x_j^2 - 1/3)), exact integral = 1.0."""
    d = pts.shape[1]
    c = np.array([0.8 / (1.0 + 0.25 * j) for j in range(d)])
    # exact integral of (1 + c_j*(x_j - 0.5)) on [0,1] is 1.0, add quadratic smooth term
    # f(x) = prod_j (1 + c_j*(cos(pi*x_j) + x_j^2 - 1/3)) -> integral of each factor = 1.0
    vals = 1.0 + c * (np.cos(np.pi * pts) + pts**2 - 1.0/3.0)
    return np.prod(vals, axis=1)

def run_dim(d):
    methods = ["Halton_Unscrambled", "Sobol_Scrambled", "LHS_Stratified", "Crude_MC"]
    errs = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        # 1. Halton (unscrambled + Cranley-Patterson random shift mod 1 for unbiased variance)
        h_eng = qmc.Halton(d=d, scramble=False)
        shift = rng.random(d)
        pts_h = (h_eng.random(N_SAMPLES) + shift) % 1.0
        errs["Halton_Unscrambled"].append(abs(float(np.mean(genz_product_integrand(pts_h))) - 1.0))

        # 2. Sobol (Owen-scrambled)
        s_eng = qmc.Sobol(d=d, scramble=True, seed=seed)
        pts_s = s_eng.random(N_SAMPLES)
        errs["Sobol_Scrambled"].append(abs(float(np.mean(genz_product_integrand(pts_s))) - 1.0))

        # 3. Latin Hypercube Stratified
        l_eng = qmc.LatinHypercube(d=d, seed=seed)
        pts_l = l_eng.random(N_SAMPLES)
        errs["LHS_Stratified"].append(abs(float(np.mean(genz_product_integrand(pts_l))) - 1.0))

        # 4. Crude Monte Carlo
        pts_m = rng.random((N_SAMPLES, d))
        errs["Crude_MC"].append(abs(float(np.mean(genz_product_integrand(pts_m))) - 1.0))

    summary = {m: {"mean_abs_err": float(np.mean(v)), "std": float(np.std(v, ddof=1)), "per_seed": v}
               for m, v in errs.items()}
    comparisons = {}
    for other in ("Sobol_Scrambled", "LHS_Stratified", "Crude_MC"):
        md, sd, tv = paired_t_stat(errs["Halton_Unscrambled"], errs[other])
        comparisons[f"Halton_vs_{other}"] = {
            "mean_diff": md, "std_diff": sd, "t_stat": tv, "df": len(SEEDS) - 1,
            "t_crit": T_CRIT_11, "significant": abs(tv) > T_CRIT_11
        }
    return summary, comparisons

def main():
    s4, c4 = run_dim(4)
    s12, c12 = run_dim(12)

    halton_beats_mc_4 = c4["Halton_vs_Crude_MC"]["mean_diff"] < 0 and c4["Halton_vs_Crude_MC"]["significant"]
    halton_beats_lhs_4 = c4["Halton_vs_LHS_Stratified"]["mean_diff"] < 0 and c4["Halton_vs_LHS_Stratified"]["significant"]
    halton_beats_sobol_12 = c12["Halton_vs_Sobol_Scrambled"]["mean_diff"] < 0 and c12["Halton_vs_Sobol_Scrambled"]["significant"]
    if halton_beats_mc_4 and halton_beats_lhs_4 and halton_beats_sobol_12:
        verdict = "成立"
    elif halton_beats_mc_4 and halton_beats_lhs_4 and not halton_beats_sobol_12:
        verdict = "有条件成立"
    else:
        verdict = "部分成立" if (halton_beats_mc_4 or halton_beats_lhs_4) else "已否证"

    results = {
        "experiment": "Halton vs Sobol vs LHS vs Crude MC QMC Integration",
        "seeds": SEEDS,
        "n_samples": N_SAMPLES,
        "hypothesis": "Cranley-Patterson shifted Halton significantly outperforms Crude MC and LHS in d=4 and remains competitive with or beats Owen-scrambled Sobol in d=12.",
        "failure_criterion": "Verdict is downgraded if Halton fails to significantly beat Crude MC/LHS at d=4 or loses significantly to Owen-scrambled Sobol at d=12 (|t| > 2.201, df=11).",
        "verdict": verdict,
        "d4": {"summary": s4, "comparisons": c4},
        "d12": {"summary": s12, "comparisons": c12},
    }
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Clean publication-grade plot
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=150)
    labels = ["Halton\n(Shifted)", "Sobol\n(Owen)", "LHS\n(Stratified)", "Crude\nMC"]
    keys = ["Halton_Unscrambled", "Sobol_Scrambled", "LHS_Stratified", "Crude_MC"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for ax, dim, summ in [(axes[0], 4, s4), (axes[1], 12, s12)]:
        means = [summ[k]["mean_abs_err"] for k in keys]
        stds = [summ[k]["std"] for k in keys]
        x = np.arange(len(keys))
        yerr_low = [min(sd, m * 0.85) for m, sd in zip(means, stds)]
        bars = ax.bar(x, means, yerr=[yerr_low, stds], capsize=4, color=colors, alpha=0.88, width=0.58)
        ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Mean Absolute Integration Error (log scale)", fontsize=9)
        ax.set_title(f"d = {dim} (N = {N_SAMPLES}, 12 seeds)", fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}[verdict]
        for bar, m, sd in zip(bars, means, stds):
            top = (m + sd) * 1.25
            ax.text(bar.get_x() + bar.get_width()/2, top, f"{m:.2e}",
                    ha="center", va="bottom", fontsize=8)
        ax.set_ylim(min(means) * 0.25, max(m + sd for m, sd in zip(means, stds)) * 2.8)
    fig.suptitle(f"QMC Integration Accuracy: Halton vs Sobol vs LHS vs MC  |  Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P11 DONE | verdict={verdict} | d4 Halton={s4['Halton_Unscrambled']['mean_abs_err']:.2e} Sobol={s4['Sobol_Scrambled']['mean_abs_err']:.2e} MC={s4['Crude_MC']['mean_abs_err']:.2e} | d12 Halton={s12['Halton_Unscrambled']['mean_abs_err']:.2e} Sobol={s12['Sobol_Scrambled']['mean_abs_err']:.2e} t(H-S,d12)={c12['Halton_vs_Sobol_Scrambled']['t_stat']:+.2f}")

if __name__ == "__main__":
    main()
