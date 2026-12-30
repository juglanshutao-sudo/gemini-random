"""Run P02 V2 boosting benchmark: matched depth/capacity parity, 12 seeds, PR-AUC on imbalanced, 4-panel chart."""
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

from boosting_algos import (
    AdaBoostClassifier,
    ExactGBDTClassifier,
    HistogramGBDTClassifier,
    BaggedTreesClassifier,
    generate_regime,
    roc_auc_score_binary,
    pr_auc_score_binary,
    log_loss_binary,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("checkerboard_xor", "XOR Interaction"),
        ("label_noise_15pct", "15% Label Noise"),
        ("imbalanced_10to1", "Imbalanced (~10:1)"),
        ("high_dim_sparse", "High-Dim Sparse (24d)"),
    ]
    seeds = list(range(101, 113))  # 12 seeds
    # Equal n_estimators=45 and equal max_depth=2 for GBDT/HistGBDT/BaggedTrees (AdaBoost uses depth-1 stumps by definition)
    model_names = ["AdaBoost (Stumps)", "Exact GBDT (d=2)", "Histogram GBDT (d=2)", "Bagged Trees (d=2)"]
    models_spec = {
        "AdaBoost (Stumps)": lambda s: AdaBoostClassifier(n_estimators=45),
        "Exact GBDT (d=2)": lambda s: ExactGBDTClassifier(n_estimators=45, learning_rate=0.15, max_depth=2, lam=1.0),
        "Histogram GBDT (d=2)": lambda s: HistogramGBDTClassifier(n_estimators=45, learning_rate=0.15, max_depth=2, n_bins=32, lam=1.0),
        "Bagged Trees (d=2)": lambda s: BaggedTreesClassifier(n_estimators=45, max_depth=2, seed=s),
    }

    summary = {
        "metadata": {
            "seeds": seeds,
            "n_train": 480,
            "n_test": 320,
            "n_estimators": 45,
            "tree_max_depth": 2,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "regimes": {},
    }

    # Warm-up
    Xw, yw, _, _ = generate_regime("checkerboard_xor", 99, 120, 40)
    ExactGBDTClassifier(n_estimators=5, max_depth=2).fit(Xw, yw)

    rng_ord = random.Random(2026)
    for rkey, rlabel in regimes:
        reg_res = {m: {"auc": [], "prauc": [], "logloss": [], "ms": []} for m in model_names}
        for s in seeds:
            Xtr, ytr, Xte, yte = generate_regime(rkey, s, n_train=480, n_test=320)
            order = list(model_names)
            rng_ord.shuffle(order)
            for mname in order:
                clf = models_spec[mname](s)
                t0 = time.perf_counter()
                clf.fit(Xtr, ytr)
                dt = (time.perf_counter() - t0) * 1000.0
                probs = clf.predict_proba(Xte)
                reg_res[mname]["auc"].append(roc_auc_score_binary(yte, probs))
                reg_res[mname]["prauc"].append(pr_auc_score_binary(yte, probs))
                reg_res[mname]["logloss"].append(log_loss_binary(yte, probs))
                reg_res[mname]["ms"].append(dt)
        summary["regimes"][rkey] = {}
        for mname, d in reg_res.items():
            summary["regimes"][rkey][mname] = {
                "auc_median": round(float(np.median(d["auc"])), 4),
                "auc_p25": round(float(np.percentile(d["auc"], 25)), 4),
                "auc_p75": round(float(np.percentile(d["auc"], 75)), 4),
                "prauc_median": round(float(np.median(d["prauc"])), 4),
                "prauc_p25": round(float(np.percentile(d["prauc"], 25)), 4),
                "prauc_p75": round(float(np.percentile(d["prauc"], 75)), 4),
                "logloss_median": round(float(np.median(d["logloss"])), 4),
                "logloss_p25": round(float(np.percentile(d["logloss"], 25)), 4),
                "logloss_p75": round(float(np.percentile(d["logloss"], 75)), 4),
                "ms_median": round(float(np.median(d["ms"])), 2),
                "ms_p25": round(float(np.percentile(d["ms"], 25)), 2),
                "ms_p75": round(float(np.percentile(d["ms"], 75)), 2),
            }

    (out_dir / "boosting_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 4-panel V2 chart
    colors = {
        "AdaBoost (Stumps)": "#c0392b",
        "Exact GBDT (d=2)": "#1f7a5c",
        "Histogram GBDT (d=2)": "#2980b9",
        "Bagged Trees (d=2)": "#8e44ad",
    }
    rkeys = [r[0] for r in regimes]
    rlabels = [r[1] for r in regimes]
    x = np.arange(len(rkeys))
    offsets = [-0.24, -0.08, 0.08, 0.24]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 9.2), dpi=160)
    ax0, ax1, ax2, ax3 = axes.flatten()

    for off, m in zip(offsets, model_names):
        med = [summary["regimes"][rk][m]["auc_median"] for rk in rkeys]
        lo = [summary["regimes"][rk][m]["auc_median"] - summary["regimes"][rk][m]["auc_p25"] for rk in rkeys]
        hi = [summary["regimes"][rk][m]["auc_p75"] - summary["regimes"][rk][m]["auc_median"] for rk in rkeys]
        ax0.errorbar(x + off, med, yerr=[lo, hi], fmt="o", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    ax0.axhline(0.50, color="#666666", linestyle=":", lw=1.2, label="Random (0.50)")
    ax0.set_xticks(x); ax0.set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    ax0.set_ylim(0.45, 1.02)
    ax0.set_title("A. Test ROC-AUC (Median & IQR, 12 Seeds)", fontsize=11, fontweight="bold")
    ax0.set_ylabel("ROC-AUC")
    ax0.grid(True, axis="y", alpha=0.25)
    ax0.legend(fontsize=8, loc="lower right")

    for off, m in zip(offsets, model_names):
        med = [summary["regimes"][rk][m]["logloss_median"] for rk in rkeys]
        lo = [summary["regimes"][rk][m]["logloss_median"] - summary["regimes"][rk][m]["logloss_p25"] for rk in rkeys]
        hi = [summary["regimes"][rk][m]["logloss_p75"] - summary["regimes"][rk][m]["logloss_median"] for rk in rkeys]
        ax1.errorbar(x + off, med, yerr=[lo, hi], fmt="s", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    ax1.axhline(0.6931, color="#666666", linestyle=":", lw=1.2, label="Random ln(2)=0.693")
    ax1.set_xticks(x); ax1.set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    ax1.set_ylim(bottom=0.0)
    ax1.set_title("B. Test Log-Loss (Median & IQR, Lower is Better)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Binary Log-Loss")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8, loc="upper right")

    for off, m in zip(offsets, model_names):
        med = [summary["regimes"][rk][m]["prauc_median"] for rk in rkeys]
        lo = [summary["regimes"][rk][m]["prauc_median"] - summary["regimes"][rk][m]["prauc_p25"] for rk in rkeys]
        hi = [summary["regimes"][rk][m]["prauc_p75"] - summary["regimes"][rk][m]["prauc_median"] for rk in rkeys]
        ax2.errorbar(x + off, med, yerr=[lo, hi], fmt="D", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    ax2.set_xticks(x); ax2.set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    ax2.set_ylim(0.0, 1.05)
    ax2.set_title("C. Test PR-AUC (Median & IQR, Imbalanced Focus)", fontsize=11, fontweight="bold")
    ax2.set_ylabel("PR-AUC")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8, loc="lower left")

    for off, m in zip(offsets, model_names):
        med = [summary["regimes"][rk][m]["ms_median"] for rk in rkeys]
        lo = [summary["regimes"][rk][m]["ms_median"] - summary["regimes"][rk][m]["ms_p25"] for rk in rkeys]
        hi = [summary["regimes"][rk][m]["ms_p75"] - summary["regimes"][rk][m]["ms_median"] for rk in rkeys]
        ax3.errorbar(x + off, med, yerr=[lo, hi], fmt="^", color=colors[m], capsize=3, lw=1.8, ms=6.5, label=m)
    ax3.set_xticks(x); ax3.set_xticklabels(rlabels, fontsize=8.5, rotation=10)
    ax3.set_ylim(bottom=0.0)
    ax3.set_title("D. Single-Thread Training Time (Median & IQR, Zero-Base)", fontsize=11, fontweight="bold")
    ax3.set_ylabel("Train Time (ms)")
    ax3.grid(True, axis="y", alpha=0.25)
    ax3.legend(fontsize=8, loc="upper left")

    fig.suptitle("Boosting & Ensembles Benchmark V2 (Matched Capacity: 45 Trees, d=2, 12 Seeds)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "boosting_benchmark.png")
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    main()
