"""V2 Benchmark for P02: Clustering Geometry & Failure Modes.

Remediates all Wave-2 findings:
- Replaces oracle eps_map with unsupervised k-NN distance quantile heuristic (auto_dbscan_eps)
- Matches n_init=5 across k-Means++, GMM EM, and Spectral
- Reports Median + IQR (p25-p75) for BOTH ARI and runtime (never exceeds ARI=1.0!)
- Shared figure-level legend cleanly above both panels (zero bar overlap)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clustering_algos import (
    kmeans_pp, gmm_em, dbscan, auto_dbscan_eps, spectral_clustering, adjusted_rand_index, generate_regime
)

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)


def main():
    regimes = ["isotropic_blobs", "anisotropic_ellipses", "concentric_rings", "two_moons"]
    labels_pretty = ["Isotropic Blobs", "Anisotropic Ellipses", "Concentric Rings", "Two Moons"]
    methods = ["k-Means++", "GMM (EM)", "DBSCAN (Auto-eps)", "Spectral"]
    seeds = list(range(8))

    # Untimed warmup
    Xw, _, kw = generate_regime("isotropic_blobs", n=120, seed=99)
    kmeans_pp(Xw, kw, n_init=2, seed=0)
    gmm_em(Xw, kw, n_init=2, seed=0)
    dbscan(Xw, eps=auto_dbscan_eps(Xw, min_samples=6), min_samples=6)
    spectral_clustering(Xw, kw, n_neighbors=12, seed=0)

    results = {}
    auto_eps_log = {}
    for reg in regimes:
        results[reg] = {}
        eps_vals = []
        for m in methods:
            aris, times = [], []
            for s in seeds:
                X, y, k = generate_regime(reg, n=360, seed=s)
                t0 = time.perf_counter()
                if m == "k-Means++":
                    yp = kmeans_pp(X, k, n_init=5, seed=s)
                elif m == "GMM (EM)":
                    yp = gmm_em(X, k, n_init=5, seed=s)
                elif m == "DBSCAN (Auto-eps)":
                    eps = auto_dbscan_eps(X, min_samples=6, quantile=0.85)
                    eps_vals.append(eps)
                    yp = dbscan(X, eps=eps, min_samples=6)
                else:
                    yp = spectral_clustering(X, k, n_neighbors=12, seed=s)
                dt = (time.perf_counter() - t0) * 1000.0
                aris.append(adjusted_rand_index(y, yp))
                times.append(dt)
            results[reg][m] = {
                "ari_median": round(float(np.median(aris)), 4),
                "ari_p25": round(float(np.percentile(aris, 25)), 4),
                "ari_p75": round(float(np.percentile(aris, 75)), 4),
                "ari_mean": round(float(np.mean(aris)), 4),
                "ari_sd": round(float(np.std(aris, ddof=1)), 4),
                "ms_median": round(float(np.median(times)), 3),
                "ms_p25": round(float(np.percentile(times, 25)), 3),
                "ms_p75": round(float(np.percentile(times, 75)), 3),
            }
        auto_eps_log[reg] = round(float(np.median(eps_vals)), 4)

    payload = {
        "metadata": {
            "n_samples": 360, "seeds": seeds, "n_init": 5,
            "dbscan_min_samples": 6, "dbscan_eps_protocol": "unsupervised_85pct_knn_quantile",
            "dbscan_auto_eps_median": auto_eps_log,
            "spectral_n_neighbors": 12,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "unset"),
        },
        "regimes": results,
    }
    (RES / "clustering_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Visual chart (V2: shared top legend, zero overlap, Median + IQR for both ARI & runtime)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.4), dpi=160)
    cols = {"k-Means++": "#1f77b4", "GMM (EM)": "#ff7f0e", "DBSCAN (Auto-eps)": "#2ca02c", "Spectral": "#9467bd"}
    x = np.arange(len(regimes))
    w = 0.19

    ax = axes[0]
    for idx, m in enumerate(methods):
        meds = [results[r][m]["ari_median"] for r in regimes]
        lo = [max(0.0, results[r][m]["ari_median"] - results[r][m]["ari_p25"]) for r in regimes]
        hi = [max(0.0, results[r][m]["ari_p75"] - results[r][m]["ari_median"]) for r in regimes]
        ax.bar(x + (idx - 1.5) * w, meds, width=w, yerr=[lo, hi], capsize=3, label=m, color=cols[m], alpha=0.88)
    ax.axhline(1.0, ls="--", lw=1.0, color="#94a3b8")
    ax.set_xticks(x)
    ax.set_xticklabels(labels_pretty, rotation=12, ha="right")
    ax.set_ylim(-0.05, 1.10)
    ax.set_ylabel("Adjusted Rand Index (Median & IQR)")
    ax.set_title("Clustering Accuracy Across 4 Geometric Regimes (8 Seeds)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    for idx, m in enumerate(methods):
        meds = [results[r][m]["ms_median"] for r in regimes]
        lo = [max(0.0, results[r][m]["ms_median"] - results[r][m]["ms_p25"]) for r in regimes]
        hi = [max(0.0, results[r][m]["ms_p75"] - results[r][m]["ms_median"]) for r in regimes]
        ax.bar(x + (idx - 1.5) * w, meds, width=w, yerr=[lo, hi], capsize=3, label=m, color=cols[m], alpha=0.88)
    ax.set_yscale("log")
    ax.set_yticks([1, 2, 5, 10, 20, 50])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xticks(x)
    ax.set_xticklabels(labels_pretty, rotation=12, ha="right")
    ax.set_ylabel("Runtime (ms, log, Median & IQR)")
    ax.set_title("Compute Cost per Regime (N=360, Single-Thread BLAS)", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=False, fontsize=10)
    fig.suptitle("Batch 13 P02: k-Means++ vs Full-Cov GMM EM vs Unsupervised DBSCAN vs Spectral", fontsize=13, fontweight="bold", y=0.99)
    fig.subplots_adjust(top=0.80, bottom=0.17, left=0.07, right=0.98, wspace=0.22)
    fig.savefig(RES / "clustering_benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P02 V2 done: rings Spectral={results['concentric_rings']['Spectral']['ari_median']:.3f} vs kMeans={results['concentric_rings']['k-Means++']['ari_median']:.3f} | ellipses GMM={results['anisotropic_ellipses']['GMM (EM)']['ari_median']:.3f}")


if __name__ == "__main__":
    main()
