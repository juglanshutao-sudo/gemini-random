"""Run P02 Feature Selection Benchmark (10 seeds, support F1 + downstream KRR R^2 + single-thread ms)."""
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

from feature_selectors import (
    r2_score,
    support_f1,
    select_mutual_info,
    select_lasso_cd,
    select_rfe_ridge,
    select_permutation_krr,
    _fit_krr_rbf,
    _pred_krr_rbf,
    generate_fs_regime,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("linear_sparse", "Linear Sparse (40d)"),
        ("collinear_groups", "Collinear (ρ=0.90)"),
        ("nonlinear_interaction", "Nonlinear / XOR"),
        ("noisy_redundant", "Low-SNR Noisy"),
    ]
    methods = ["Mutual Info", "L1 Lasso (CD)", "Ridge RFE", "Perm Imp (KRR)"]
    seeds = list(range(301, 311))  # 10 seeds
    k_sel = 5

    # Warm-up
    Xw, yw, _, _, _ = generate_fs_regime("linear_sparse", 1, 100, 40, 20)
    select_lasso_cd(Xw, yw, 5)

    summary = {
        "metadata": {"seeds": seeds, "d": 40, "k_true": k_sel, "n_train": 260, "n_test": 140, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")},
        "regimes": {},
    }
    rng_ord = random.Random(2026)

    for rkey, rlabel in regimes:
        bucket = {m: {"f1": [], "r2": [], "ms": []} for m in methods}
        for s in seeds:
            Xtr, ytr, Xte, yte, supp = generate_fs_regime(rkey, s, n_train=260, n_test=140, d=40)
            mu = np.mean(Xtr, axis=0, keepdims=True)
            sd = np.std(Xtr, axis=0, keepdims=True) + 1e-8
            Xtr_s = (Xtr - mu) / sd
            Xte_s = (Xte - mu) / sd

            order = list(methods)
            rng_ord.shuffle(order)
            for m in order:
                t0 = time.perf_counter()
                if m == "Mutual Info":
                    sel, _ = select_mutual_info(Xtr_s, ytr, k=k_sel)
                elif m == "L1 Lasso (CD)":
                    sel, _ = select_lasso_cd(Xtr_s, ytr, k=k_sel)
                elif m == "Ridge RFE":
                    sel, _ = select_rfe_ridge(Xtr_s, ytr, k=k_sel)
                else:
                    sel, _ = select_permutation_krr(Xtr_s, ytr, k=k_sel, seed=s)
                dt = (time.perf_counter() - t0) * 1000.0
                # Shared downstream nonlinear KRR evaluator on selected k features
                mdl = _fit_krr_rbf(Xtr_s[:, sel], ytr, gamma=1.0 / k_sel, alpha=0.1)
                r2 = r2_score(yte, _pred_krr_rbf(mdl, Xte_s[:, sel]))
                bucket[m]["f1"].append(support_f1(sel, supp))
                bucket[m]["r2"].append(r2)
                bucket[m]["ms"].append(dt)

        summary["regimes"][rkey] = {}
        for m, d in bucket.items():
            summary["regimes"][rkey][m] = {
                "f1_median": round(float(np.median(d["f1"])), 4),
                "f1_p25": round(float(np.percentile(d["f1"], 25)), 4),
                "f1_p75": round(float(np.percentile(d["f1"], 75)), 4),
                "r2_median": round(float(np.median(d["r2"])), 4),
                "r2_p25": round(float(np.percentile(d["r2"], 25)), 4),
                "r2_p75": round(float(np.percentile(d["r2"], 75)), 4),
                "ms_median": round(float(np.median(d["ms"])), 2),
                "ms_p25": round(float(np.percentile(d["ms"], 25)), 2),
                "ms_p75": round(float(np.percentile(d["ms"], 75)), 2),
            }

    (out_dir / "fs_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 3-panel chart
    colors = {"Mutual Info": "#d68910", "L1 Lasso (CD)": "#1f7a5c", "Ridge RFE": "#2980b9", "Perm Imp (KRR)": "#8e44ad"}
    rkeys = [r[0] for r in regimes]
    rlabels = [r[1] for r in regimes]
    x = np.arange(len(rkeys))
    offs = [-0.24, -0.08, 0.08, 0.24]

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), dpi=160)
    for off, m in zip(offs, methods):
        med = [summary["regimes"][rk][m]["f1_median"] for rk in rkeys]
        lo = [med[i] - summary["regimes"][rkeys[i]][m]["f1_p25"] for i in range(len(rkeys))]
        hi = [summary["regimes"][rkeys[i]][m]["f1_p75"] - med[i] for i in range(len(rkeys))]
        axes[0].errorbar(x + off, med, yerr=[lo, hi], fmt="o", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[0].set_xticks(x); axes[0].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[0].set_ylim(-0.02, 1.05)
    axes[0].set_title("A. Support Recovery F1 (Median & IQR)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Top-5 Support F1")
    axes[0].grid(True, axis="y", alpha=0.25)
    axes[0].legend(fontsize=8, loc="lower left")

    for off, m in zip(offs, methods):
        med = [summary["regimes"][rk][m]["r2_median"] for rk in rkeys]
        lo = [med[i] - summary["regimes"][rkeys[i]][m]["r2_p25"] for i in range(len(rkeys))]
        hi = [summary["regimes"][rkeys[i]][m]["r2_p75"] - med[i] for i in range(len(rkeys))]
        axes[1].errorbar(x + off, med, yerr=[lo, hi], fmt="s", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[1].axhline(0.0, color="#666666", linestyle=":", lw=1.2)
    axes[1].set_xticks(x); axes[1].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[1].set_ylim(-0.05, 1.02)
    axes[1].set_title("B. Downstream Test $R^2$ (Shared KRR)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Test $R^2$ (Median & IQR)")
    axes[1].grid(True, axis="y", alpha=0.25)

    for off, m in zip(offs, methods):
        med = [summary["regimes"][rk][m]["ms_median"] for rk in rkeys]
        lo = [med[i] - summary["regimes"][rkeys[i]][m]["ms_p25"] for i in range(len(rkeys))]
        hi = [summary["regimes"][rkeys[i]][m]["ms_p75"] - med[i] for i in range(len(rkeys))]
        axes[2].errorbar(x + off, med, yerr=[lo, hi], fmt="^", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    axes[2].set_xticks(x); axes[2].set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    axes[2].set_ylim(bottom=0.0)
    axes[2].set_title("C. Selection Time (ms, Zero-Base, IQR)", fontsize=11, fontweight="bold")
    axes[2].set_ylabel("Single-Thread Time (ms)")
    axes[2].grid(True, axis="y", alpha=0.25)

    fig.suptitle("Feature Selection & Sparsity Recovery Benchmark (d=40, k=5, 10 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "fs_benchmark.png")
    plt.close(fig)
    print("P02 feature selection benchmark complete.")


if __name__ == "__main__":
    main()
