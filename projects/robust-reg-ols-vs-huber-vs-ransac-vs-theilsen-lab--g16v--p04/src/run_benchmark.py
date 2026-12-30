"""Run P04 Robust Regression Benchmark (12 seeds, parameter L2 error, clean MAE, breakdown curve, timing)."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from robust_reg import fit_ols, fit_huber_irls, fit_ransac, fit_theil_sen, generate_robust_regime


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("gaussian_clean", "Gaussian Clean"),
        ("cauchy_heavy_tail", "Cauchy Heavy-Tail"),
        ("vertical_y_outliers_25pct", "25% Y-Outliers"),
        ("bad_leverage_20pct", "20% Bad Leverage (X+Y)"),
    ]
    methods = ["OLS", "Huber IRLS", "RANSAC", "Theil-Sen"]
    seeds = list(range(401, 413))  # 12 seeds

    # Warm-up
    Xw, yw, _, _, _, _ = generate_robust_regime("gaussian_clean", 1, 100, 40, 3)
    fit_huber_irls(Xw, yw); fit_ransac(Xw, yw, seed=1); fit_theil_sen(Xw, yw, seed=1)

    summary = {"metadata": {"seeds": seeds, "n_train": 240, "n_test": 160, "d": 3, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")}, "regimes": {}}
    rng_ord = random.Random(2026)

    for rkey, rlabel in regimes:
        bucket = {m: {"param_err": [], "mae": [], "ms": []} for m in methods}
        for s in seeds:
            Xtr, ytr, Xte, yte, beta_true, b_true = generate_robust_regime(rkey, s)
            order = list(methods)
            rng_ord.shuffle(order)
            for m in order:
                t0 = time.perf_counter()
                if m == "OLS":
                    w, b = fit_ols(Xtr, ytr)
                elif m == "Huber IRLS":
                    w, b = fit_huber_irls(Xtr, ytr)
                elif m == "RANSAC":
                    w, b = fit_ransac(Xtr, ytr, resid_thresh=1.2, seed=s)
                else:
                    w, b = fit_theil_sen(Xtr, ytr, seed=s)
                dt = (time.perf_counter() - t0) * 1000.0
                p_err = float(np.linalg.norm(np.r_[w, b] - np.r_[beta_true, b_true]))
                mae = float(np.mean(np.abs((Xte @ w + b) - yte)))
                bucket[m]["param_err"].append(p_err)
                bucket[m]["mae"].append(mae)
                bucket[m]["ms"].append(dt)
        summary["regimes"][rkey] = {}
        for m, d in bucket.items():
            summary["regimes"][rkey][m] = {
                "param_err_median": round(float(np.median(d["param_err"])), 4),
                "param_err_p25": round(float(np.percentile(d["param_err"], 25)), 4),
                "param_err_p75": round(float(np.percentile(d["param_err"], 75)), 4),
                "mae_median": round(float(np.median(d["mae"])), 4),
                "mae_p25": round(float(np.percentile(d["mae"], 25)), 4),
                "mae_p75": round(float(np.percentile(d["mae"], 75)), 4),
                "ms_median": round(float(np.median(d["ms"])), 2),
                "ms_p25": round(float(np.percentile(d["ms"], 25)), 2),
                "ms_p75": round(float(np.percentile(d["ms"], 75)), 2),
            }

    (out_dir / "robust_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 3-panel chart
    colors = {"OLS": "#c0392b", "Huber IRLS": "#2980b9", "RANSAC": "#1f7a5c", "Theil-Sen": "#d68910"}
    rkeys = [r[0] for r in regimes]
    rlabels = [r[1] for r in regimes]
    x = np.arange(len(rkeys))
    offs = [-0.24, -0.08, 0.08, 0.24]

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), dpi=160)
    for off, m in zip(offs, methods):
        med = [max(summary["regimes"][rk][m]["param_err_median"], 1e-4) for rk in rkeys]
        lo = [max(0.0, med[i] - max(summary["regimes"][rkeys[i]][m]["param_err_p25"], 1e-4)) for i in range(len(rkeys))]
        hi = [max(0.0, summary["regimes"][rkeys[i]][m]["param_err_p75"] - med[i]) for i in range(len(rkeys))]
        axes[0].errorbar(x + off, med, yerr=[lo, hi], fmt="o", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[0].set_yscale("log")
    axes[0].set_xticks(x); axes[0].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[0].set_title("A. Parameter Error $\\|\\hat{\\beta}-\\beta^*\\|_2$ (log, IQR)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("$L_2$ Parameter Error (log)")
    axes[0].grid(True, which="both", alpha=0.25)
    axes[0].legend(fontsize=8, loc="upper left")

    for off, m in zip(offs, methods):
        med = [max(summary["regimes"][rk][m]["mae_median"], 1e-4) for rk in rkeys]
        lo = [max(0.0, med[i] - max(summary["regimes"][rkeys[i]][m]["mae_p25"], 1e-4)) for i in range(len(rkeys))]
        hi = [max(0.0, summary["regimes"][rkeys[i]][m]["mae_p75"] - med[i]) for i in range(len(rkeys))]
        axes[1].errorbar(x + off, med, yerr=[lo, hi], fmt="s", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[1].set_yscale("log")
    axes[1].set_xticks(x); axes[1].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[1].set_title("B. Clean-Test MAE (log, Median & IQR)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Clean Test MAE (log)")
    axes[1].grid(True, which="both", alpha=0.25)

    for off, m in zip(offs, methods):
        med = [summary["regimes"][rk][m]["ms_median"] for rk in rkeys]
        lo = [med[i] - summary["regimes"][rkeys[i]][m]["ms_p25"] for i in range(len(rkeys))]
        hi = [summary["regimes"][rkeys[i]][m]["ms_p75"] - med[i] for i in range(len(rkeys))]
        axes[2].errorbar(x + off, med, yerr=[lo, hi], fmt="^", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[2].set_xticks(x); axes[2].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[2].set_ylim(bottom=0.0)
    axes[2].set_title("C. Single-Thread Fit Time (ms, Zero-Base)", fontsize=11, fontweight="bold")
    axes[2].set_ylabel("Fit Time (ms)")
    axes[2].grid(True, axis="y", alpha=0.25)

    fig.suptitle("Robust Regression Benchmark: OLS vs Huber vs RANSAC vs Theil-Sen (12 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "robust_benchmark.png")
    plt.close(fig)
    print("P04 robust regression benchmark complete.")


if __name__ == "__main__":
    main()
