#!/usr/bin/env python3
"""Benchmark Baseline, Class-Weight, SMOTE, Focal Loss, and Threshold-Tuned BCE across imbalance ratios."""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from imbalance_algos import (
    _sigmoid,
    expected_calibration_error,
    f1_score_binary,
    fit_focal_loss_gd,
    fit_logistic_gd,
    generate_imbalanced,
    pr_auc_score,
    smote_oversample,
    tune_f1_threshold,
)


def run_all():
    ratios = [5, 15, 40, 80]
    seeds = list(range(6))
    methods = ["Baseline BCE", "Class-Weight", "SMOTE", "Focal Loss", "Threshold-Tuned"]

    out = {
        "metadata": {"ratios": ratios, "seeds": seeds, "n_total": 2400, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")},
        "sweep": {m: [] for m in methods},
    }

    for ratio in ratios:
        metrics = {m: {"f1": [], "prauc": [], "ece": [], "ms": []} for m in methods}
        for s in seeds:
            Xtr, ytr, Xte, yte = generate_imbalanced(n_total=2400, ratio=ratio, d=8, sep=2.2, seed=s)
            # Standardize using train stats only
            mu = Xtr.mean(axis=0, keepdims=True)
            sd = Xtr.std(axis=0, keepdims=True) + 1e-8
            Xtr_s = (Xtr - mu) / sd
            Xte_s = (Xte - mu) / sd

            # 1. Baseline BCE
            t0 = time.perf_counter()
            w, b = fit_logistic_gd(Xtr_s, ytr)
            ms = (time.perf_counter() - t0) * 1000.0
            p = _sigmoid(Xte_s @ w + b)
            metrics["Baseline BCE"]["f1"].append(f1_score_binary(yte, (p >= 0.5).astype(np.int64)))
            metrics["Baseline BCE"]["prauc"].append(pr_auc_score(yte, p))
            metrics["Baseline BCE"]["ece"].append(expected_calibration_error(yte, p))
            metrics["Baseline BCE"]["ms"].append(ms)

            # 2. Class-Weight
            t0 = time.perf_counter()
            n_pos = max(1, int(np.sum(ytr == 1)))
            n_neg = max(1, int(np.sum(ytr == 0)))
            sw = np.where(ytr == 1, n_neg / n_pos, 1.0)
            w, b = fit_logistic_gd(Xtr_s, ytr, sample_weight=sw)
            ms = (time.perf_counter() - t0) * 1000.0
            p = _sigmoid(Xte_s @ w + b)
            metrics["Class-Weight"]["f1"].append(f1_score_binary(yte, (p >= 0.5).astype(np.int64)))
            metrics["Class-Weight"]["prauc"].append(pr_auc_score(yte, p))
            metrics["Class-Weight"]["ece"].append(expected_calibration_error(yte, p))
            metrics["Class-Weight"]["ms"].append(ms)

            # 3. SMOTE
            t0 = time.perf_counter()
            X_sm, y_sm = smote_oversample(Xtr_s, ytr, k_neighbors=5, seed=1000 + s)
            w, b = fit_logistic_gd(X_sm, y_sm)
            ms = (time.perf_counter() - t0) * 1000.0
            p = _sigmoid(Xte_s @ w + b)
            metrics["SMOTE"]["f1"].append(f1_score_binary(yte, (p >= 0.5).astype(np.int64)))
            metrics["SMOTE"]["prauc"].append(pr_auc_score(yte, p))
            metrics["SMOTE"]["ece"].append(expected_calibration_error(yte, p))
            metrics["SMOTE"]["ms"].append(ms)

            # 4. Focal Loss
            t0 = time.perf_counter()
            w, b = fit_focal_loss_gd(Xtr_s, ytr, gamma=2.0, alpha=0.80)
            ms = (time.perf_counter() - t0) * 1000.0
            p = _sigmoid(Xte_s @ w + b)
            metrics["Focal Loss"]["f1"].append(f1_score_binary(yte, (p >= 0.5).astype(np.int64)))
            metrics["Focal Loss"]["prauc"].append(pr_auc_score(yte, p))
            metrics["Focal Loss"]["ece"].append(expected_calibration_error(yte, p))
            metrics["Focal Loss"]["ms"].append(ms)

            # 5. Threshold-Tuned Calibrated BCE (inner 25% stratified split)
            t0 = time.perf_counter()
            rng = np.random.default_rng(2000 + s)
            pos_i = np.where(ytr == 1)[0]
            neg_i = np.where(ytr == 0)[0]
            rng.shuffle(pos_i)
            rng.shuffle(neg_i)
            vp = max(2, len(pos_i) // 4)
            vn = max(10, len(neg_i) // 4)
            val_idx = np.concatenate([pos_i[:vp], neg_i[:vn]])
            sub_idx = np.concatenate([pos_i[vp:], neg_i[vn:]])
            w_sub, b_sub = fit_logistic_gd(Xtr_s[sub_idx], ytr[sub_idx])
            thr = tune_f1_threshold(ytr[val_idx], _sigmoid(Xtr_s[val_idx] @ w_sub + b_sub))
            w, b = fit_logistic_gd(Xtr_s, ytr)
            ms = (time.perf_counter() - t0) * 1000.0
            p = _sigmoid(Xte_s @ w + b)
            metrics["Threshold-Tuned"]["f1"].append(f1_score_binary(yte, (p >= thr).astype(np.int64)))
            metrics["Threshold-Tuned"]["prauc"].append(pr_auc_score(yte, p))
            metrics["Threshold-Tuned"]["ece"].append(expected_calibration_error(yte, p))
            metrics["Threshold-Tuned"]["ms"].append(ms)

        for m in methods:
            out["sweep"][m].append({
                "ratio": ratio,
                "f1_median": round(float(np.median(metrics[m]["f1"])), 4),
                "f1_p25": round(float(np.percentile(metrics[m]["f1"], 25)), 4),
                "f1_p75": round(float(np.percentile(metrics[m]["f1"], 75)), 4),
                "prauc_median": round(float(np.median(metrics[m]["prauc"])), 4),
                "ece_median": round(float(np.median(metrics[m]["ece"])), 4),
                "ece_p25": round(float(np.percentile(metrics[m]["ece"], 25)), 4),
                "ece_p75": round(float(np.percentile(metrics[m]["ece"], 75)), 4),
                "ms_median": round(float(np.median(metrics[m]["ms"])), 2),
            })

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "imbalance_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "Baseline BCE": "#64748b",
        "Class-Weight": "#f59e0b",
        "SMOTE": "#e11d48",
        "Focal Loss": "#8b5cf6",
        "Threshold-Tuned": "#10b981",
    }
    markers = {"Baseline BCE": "s", "Class-Weight": "^", "SMOTE": "o", "Focal Loss": "P", "Threshold-Tuned": "D"}
    x = np.arange(len(ratios))
    rlabels = [f"1:{r}" for r in ratios]

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.0), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.16, left=0.06, right=0.98, wspace=0.27)

    # Panel A: F1 Score vs Imbalance Ratio
    ax = axes[0]
    for m in methods:
        rows = out["sweep"][m]
        med = [r["f1_median"] for r in rows]
        p25 = [r["f1_p25"] for r in rows]
        p75 = [r["f1_p75"] for r in rows]
        ax.plot(x, med, marker=markers[m], color=colors[m], linewidth=2.0, markersize=6, label=m)
        ax.fill_between(x, p25, p75, color=colors[m], alpha=0.13)
    ax.set_title("A. Minority F1 Score vs Imbalance Ratio", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_xlabel("Class Imbalance Ratio (Pos:Neg)")
    ax.set_ylabel("Held-Out F1 (Median & IQR)")
    ax.set_ylim(0.0, 1.0)
    ax.grid(True, linestyle="--", alpha=0.32)

    # Panel B: ECE Calibration Distortion vs Imbalance Ratio
    ax = axes[1]
    for m in methods:
        rows = out["sweep"][m]
        med = [r["ece_median"] for r in rows]
        p25 = [r["ece_p25"] for r in rows]
        p75 = [r["ece_p75"] for r in rows]
        ax.plot(x, med, marker=markers[m], color=colors[m], linewidth=2.0, markersize=6, label=m)
        ax.fill_between(x, p25, p75, color=colors[m], alpha=0.13)
    ax.set_title("B. Probability Calibration Error (ECE)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_xlabel("Class Imbalance Ratio (Pos:Neg)")
    ax.set_ylabel("ECE (Lower = Better Calibrated)")
    ax.grid(True, linestyle="--", alpha=0.32)

    # Panel C: Runtime vs Imbalance Ratio
    ax = axes[2]
    for m in methods:
        rows = out["sweep"][m]
        med = [r["ms_median"] for r in rows]
        ax.plot(x, med, marker=markers[m], color=colors[m], linewidth=2.0, markersize=6, label=m)
    ax.set_title("C. Single-Thread Training Time (ms)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_xlabel("Class Imbalance Ratio (Pos:Neg)")
    ax.set_ylabel("Wall-Clock Time (ms)")
    ax.grid(True, linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Extreme Class Imbalance Benchmark: F1 vs Calibration Distortion (N=2400, 6 Seeds)", fontsize=11.2, fontweight="bold", y=0.96)
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.89), fontsize=9.0)
    fig.savefig(out_dir / "imbalance_benchmark.png", dpi=160)
    plt.close(fig)
    print("P04 benchmark complete.")


if __name__ == "__main__":
    run_all()
