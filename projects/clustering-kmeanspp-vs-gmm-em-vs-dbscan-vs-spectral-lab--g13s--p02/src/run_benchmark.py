"""V1 Benchmark for P02: k-Means++ vs Full-Cov GMM EM vs DBSCAN vs Normalized Spectral."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from clustering_algos import kmeans_pp, gmm_em, dbscan, spectral_clustering, adjusted_rand_index, generate_regime

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    seeds = list(range(8))
    regimes = ["isotropic_blobs", "anisotropic_ellipses", "concentric_rings", "two_moons"]
    eps_map = {"isotropic_blobs": 0.9, "anisotropic_ellipses": 0.65, "concentric_rings": 0.45, "two_moons": 0.25}
    algos = ["k-Means++", "GMM (EM)", "DBSCAN", "Spectral"]

    summary = {}
    for reg in regimes:
        summary[reg] = {}
        for a in algos:
            aris, times = [], []
            for s in seeds:
                X, y, k = generate_regime(reg, 360, s)
                t0 = time.perf_counter()
                if a == "k-Means++":
                    yp = kmeans_pp(X, k, seed=s)
                elif a == "GMM (EM)":
                    yp = gmm_em(X, k, seed=s)
                elif a == "DBSCAN":
                    yp = dbscan(X, eps=eps_map[reg], min_samples=6)
                else:
                    yp = spectral_clustering(X, k, n_neighbors=12, seed=s)
                times.append((time.perf_counter() - t0) * 1000.0)
                aris.append(adjusted_rand_index(y, yp))
            summary[reg][a] = {
                "ari_mean": float(np.mean(aris)),
                "ari_sd": float(np.std(aris)),
                "ms_median": float(np.median(times)),
            }

    payload = {"metadata": {"n_seeds": len(seeds), "seeds": seeds, "N": 360}, "regimes": summary}
    (RESULTS_DIR / "clustering_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.2), dpi=160)
    cols = {"k-Means++": "#1f77b4", "GMM (EM)": "#ff7f0e", "DBSCAN": "#2ca02c", "Spectral": "#9467bd"}
    x = np.arange(len(regimes))
    w = 0.19
    ax = axes[0]
    for i, a in enumerate(algos):
        means = [summary[r][a]["ari_mean"] for r in regimes]
        sds = [summary[r][a]["ari_sd"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=sds, capsize=3, color=cols[a], label=a)
    ax.axhline(0.0, color="#666", ls="--", lw=1.0, label="Chance ARI (0.0)")
    ax.set_xticks(x)
    ax.set_xticklabels(["Isotropic\nBlobs", "Anisotropic\nEllipses", "Concentric\nRings", "Two\nMoons"], fontsize=9)
    ax.set_ylim(-0.08, 1.15)
    ax.set_ylabel("Adjusted Rand Index (ARI, higher better)")
    ax.set_title("Clustering Accuracy Across 4 Geometric Regimes (8 Seeds)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right", ncol=2)

    ax = axes[1]
    for i, a in enumerate(algos):
        ms = [summary[r][a]["ms_median"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, ms, w, color=cols[a], label=a)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Isotropic\nBlobs", "Anisotropic\nEllipses", "Concentric\nRings", "Two\nMoons"], fontsize=9)
    ax.set_ylabel("Median Runtime (ms, log)")
    ax.set_title("Runtime Comparison (N=360, Single-Thread BLAS)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right")

    fig.suptitle("Unsupervised Clustering Geometry & Failure-Mode Benchmark (8 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "clustering_benchmark.png")
    plt.close(fig)
    print(f"P02 V1 done: rings Spectral={summary['concentric_rings']['Spectral']['ari_mean']:.3f} vs kMeans={summary['concentric_rings']['k-Means++']['ari_mean']:.3f} | ellipses GMM={summary['anisotropic_ellipses']['GMM (EM)']['ari_mean']:.3f}")


if __name__ == "__main__":
    main()
