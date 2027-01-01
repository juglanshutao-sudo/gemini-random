#!/usr/bin/env python3
"""P13 Exploratory R&D Lab: Randomized Quasi-Monte Carlo (Scrambled Sobol & Shifted Halton) vs Crude MC & Stratified/LHS.

Hypothesis: Under equal sample budget (N=1024 function evaluations), Randomized QMC (Scrambled Sobol
and Cranley-Patterson Shifted Halton) achieves >=3x lower RMSE than Crude Monte Carlo across Smooth 2D
integrands, Discontinuous 2D indicator integrands, and High-Dimensional (12D) product+pairwise integrands (12 seeds).
Failure criterion: On Discontinuous 2D indicator (unbounded Hardy-Krause variation) and High-D 12D
(curse of dimensionality / Halton prime-base correlation at N=1024), QMC loses its >=3x RMSE advantage
over Crude MC, yielding an honest verdict '有条件成立'.
"""
import json, math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import qmc

SEEDS = list(range(301, 313))  # 12 seeds
N_SAMPLES = 1024
T_CRIT = 2.201
PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]


def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean = sum(diffs) / n
    var = sum((x - mean) ** 2 for x in diffs) / (n - 1)
    if var <= 0.0:
        return 0.0 if mean == 0.0 else (1e6 if mean > 0 else -1e6)
    return mean / math.sqrt(var / n)


def van_der_corput(n, base):
    vdc, denom = 0.0, 1.0
    while n > 0:
        denom *= base
        n, rem = divmod(n, base)
        vdc += rem / denom
    return vdc


def halton_points(n, dim, shift):
    pts = np.empty((n, dim), dtype=float)
    for d in range(dim):
        b = PRIMES[d]
        for i in range(n):
            pts[i, d] = (van_der_corput(i + 1, b) + shift[d]) % 1.0
    return pts


def sobol_points(n, dim, seed):
    sampler = qmc.Sobol(d=dim, scramble=True, seed=seed)
    return sampler.random(n)


def stratified_2d(n_side, rng):
    pts = []
    for i in range(n_side):
        for j in range(n_side):
            pts.append([(i + rng.random()) / n_side, (j + rng.random()) / n_side])
    return np.array(pts)


def stratified_12d(n, rng):
    pts = np.empty((n, 12), dtype=float)
    for d in range(12):
        perm = rng.permutation(n)
        pts[:, d] = (perm + rng.random(n)) / n
    return pts


def eval_integrand(regime, pts):
    if regime == "smooth_2d":
        # f(x,y) = exp(x) * sin(pi*y), exact integral = (e - 1) * (2/pi)
        vals = np.exp(pts[:, 0]) * np.sin(math.pi * pts[:, 1])
        exact = (math.e - 1.0) * (2.0 / math.pi)
    elif regime == "discontinuous_2d":
        # Quarter-disk indicator x^2 + y^2 <= 0.75^2, exact = pi * 0.75^2 / 4
        r2 = pts[:, 0] ** 2 + pts[:, 1] ** 2
        vals = (r2 <= 0.75 ** 2).astype(float)
        exact = math.pi * (0.75 ** 2) / 4.0
    elif regime == "high_dim_12d":
        # f(x) = prod_{d=1..12} (1 + 1.2*(x_d - 0.5)) + 4*(x_11 - 0.5)*(x_12 - 0.5), exact = 1.0
        vals = np.prod(1.0 + 1.2 * (pts - 0.5), axis=1) + 4.0 * (pts[:, 10] - 0.5) * (pts[:, 11] - 0.5)
        exact = 1.0
    else:
        raise ValueError(regime)
    return float(np.mean(vals)), exact


def main():
    out_dir = Path(__file__).resolve().parent
    regimes = [("smooth_2d", 2), ("discontinuous_2d", 2), ("high_dim_12d", 12)]
    summary = {}
    for reg, dim in regimes:
        mc_err, sobol_err, halton_err, strat_err = [], [], [], []
        for s in SEEDS:
            rng = np.random.default_rng(s)
            p_mc = rng.random((N_SAMPLES, dim))
            e_mc, exact = eval_integrand(reg, p_mc)
            p_sb = sobol_points(N_SAMPLES, dim, s)
            e_sb, _ = eval_integrand(reg, p_sb)
            shift = rng.random(dim)
            p_ht = halton_points(N_SAMPLES, dim, shift)
            e_ht, _ = eval_integrand(reg, p_ht)
            p_st = stratified_2d(32, rng) if dim == 2 else stratified_12d(N_SAMPLES, rng)
            e_st, _ = eval_integrand(reg, p_st)
            mc_err.append(abs(e_mc - exact))
            sobol_err.append(abs(e_sb - exact))
            halton_err.append(abs(e_ht - exact))
            strat_err.append(abs(e_st - exact))

        rmse_mc = math.sqrt(sum(e * e for e in mc_err) / len(mc_err))
        rmse_sb = math.sqrt(sum(e * e for e in sobol_err) / len(sobol_err))
        rmse_ht = math.sqrt(sum(e * e for e in halton_err) / len(halton_err))
        rmse_st = math.sqrt(sum(e * e for e in strat_err) / len(strat_err))
        ratio_sb = rmse_mc / max(rmse_sb, 1e-12)
        ratio_ht = rmse_mc / max(rmse_ht, 1e-12)
        t_sb = paired_t(mc_err, sobol_err)
        t_ht = paired_t(mc_err, halton_err)
        summary[reg] = {
            "mc_mae": float(np.mean(mc_err)), "mc_std": float(np.std(mc_err, ddof=1)), "mc_rmse": rmse_mc,
            "sobol_mae": float(np.mean(sobol_err)), "sobol_std": float(np.std(sobol_err, ddof=1)), "sobol_rmse": rmse_sb,
            "halton_mae": float(np.mean(halton_err)), "halton_std": float(np.std(halton_err, ddof=1)), "halton_rmse": rmse_ht,
            "strat_mae": float(np.mean(strat_err)), "strat_std": float(np.std(strat_err, ddof=1)), "strat_rmse": rmse_st,
            "mc_to_sobol_rmse_ratio": ratio_sb,
            "mc_to_halton_rmse_ratio": ratio_ht,
            "paired_t_mc_minus_sobol": t_sb,
            "paired_t_mc_minus_halton": t_ht,
            "sobol_3x_better": bool(ratio_sb >= 3.0 and t_sb > T_CRIT),
            "halton_3x_better": bool(ratio_ht >= 3.0 and t_ht > T_CRIT),
        }

    s2_ok = summary["smooth_2d"]["sobol_3x_better"] and summary["smooth_2d"]["halton_3x_better"]
    d2_ok = summary["discontinuous_2d"]["sobol_3x_better"] and summary["discontinuous_2d"]["halton_3x_better"]
    h12_ok = summary["high_dim_12d"]["sobol_3x_better"] and summary["high_dim_12d"]["halton_3x_better"]
    verdict = "成立" if (s2_ok and d2_ok and h12_ok) else ("有条件成立" if s2_ok else "已否证")

    res = {
        "experiment": "P13 Scrambled Sobol & Shifted Halton QMC vs Crude MC & Stratified/LHS Integration",
        "n_samples": N_SAMPLES, "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT,
        "verdict": verdict,
        "regimes": summary,
    }
    (out_dir / "experiment_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(9.0, 5.0), dpi=140)
    x = np.arange(len(regimes))
    width = 0.2
    labels = ["Smooth 2D\n(exp·sin)", "Discontinuous 2D\n(Quarter-Disk)", "High-Dim 12D\n(Product+Pairwise)"]
    for i, (key, name, color) in enumerate([
        ("mc", "Crude Monte Carlo", "#64748b"),
        ("sobol", "Scrambled Sobol QMC", "#0284c7"),
        ("halton", "Shifted Halton QMC", "#7c3aed"),
        ("strat", "Stratified / LHS", "#10b981"),
    ]):
        maes = [summary[r][f"{key}_mae"] for r, _ in regimes]
        stds = [summary[r][f"{key}_std"] for r, _ in regimes]
        # Symmetric upper error bar on log scale; lower capped to keep positive
        yerr_lo = [min(sd, m * 0.7) for m, sd in zip(maes, stds)]
        bars = ax.bar(x + (i - 1.5) * width, maes, width, yerr=[yerr_lo, stds], capsize=2.5, label=name, color=color, alpha=0.9)
        for j, (b, m, sd) in enumerate(zip(bars, maes, stds)):
            reg_name = regimes[j][0]
            tag = ""
            if key == "sobol" and summary[reg_name]["paired_t_mc_minus_sobol"] <= T_CRIT:
                tag = "\n(n.s.)"
            elif key == "halton" and summary[reg_name]["paired_t_mc_minus_halton"] <= T_CRIT:
                tag = "\n(n.s.)"
            ax.text(b.get_x() + b.get_width() / 2, (m + sd) * 1.12, (f"{m:.1e}{tag}" if m < 5e-4 else f"{m:.4f}{tag}"), ha="center", va="bottom", fontsize=6.8)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9.5)
    ax.set_ylabel("Integration MAE ± 1 SD (log scale, lower is better)")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    ax.set_title(f"Scrambled Sobol & Shifted Halton QMC vs Crude MC & Stratified/LHS (N={N_SAMPLES}, 12 seeds) | Verdict: {en_v}", fontsize=9.1)
    ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
    ax.set_ylim(1e-5, 1.5)
    ax.legend(frameon=True, fontsize=8.2, ncol=4, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P13_DONE verdict={verdict}")
    for r, _ in regimes:
        s = summary[r]
        print(f"  {r}: MC_RMSE={s['mc_rmse']:.5f} Sobol_RMSE={s['sobol_rmse']:.5f} ({s['mc_to_sobol_rmse_ratio']:.2f}x, t={s['paired_t_mc_minus_sobol']:+.2f}) Halton_RMSE={s['halton_rmse']:.5f} ({s['mc_to_halton_rmse_ratio']:.2f}x, t={s['paired_t_mc_minus_halton']:+.2f})")


if __name__ == "__main__":
    main()
