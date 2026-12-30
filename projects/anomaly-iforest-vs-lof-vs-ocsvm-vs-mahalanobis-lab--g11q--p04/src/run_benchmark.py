"""Benchmark Mahalanobis vs Isolation Forest vs LOF vs OC-SVM across 4 anomaly regimes."""
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from anomaly_lab import (
    generate_anomaly_dataset,
    score_mahalanobis,
    score_iforest,
    score_lof,
    score_ocsvm,
    evaluate_detector,
)


def main():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["global_elliptical", "multi_density_local", "nonconvex_ring", "high_dim_noise"]
    methods = ["Mahalanobis", "IForest", "LOF", "OC-SVM"]
    n_seeds = 15

    summary = {reg: {m: {"pr": [], "roc": [], "ms": []} for m in methods} for reg in regimes}

    for reg in regimes:
        for s in range(n_seeds):
            X, y = generate_anomaly_dataset(reg, n_inliers=400, n_outliers=25, seed=100 + s)
            for name, fn in [
                ("Mahalanobis", lambda d: score_mahalanobis(d)),
                ("IForest", lambda d: score_iforest(d, seed=s)),
                ("LOF", lambda d: score_lof(d, n_neighbors=20)),
                ("OC-SVM", lambda d: score_ocsvm(d)),
            ]:
                t0 = time.perf_counter()
                sc = fn(X)
                dt = (time.perf_counter() - t0) * 1e3
                m = evaluate_detector(sc, y)
                summary[reg][name]["pr"].append(m["pr_auc"])
                summary[reg][name]["roc"].append(m["roc_auc"])
                summary[reg][name]["ms"].append(dt)

    agg = {}
    for reg in regimes:
        agg[reg] = {}
        for m in methods:
            agg[reg][m] = {
                "pr_mean": float(np.mean(summary[reg][m]["pr"])),
                "pr_sd": float(np.std(summary[reg][m]["pr"], ddof=1)),
                "roc_mean": float(np.mean(summary[reg][m]["roc"])),
                "roc_sd": float(np.std(summary[reg][m]["roc"], ddof=1)),
                "ms_median": float(np.median(summary[reg][m]["ms"])),
            }

    (out_dir / "anomaly_metrics.json").write_text(json.dumps(agg, indent=2), encoding="utf-8")

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    colors = {"Mahalanobis": "#d62728", "IForest": "#1f77b4", "LOF": "#2ca02c", "OC-SVM": "#ff7f0e"}
    labels = ["Global\nElliptical", "Multi-Density\nLocal", "Non-Convex\nRing", "High-Dim\nNoise (20D)"]
    x = np.arange(len(regimes))
    w = 0.19

    # Panel 1: PR-AUC
    ax = axes[0]
    for idx, m in enumerate(methods):
        means = [agg[r][m]["pr_mean"] for r in regimes]
        sds = [agg[r][m]["pr_sd"] for r in regimes]
        ax.bar(x + (idx - 1.5) * w, means, w, yerr=sds, capsize=2.5, color=colors[m], label=m)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("PR-AUC (mean +/- 1 SD)")
    ax.set_title("PR-AUC Across 4 Anomaly Regimes")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8, ncol=2, loc="upper right")

    # Panel 2: ROC-AUC
    ax = axes[1]
    for idx, m in enumerate(methods):
        means = [agg[r][m]["roc_mean"] for r in regimes]
        sds = [agg[r][m]["roc_sd"] for r in regimes]
        ax.bar(x + (idx - 1.5) * w, means, w, yerr=sds, capsize=2.5, color=colors[m], label=m)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("ROC-AUC (mean +/- 1 SD)")
    ax.set_title("ROC-AUC Across 4 Anomaly Regimes")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(fontsize=8, ncol=2, loc="lower left")

    # Panel 3: Median Latency vs Mean PR-AUC
    ax = axes[2]
    for m in methods:
        avg_pr = float(np.mean([agg[r][m]["pr_mean"] for r in regimes]))
        avg_ms = float(np.mean([agg[r][m]["ms_median"] for r in regimes]))
        ax.scatter(avg_ms, avg_pr, s=110, color=colors[m], label=m, zorder=4)
        ax.annotate(m, (avg_ms, avg_pr), xytext=(7, 4), textcoords="offset points", fontsize=9, fontweight="bold", color=colors[m])
    ax.set_xscale("log")
    ax.set_ylim(0.3, 1.05)
    ax.set_xlabel("Mean Median Latency per Dataset (ms, log)")
    ax.set_ylabel("Macro-Average PR-AUC")
    ax.set_title("Accuracy vs Latency Trade-off")
    ax.grid(True, alpha=0.3)

    fig.suptitle("Unsupervised Anomaly Detection Lab: Mahalanobis vs IForest vs LOF vs OC-SVM (15 Seeds)", fontsize=12.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "anomaly_benchmark.png")
    plt.close(fig)
    for r in regimes:
        print(r, {m: round(agg[r][m]["pr_mean"], 3) for m in methods})


if __name__ == "__main__":
    main()
