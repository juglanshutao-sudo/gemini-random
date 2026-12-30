"""Run P04 V2 imbalance benchmark: stratified splits, matched 300 GD steps, 4-panel chart with PR-AUC & unoccluded ECE."""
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

from imbalance_algos import (
    _sigmoid,
    pr_auc_score,
    f1_score_binary,
    expected_calibration_error,
    fit_logistic_gd,
    fit_focal_loss_gd,
    smote_oversample,
    tune_f1_threshold,
    generate_imbalanced,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Scale n_total at extreme ratios so test set has >= 35 positives per seed
    ratio_specs = [(5, 2400), (15, 3200), (40, 4800), (80, 8000)]
    ratios = [r for r, _ in ratio_specs]
    seeds = list(range(201, 211))  # 10 seeds
    methods = ["Baseline BCE", "Class-Weight", "SMOTE (Train-Only)", "Focal Loss", "Threshold-Tuned"]

    # Warm-up
    Xw, yw, _, _ = generate_imbalanced(5, 1, 600)
    fit_logistic_gd(Xw, yw, steps=50)

    summary = {
        "metadata": {
            "ratios": ratios,
            "n_total_by_ratio": {str(r): n for r, n in ratio_specs},
            "seeds": seeds,
            "gd_steps": 300,
            "ece_bins": 10,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "ratios": {},
    }

    rng_ord = random.Random(2026)
    for r, n_tot in ratio_specs:
        bucket = {m: {"f1": [], "prauc": [], "ece": [], "ms": []} for m in methods}
        for s in seeds:
            Xtr, ytr, Xte, yte = generate_imbalanced(r, s, n_total=n_tot)
            mu = np.mean(Xtr, axis=0, keepdims=True)
            sd = np.std(Xtr, axis=0, keepdims=True) + 1e-8
            Xtr_s = (Xtr - mu) / sd
            Xte_s = (Xte - mu) / sd

            order = list(methods)
            rng_ord.shuffle(order)
            for m in order:
                if m == "Baseline BCE":
                    t0 = time.perf_counter()
                    w, b = fit_logistic_gd(Xtr_s, ytr, steps=300)
                    dt = (time.perf_counter() - t0) * 1000.0
                    p = _sigmoid(Xte_s @ w + b)
                    thr = 0.5
                elif m == "Class-Weight":
                    t0 = time.perf_counter()
                    n_pos = max(1, int(np.sum(ytr == 1)))
                    n_neg = int(np.sum(ytr == 0))
                    sw = np.where(ytr == 1, n_neg / n_pos, 1.0)
                    w, b = fit_logistic_gd(Xtr_s, ytr, sample_weight=sw, steps=300)
                    dt = (time.perf_counter() - t0) * 1000.0
                    p = _sigmoid(Xte_s @ w + b)
                    thr = 0.5
                elif m == "SMOTE (Train-Only)":
                    t0 = time.perf_counter()
                    X_sm, y_sm = smote_oversample(Xtr_s, ytr, k_neighbors=5, seed=s)
                    w, b = fit_logistic_gd(X_sm, y_sm, steps=300)
                    dt = (time.perf_counter() - t0) * 1000.0
                    p = _sigmoid(Xte_s @ w + b)
                    thr = 0.5
                elif m == "Focal Loss":
                    t0 = time.perf_counter()
                    w, b = fit_focal_loss_gd(Xtr_s, ytr, gamma=2.0, alpha=0.80, steps=300)
                    dt = (time.perf_counter() - t0) * 1000.0
                    p = _sigmoid(Xte_s @ w + b)
                    thr = 0.5
                else:  # Threshold-Tuned (leak-free inner 25% stratified split)
                    t0 = time.perf_counter()
                    pos_i = np.where(ytr == 1)[0]
                    neg_i = np.where(ytr == 0)[0]
                    vp = min(max(1, len(pos_i) // 4), max(1, len(pos_i) - 1))
                    vn = max(2, len(neg_i) // 4)
                    val_idx = np.concatenate([pos_i[:vp], neg_i[:vn]])
                    sub_idx = np.concatenate([pos_i[vp:], neg_i[vn:]])
                    w_sub, b_sub = fit_logistic_gd(Xtr_s[sub_idx], ytr[sub_idx], steps=300)
                    thr = tune_f1_threshold(ytr[val_idx], _sigmoid(Xtr_s[val_idx] @ w_sub + b_sub))
                    w, b = fit_logistic_gd(Xtr_s, ytr, steps=300)
                    dt = (time.perf_counter() - t0) * 1000.0
                    p = _sigmoid(Xte_s @ w + b)
                bucket[m]["f1"].append(f1_score_binary(yte, (p >= thr).astype(int)))
                bucket[m]["prauc"].append(pr_auc_score(yte, p))
                bucket[m]["ece"].append(expected_calibration_error(yte, p, n_bins=10))
                bucket[m]["ms"].append(dt)

        summary["ratios"][str(r)] = {}
        for m, d in bucket.items():
            summary["ratios"][str(r)][m] = {
                "f1_median": round(float(np.median(d["f1"])), 4),
                "f1_p25": round(float(np.percentile(d["f1"], 25)), 4),
                "f1_p75": round(float(np.percentile(d["f1"], 75)), 4),
                "prauc_median": round(float(np.median(d["prauc"])), 4),
                "prauc_p25": round(float(np.percentile(d["prauc"], 25)), 4),
                "prauc_p75": round(float(np.percentile(d["prauc"], 75)), 4),
                "ece_median": round(float(np.median(d["ece"])), 4),
                "ece_p25": round(float(np.percentile(d["ece"], 25)), 4),
                "ece_p75": round(float(np.percentile(d["ece"], 75)), 4),
                "ms_median": round(float(np.median(d["ms"])), 2),
                "ms_p25": round(float(np.percentile(d["ms"], 25)), 2),
                "ms_p75": round(float(np.percentile(d["ms"], 75)), 2),
            }

    (out_dir / "imbalance_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 4-panel V2 chart (includes PR-AUC + unoccluded Baseline BCE vs Threshold-Tuned on ECE + zero-base runtime with IQR)
    colors = {
        "Baseline BCE": "#34495e",
        "Class-Weight": "#2980b9",
        "SMOTE (Train-Only)": "#d68910",
        "Focal Loss": "#c0392b",
        "Threshold-Tuned": "#1f7a5c",
    }
    markers = {
        "Baseline BCE": "s",
        "Class-Weight": "o",
        "SMOTE (Train-Only)": "^",
        "Focal Loss": "v",
        "Threshold-Tuned": "D",
    }
    x = np.arange(len(ratios))
    xlabels = [f"1:{r}" for r in ratios]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 9.2), dpi=160)
    ax0, ax1, ax2, ax3 = axes.flatten()

    # Panel A: Test F1
    for m in methods:
        med = [summary["ratios"][str(r)][m]["f1_median"] for r in ratios]
        p25 = [summary["ratios"][str(r)][m]["f1_p25"] for r in ratios]
        p75 = [summary["ratios"][str(r)][m]["f1_p75"] for r in ratios]
        ax0.plot(x, med, marker=markers[m], color=colors[m], lw=2.1, ms=6.5, label=m)
        ax0.fill_between(x, p25, p75, color=colors[m], alpha=0.12)
    ax0.set_xticks(x); ax0.set_xticklabels(xlabels)
    ax0.set_ylim(0.0, 1.0)
    ax0.set_title("A. Test F1 Score (Median & IQR, 10 Seeds)", fontsize=11, fontweight="bold")
    ax0.set_xlabel("Imbalance Ratio (Pos:Neg)")
    ax0.set_ylabel("F1 Score")
    ax0.grid(True, alpha=0.25)
    ax0.legend(fontsize=8, loc="lower left")

    # Panel B: Test PR-AUC (proves ranking invariance across remedies)
    for m in methods:
        med = [summary["ratios"][str(r)][m]["prauc_median"] for r in ratios]
        p25 = [summary["ratios"][str(r)][m]["prauc_p25"] for r in ratios]
        p75 = [summary["ratios"][str(r)][m]["prauc_p75"] for r in ratios]
        ls = "--" if m == "Baseline BCE" else "-"
        ax1.plot(x, med, marker=markers[m], linestyle=ls, color=colors[m], lw=2.1, ms=6.0, label=m)
        ax1.fill_between(x, p25, p75, color=colors[m], alpha=0.10)
    ax1.set_xticks(x); ax1.set_xticklabels(xlabels)
    ax1.set_ylim(0.3, 1.0)
    ax1.set_title("B. Test PR-AUC (Ranking Almost Invariant Across Remedies)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Imbalance Ratio (Pos:Neg)")
    ax1.set_ylabel("PR-AUC (Median & IQR)")
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8, loc="lower left")

    # Panel C: Calibration Error ECE (Baseline BCE plotted as thick dashed underneath Threshold-Tuned)
    for m in methods:
        med = [summary["ratios"][str(r)][m]["ece_median"] for r in ratios]
        p25 = [summary["ratios"][str(r)][m]["ece_p25"] for r in ratios]
        p75 = [summary["ratios"][str(r)][m]["ece_p75"] for r in ratios]
        if m == "Baseline BCE":
            ax2.plot(x, med, marker="s", linestyle="--", color=colors[m], lw=3.0, ms=8.0, zorder=4, label="Baseline BCE (= Threshold-Tuned probs)")
        elif m == "Threshold-Tuned":
            ax2.plot(x, med, marker="D", linestyle=":", color=colors[m], lw=1.8, ms=5.5, zorder=5, label=m)
        else:
            ax2.plot(x, med, marker=markers[m], color=colors[m], lw=2.1, ms=6.5, label=m)
            ax2.fill_between(x, p25, p75, color=colors[m], alpha=0.12)
    ax2.set_xticks(x); ax2.set_xticklabels(xlabels)
    ax2.set_ylim(bottom=0.0)
    ax2.set_title("C. Calibration Error ECE (10-Bin, Median & IQR)", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Imbalance Ratio (Pos:Neg)")
    ax2.set_ylabel("ECE (Lower is Better)")
    ax2.grid(True, alpha=0.25)
    ax2.legend(fontsize=7.8, loc="upper left")

    # Panel D: Single-Thread Training + Tuning Time (Zero-base + IQR)
    for m in methods:
        med = [summary["ratios"][str(r)][m]["ms_median"] for r in ratios]
        p25 = [summary["ratios"][str(r)][m]["ms_p25"] for r in ratios]
        p75 = [summary["ratios"][str(r)][m]["ms_p75"] for r in ratios]
        ax3.plot(x, med, marker=markers[m], color=colors[m], lw=2.1, ms=6.5, label=m)
        ax3.fill_between(x, p25, p75, color=colors[m], alpha=0.12)
    ax3.set_xticks(x); ax3.set_xticklabels(xlabels)
    ax3.set_ylim(bottom=0.0)
    ax3.set_title("D. Single-Thread Fit + Tuning Time (Zero-Base, IQR)", fontsize=11, fontweight="bold")
    ax3.set_xlabel("Imbalance Ratio (Pos:Neg)")
    ax3.set_ylabel("Time (ms)")
    ax3.grid(True, alpha=0.25)
    ax3.legend(fontsize=8, loc="upper left")

    fig.suptitle("Extreme Class Imbalance V2: F1 vs PR-AUC vs Calibration (Matched 300 GD Steps)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "imbalance_benchmark.png")
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    main()
