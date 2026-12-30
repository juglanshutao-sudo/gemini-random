"""V2 Benchmark for Robust Regression: Data-Driven RANSAC, 20 Seeds, Breakdown Curve (0-40% Bad Leverage) & Log-Runtime."""
from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from robust_reg import fit_ols, fit_huber_irls, fit_ransac, fit_theil_sen, generate_contaminated_data


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["gaussian_clean", "y_outliers", "bad_leverage", "cauchy_heavy_tail"]
    methods = ["OLS", "Huber IRLS", "RANSAC (Data-Driven)", "Theil-Sen"]
    seeds = list(range(401, 421))  # 20 seeds for stable clean-Gaussian ordering
    eps_grid = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40]

    metrics = {
        "metadata": {
            "n": 240, "d": 3, "seeds": seeds, "n_seeds": len(seeds),
            "ransac_threshold": "data-driven 2.5 * MAD(prelim_huber_resid)",
            "theil_sen_subsamples": 500,
        },
        "regimes": {},
        "breakdown_bad_leverage": {m: [] for m in methods},
    }

    for reg in regimes:
        metrics["regimes"][reg] = {}
        for m in methods:
            errs, ms_list = [], []
            for sd in seeds:
                X, y, tw, tb = generate_contaminated_data(reg, n=240, d=3, seed=sd)
                t0 = time.perf_counter()
                if m == "OLS":
                    w, b = fit_ols(X, y)
                elif m == "Huber IRLS":
                    w, b = fit_huber_irls(X, y)
                elif m == "RANSAC (Data-Driven)":
                    w, b = fit_ransac(X, y, n_trials=220, resid_thresh=None, seed=sd)
                else:
                    w, b = fit_theil_sen(X, y, max_subsamples=500, seed=sd)
                ms_list.append((time.perf_counter() - t0) * 1000.0)
                errs.append(float(np.linalg.norm(w - tw) / np.linalg.norm(tw)))
            metrics["regimes"][reg][m] = {
                "param_err_median": round(float(np.median(errs)), 4),
                "param_err_p25": round(float(np.percentile(errs, 25)), 4),
                "param_err_p75": round(float(np.percentile(errs, 75)), 4),
                "runtime_median_ms": round(float(np.median(ms_list)), 4),
                "runtime_p25_ms": round(float(np.percentile(ms_list, 25)), 4),
                "runtime_p75_ms": round(float(np.percentile(ms_list, 75)), 4),
            }

    # Breakdown Curve: 0% to 40% Bad Leverage contamination
    for eps in eps_grid:
        for m in methods:
            errs = []
            for sd in seeds[:12]:
                X, y, tw, tb = generate_contaminated_data("bad_leverage", n=240, d=3, seed=sd, eps_frac=eps)
                if m == "OLS":
                    w, _ = fit_ols(X, y)
                elif m == "Huber IRLS":
                    w, _ = fit_huber_irls(X, y)
                elif m == "RANSAC (Data-Driven)":
                    w, _ = fit_ransac(X, y, n_trials=220, resid_thresh=None, seed=sd)
                else:
                    w, _ = fit_theil_sen(X, y, max_subsamples=500, seed=sd)
                errs.append(float(np.linalg.norm(w - tw) / np.linalg.norm(tw)))
            metrics["breakdown_bad_leverage"][m].append({
                "eps": eps,
                "median_err": round(float(np.median(errs)), 4),
                "p25_err": round(float(np.percentile(errs, 25)), 4),
                "p75_err": round(float(np.percentile(errs, 75)), 4),
            })

    (out_dir / "robust_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.1), dpi=160)
    colors = {"OLS": "#64748b", "Huber IRLS": "#2563eb", "RANSAC (Data-Driven)": "#059669", "Theil-Sen": "#d97706"}
    reg_labels = ["Gaussian\nClean", "25% Y\nOutliers", "20% Bad\nLeverage", "Cauchy\nHeavy-Tail"]
    xpos = np.arange(len(regimes))

    # Panel A: Parameter Error across Regimes
    ax = axes[0]
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["param_err_median"] for r in regimes]
        lo = [max(0.0, med[j] - metrics["regimes"][regimes[j]][m]["param_err_p25"]) for j in range(len(regimes))]
        hi = [max(0.0, metrics["regimes"][regimes[j]][m]["param_err_p75"] - med[j]) for j in range(len(regimes))]
        ax.errorbar(xpos + (i - 1.5) * 0.16, med, yerr=[lo, hi], fmt="o-", color=colors[m], capsize=3.5, lw=1.7, label=m)
    ax.set_yscale("log")
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_title("A. Slope Error by Regime (log, Median & IQR)")
    ax.set_ylabel("Relative Slope Error ||ŵ−w|| / ||w|| (log)")
    ax.legend(fontsize=7.6, loc="upper left")

    # Panel B: Breakdown Curve under Bad Leverage (0% -> 40%)
    ax = axes[1]
    for m in methods:
        rows = metrics["breakdown_bad_leverage"][m]
        xs = [r["eps"] * 100.0 for r in rows]
        med = [r["median_err"] for r in rows]
        p25 = [r["p25_err"] for r in rows]
        p75 = [r["p75_err"] for r in rows]
        ax.plot(xs, med, marker="s", color=colors[m], lw=1.9, label=m)
        ax.fill_between(xs, p25, p75, color=colors[m], alpha=0.15)
    ax.set_yscale("log")
    ax.set_title("B. Bad-Leverage Breakdown Curve (0%→40%, Median & IQR)")
    ax.set_xlabel("Contamination Fraction ε (%)")
    ax.set_ylabel("Relative Slope Error (log)")
    ax.legend(fontsize=7.6, loc="lower right")

    # Panel C: Runtime (log-y so OLS & Huber are never clipped!)
    ax = axes[2]
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["runtime_median_ms"] for r in regimes]
        lo = [max(0.0, med[j] - metrics["regimes"][regimes[j]][m]["runtime_p25_ms"]) for j in range(len(regimes))]
        hi = [max(0.0, metrics["regimes"][regimes[j]][m]["runtime_p75_ms"] - med[j]) for j in range(len(regimes))]
        ax.errorbar(xpos + (i - 1.5) * 0.16, med, yerr=[lo, hi], fmt="^-", color=colors[m], capsize=3.5, lw=1.7, label=m)
    ax.set_yscale("log")
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_title("C. Estimator Runtime (ms, log, Median & IQR)")
    ax.set_ylabel("Runtime (ms, log)")

    fig.suptitle("Robust Regression (V2, n=240, d=3, 20 seeds): Data-Driven RANSAC & Bad-Leverage Breakdown", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "robust_benchmark.png")
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    main()
