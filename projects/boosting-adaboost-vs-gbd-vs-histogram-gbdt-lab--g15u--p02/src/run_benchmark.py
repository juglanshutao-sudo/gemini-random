#!/usr/bin/env python3
"""Benchmark AdaBoost, Exact GBDT, Histogram GBDT, and Bagged Trees across 4 regimes."""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from boosting_algos import (
    AdaBoostClassifier,
    BaggedTreesClassifier,
    ExactGBDTClassifier,
    HistogramGBDTClassifier,
    generate_dataset,
    log_loss_binary,
    roc_auc_score_binary,
)


def run_all():
    regimes = ["checkerboard_xor", "label_noise_15pct", "imbalanced_10to1", "sparse_highdim"]
    rlabels = {
        "checkerboard_xor": "XOR\nCheckerboard",
        "label_noise_15pct": "15% Label\nNoise",
        "imbalanced_10to1": "Imbalanced\n(~10:1)",
        "sparse_highdim": "High-Dim\nSparse (24d)",
    }
    seeds = list(range(6))
    models = {
        "AdaBoost (Stumps)": lambda s: AdaBoostClassifier(n_estimators=50),
        "Exact GBDT": lambda s: ExactGBDTClassifier(n_estimators=45, max_depth=2, lr=0.15),
        "Histogram GBDT": lambda s: HistogramGBDTClassifier(n_estimators=45, max_depth=2, lr=0.15, n_bins=32),
        "Bagged Trees": lambda s: BaggedTreesClassifier(n_estimators=30, max_depth=3, seed=1000 + s),
    }

    out = {"metadata": {"seeds": seeds, "n_train": 360, "n_test": 240, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")}, "regimes": {}}

    # Warm-up
    Xw, yw, _, _ = generate_dataset("checkerboard_xor", n_train=100, n_test=40, seed=99)
    for fn in models.values():
        fn(99).fit(Xw, yw)

    for rname in regimes:
        out["regimes"][rname] = {}
        for mname, mfn in models.items():
            aucs, losses, mss = [], [], []
            for s in seeds:
                Xtr, ytr, Xte, yte = generate_dataset(rname, n_train=360, n_test=240, seed=s)
                clf = mfn(s)
                t0 = time.perf_counter()
                clf.fit(Xtr, ytr)
                ms = (time.perf_counter() - t0) * 1000.0
                probs = clf.predict_proba(Xte)
                aucs.append(roc_auc_score_binary(yte, probs))
                losses.append(log_loss_binary(yte, probs))
                mss.append(ms)
            out["regimes"][rname][mname] = {
                "auc_median": round(float(np.median(aucs)), 4),
                "auc_p25": round(float(np.percentile(aucs, 25)), 4),
                "auc_p75": round(float(np.percentile(aucs, 75)), 4),
                "logloss_median": round(float(np.median(losses)), 4),
                "logloss_p25": round(float(np.percentile(losses, 25)), 4),
                "logloss_p75": round(float(np.percentile(losses, 75)), 4),
                "ms_median": round(float(np.median(mss)), 2),
                "ms_p25": round(float(np.percentile(mss, 25)), 2),
                "ms_p75": round(float(np.percentile(mss, 75)), 2),
            }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "boosting_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "AdaBoost (Stumps)": "#e11d48",
        "Exact GBDT": "#10b981",
        "Histogram GBDT": "#0ea5e9",
        "Bagged Trees": "#f59e0b",
    }
    markers = {"AdaBoost (Stumps)": "s", "Exact GBDT": "o", "Histogram GBDT": "D", "Bagged Trees": "^"}
    mnames = list(models.keys())
    offsets = [-0.21, -0.07, 0.07, 0.21]
    x = np.arange(len(regimes))

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.0), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.18, left=0.06, right=0.98, wspace=0.27)

    # Panel A: ROC-AUC
    ax = axes[0]
    for i, m in enumerate(mnames):
        med = [out["regimes"][r][m]["auc_median"] for r in regimes]
        lo = [med[j] - out["regimes"][r][m]["auc_p25"] for j, r in enumerate(regimes)]
        hi = [out["regimes"][r][m]["auc_p75"] - med[j] for j, r in enumerate(regimes)]
        ax.errorbar(x + offsets[i], med, yerr=[lo, hi], fmt=markers[m], color=colors[m], label=m, markersize=6.5, capsize=3.0)
    ax.set_title("A. Held-Out ROC-AUC (Median & IQR)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("ROC-AUC")
    ax.set_ylim(0.55, 1.02)
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel B: Log-Loss
    ax = axes[1]
    for i, m in enumerate(mnames):
        med = [out["regimes"][r][m]["logloss_median"] for r in regimes]
        lo = [med[j] - out["regimes"][r][m]["logloss_p25"] for j, r in enumerate(regimes)]
        hi = [out["regimes"][r][m]["logloss_p75"] - med[j] for j, r in enumerate(regimes)]
        ax.errorbar(x + offsets[i], med, yerr=[lo, hi], fmt=markers[m], color=colors[m], label=m, markersize=6.5, capsize=3.0)
    ax.set_title("B. Calibration Log-Loss (Lower is Better)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("Binary Log-Loss")
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel C: Training Time (ms)
    ax = axes[2]
    for i, m in enumerate(mnames):
        med = [out["regimes"][r][m]["ms_median"] for r in regimes]
        lo = [max(0.0, med[j] - out["regimes"][r][m]["ms_p25"]) for j, r in enumerate(regimes)]
        hi = [max(0.0, out["regimes"][r][m]["ms_p75"] - med[j]) for j, r in enumerate(regimes)]
        ax.errorbar(x + offsets[i], med, yerr=[lo, hi], fmt=markers[m], color=colors[m], label=m, markersize=6.5, capsize=3.0)
    ax.set_title("C. Single-Thread Training Time (ms)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("Wall-Clock Time (ms)")
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Gradient Boosting vs AdaBoost vs Bagging Benchmark (N_train=360, 6 Seeds)", fontsize=11.2, fontweight="bold", y=0.96)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.89), fontsize=9.2)
    fig.savefig(out_dir / "boosting_benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    run_all()
