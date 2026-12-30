#!/usr/bin/env python3
"""Benchmark ALS, Biased SGD, Soft-Impute (CV), and SVP across missingness and noise regimes (V2)."""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from matcomp_algos import (
    als_complete,
    biased_sgd_complete,
    generate_low_rank,
    rmse_on_mask,
    soft_impute_cv,
    svp_complete,
)


def run_all():
    seeds = list(range(6))
    miss_rates = [0.50, 0.70, 0.80, 0.88]
    noise_levels = [0.02, 0.15, 0.35]
    m, n, rank = 60, 50, 4

    solvers = {
        "ALS": lambda M_obs, mask, init_s: als_complete(M_obs, mask, rank=rank, lam=0.08, max_iter=55, seed=init_s),
        "Biased SGD": lambda M_obs, mask, init_s: biased_sgd_complete(M_obs, mask, rank=rank, lam=0.04, lr=0.04, epochs=90, seed=init_s),
        "Soft-Impute (CV)": lambda M_obs, mask, init_s: soft_impute_cv(M_obs, mask, val_frac=0.15, n_grid=7, max_iter=150, seed=init_s),
        "SVP": lambda M_obs, mask, init_s: svp_complete(M_obs, mask, rank=rank, step_scale=0.9, max_eta=2.5, max_iter=120),
    }

    out = {
        "metadata": {
            "shape": [m, n],
            "true_rank": rank,
            "seeds": seeds,
            "decoupled_init_seed_offset": 1000,
            "soft_impute_tuning": "inner 15% validation split (6-point warm-started tau grid)",
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "missingness_sweep": {k: [] for k in solvers},
        "noise_sweep_75pct_missing": {k: [] for k in solvers},
    }

    # Warm-up
    _, M0, m0 = generate_low_rank(30, 25, 3, missing_rate=0.5, noise_sd=0.05, seed=99)
    for fn in solvers.values():
        fn(M0, m0, 1099)

    for mr in miss_rates:
        for sname, fn in solvers.items():
            rmses, mss = [], []
            for s in seeds:
                M_true, M_obs, mask = generate_low_rank(m, n, rank, missing_rate=mr, noise_sd=0.05, seed=s)
                t0 = time.perf_counter()
                M_hat = fn(M_obs, mask, 1000 + s)
                ms = (time.perf_counter() - t0) * 1000.0
                rmses.append(rmse_on_mask(M_true, M_hat, ~mask))
                mss.append(ms)
            out["missingness_sweep"][sname].append({
                "missing_rate": mr,
                "rmse_median": round(float(np.median(rmses)), 4),
                "rmse_p25": round(float(np.percentile(rmses, 25)), 4),
                "rmse_p75": round(float(np.percentile(rmses, 75)), 4),
                "ms_median": round(float(np.median(mss)), 2),
                "ms_p25": round(float(np.percentile(mss, 25)), 2),
                "ms_p75": round(float(np.percentile(mss, 75)), 2),
            })

    for nl in noise_levels:
        for sname, fn in solvers.items():
            rmses = []
            for s in seeds:
                M_true, M_obs, mask = generate_low_rank(m, n, rank, missing_rate=0.75, noise_sd=nl, seed=s)
                M_hat = fn(M_obs, mask, 1000 + s)
                rmses.append(rmse_on_mask(M_true, M_hat, ~mask))
            out["noise_sweep_75pct_missing"][sname].append({
                "noise_sd": nl,
                "rmse_median": round(float(np.median(rmses)), 4),
                "rmse_p25": round(float(np.percentile(rmses, 25)), 4),
                "rmse_p75": round(float(np.percentile(rmses, 75)), 4),
            })

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "matcomp_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # 3-panel plot (V2: suptitle, xlim padding, runtime sweep curve with IQR in Panel C)
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {"ALS": "#10b981", "Biased SGD": "#f59e0b", "Soft-Impute (CV)": "#0ea5e9", "SVP": "#e11d48"}
    markers = {"ALS": "o", "Biased SGD": "^", "Soft-Impute (CV)": "s", "SVP": "D"}

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.17, left=0.06, right=0.98, wspace=0.27)

    pcts = [int(mr * 100) for mr in miss_rates]

    # Panel A: Test RMSE vs Missingness
    ax = axes[0]
    for sname in solvers:
        rows = out["missingness_sweep"][sname]
        med = [r["rmse_median"] for r in rows]
        p25 = [r["rmse_p25"] for r in rows]
        p75 = [r["rmse_p75"] for r in rows]
        ax.plot(pcts, med, marker=markers[sname], color=colors[sname], linewidth=2.0, markersize=6, label=sname)
        ax.fill_between(pcts, p25, p75, color=colors[sname], alpha=0.14)
    ax.set_title("A. Held-Out Test RMSE vs Missingness", fontweight="bold", pad=10)
    ax.set_xlabel("Missing Entries (%)")
    ax.set_ylabel("Test RMSE (Median & IQR)")
    ax.set_xticks(pcts)
    ax.set_xlim(47, 91)
    ax.grid(True, linestyle="--", alpha=0.32)

    # Panel B: Noise robustness at 75% missing
    ax = axes[1]
    x = np.arange(len(noise_levels))
    w = 0.18
    for i, sname in enumerate(solvers):
        rows = out["noise_sweep_75pct_missing"][sname]
        med = [r["rmse_median"] for r in rows]
        lo = [med[j] - rows[j]["rmse_p25"] for j in range(len(rows))]
        hi = [rows[j]["rmse_p75"] - med[j] for j in range(len(rows))]
        ax.bar(x + (i - 1.5) * w, med, width=w, color=colors[sname], label=sname, yerr=[lo, hi], capsize=2.5, error_kw={"lw": 1.0})
    ax.set_title("B. Noise Robustness (75% Missing)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([f"σ={nl}" for nl in noise_levels])
    ax.set_ylabel("Test RMSE (Median & IQR)")
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel C: Runtime curve across all missingness rates (with IQR ribbons)
    ax = axes[2]
    for sname in solvers:
        rows = out["missingness_sweep"][sname]
        med = [r["ms_median"] for r in rows]
        p25 = [r["ms_p25"] for r in rows]
        p75 = [r["ms_p75"] for r in rows]
        ax.plot(pcts, med, marker=markers[sname], color=colors[sname], linewidth=2.0, markersize=6, label=sname)
        ax.fill_between(pcts, p25, p75, color=colors[sname], alpha=0.14)
    ax.set_title("C. Single-Thread Runtime vs Missingness", fontweight="bold", pad=10)
    ax.set_xlabel("Missing Entries (%)")
    ax.set_ylabel("Wall-Clock Time (ms, Median & IQR)")
    ax.set_xticks(pcts)
    ax.set_xlim(47, 91)
    ax.grid(True, linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Matrix Completion Benchmark (60×50, True Rank 4, 6 Seeds, Median & IQR)", fontsize=11.2, fontweight="bold", y=0.97)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.90), fontsize=9.2)
    fig.savefig(out_dir / "matcomp_benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    run_all()
