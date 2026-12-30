"""V2 Benchmark: Classical vs Robust Mahalanobis vs IForest vs LOF vs OC-SVM (15 seeds, warmed, unoccluded chart)."""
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
    score_robust_mahalanobis,
    score_iforest,
    score_lof,
    score_ocsvm,
    evaluate_detector,
)


def main():
    out_dir = pathlib.Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["global_elliptical", "multi_density_local", "nonconvex_ring", "high_dim_noise"]
    methods = ["Mahalanobis", "RobustMahal", "IForest", "LOF", "OC-SVM"]
    n_seeds = 15

    # Warmup
    Xw, _ = generate_anomaly_dataset("global_elliptical", 100, 10, seed=999)
    score_mahalanobis(Xw)
    score_robust_mahalanobis(Xw)
    score_iforest(Xw, seed=0)
    score_lof(Xw, n_neighbors=15)
    score_ocsvm(Xw)

    summary = {reg: {m: {"pr": [], "roc": [], "ms": []} for m in methods} for reg in regimes}
    all_ms = {m: [] for m in methods}

    for reg in regimes:
        for s in range(n_seeds):
            X, y = generate_anomaly_dataset(reg, n_inliers=400, n_outliers=25, seed=100 + s)
            for name, fn in [
                ("Mahalanobis", lambda d: score_mahalanobis(d)),
                ("RobustMahal", lambda d: score_robust_mahalanobis(d)),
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
                all_ms[name].append(dt)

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

    pooled = {}
    for m in methods:
        pr_all = [agg[r][m]["pr_mean"] for r in regimes]
        pooled[m] = {
            "macro_pr": float(np.mean(pr_all)),
            "ms_median": float(np.median(all_ms[m])),
            "ms_p25": float(np.percentile(all_ms[m], 25)),
            "ms_p75": float(np.percentile(all_ms[m], 75)),
        }

    (out_dir / "anomaly_metrics.json").write_text(json.dumps({"regimes": agg, "pooled": pooled}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.2), dpi=160)
    colors = {
        "Mahalanobis": "#d62728",
        "RobustMahal": "#9467bd",
        "IForest": "#1f77b4",
        "LOF": "#2ca02c",
        "OC-SVM": "#ff7f0e",
    }
    labels = ["Global\nElliptical", "Multi-Density\nLocal", "Non-Convex\nRing", "High-Dim\nNoise (20D)"]
    x = np.arange(len(regimes))
    w = 0.16

    # Panel 1: PR-AUC
    ax = axes[0]
    for idx, m in enumerate(methods):
        means = [agg[r][m]["pr_mean"] for r in regimes]
        sds = [agg[r][m]["pr_sd"] for r in regimes]
        ax.bar(x + (idx - 2.0) * w, means, w, yerr=sds, capsize=2, color=colors[m], label=m)
    ax.axhline(1.0, color="#444", ls=":", lw=1.0)
    ax.axhline(25.0 / 425.0, color="#777", ls="--", lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("PR-AUC (mean +/- 1 SD)")
    ax.set_title("PR-AUC Across 4 Regimes (chance=0.059)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel 2: ROC-AUC
    ax = axes[1]
    for idx, m in enumerate(methods):
        means = [agg[r][m]["roc_mean"] for r in regimes]
        sds = [agg[r][m]["roc_sd"] for r in regimes]
        bars = ax.bar(x + (idx - 2.0) * w, means, w, yerr=sds, capsize=2, color=colors[m])
        # Mark 0.00 explicitly on zero-height bars (e.g. Mahalanobis on nonconvex_ring)
        for bi, val in enumerate(means):
            if val < 0.02:
                ax.text(x[bi] + (idx - 2.0) * w, 0.03, "0.00", ha="center", va="bottom", fontsize=7, color=colors[m], fontweight="bold")
    ax.axhline(1.0, color="#444", ls=":", lw=1.0)
    ax.axhline(0.5, color="#777", ls="--", lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("ROC-AUC (mean +/- 1 SD)")
    ax.set_title("ROC-AUC Across 4 Regimes (chance=0.50)")
    ax.grid(True, axis="y", alpha=0.3)

    # Panel 3: Pooled Median Latency (with IQR xerr) vs Macro PR-AUC, clean non-clipped offsets
    ax = axes[2]
    offsets = {
        "Mahalanobis": (8, 5),
        "RobustMahal": (8, -11),
        "LOF": (8, 4),
        "OC-SVM": (-46, -13),
        "IForest": (-46, 8),
    }
    for m in methods:
        pm = pooled[m]
        xerr = [[max(0.0, pm["ms_median"] - pm["ms_p25"])], [max(0.0, pm["ms_p75"] - pm["ms_median"])]]
        ax.errorbar(pm["ms_median"], pm["macro_pr"], xerr=xerr, fmt="o", ms=8, capsize=3, color=colors[m], zorder=4)
        ox, oy = offsets[m]
        ax.annotate(m, (pm["ms_median"], pm["macro_pr"]), xytext=(ox, oy), textcoords="offset points", fontsize=8.8, fontweight="bold", color=colors[m])
    ax.set_xscale("log")
    ax.set_xlim(0.06, 260)
    ax.set_ylim(0.35, 1.02)
    ax.set_xlabel("Pooled Latency per Dataset (ms, median & IQR, log)")
    ax.set_ylabel("Macro-Average PR-AUC (4 Regimes)")
    ax.set_title("Accuracy vs Latency Trade-off")
    ax.grid(True, alpha=0.3)

    handles, leg_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, leg_labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=5, fontsize=8.8, frameon=True)
    fig.suptitle("Unsupervised Anomaly Detection Lab (V2): 400 Inliers + 25 Outliers (5.9%), 15 Seeds", fontsize=12.0, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    fig.savefig(out_dir / "anomaly_benchmark.png")
    plt.close(fig)
    for r in regimes:
        print(r, {m: round(agg[r][m]["pr_mean"], 3) for m in methods})


if __name__ == "__main__":
    main()
