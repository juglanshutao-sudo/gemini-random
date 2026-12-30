#!/usr/bin/env python3
"""Benchmark PCA, Kernel PCA, Classical MDS, and Isomap across 4 manifolds."""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from manifold_algos import (
    classical_mds,
    generate_manifold,
    isomap,
    kernel_pca_rbf,
    pca_svd,
    trustworthiness_continuity,
)


def run_all():
    regimes = ["linear_subspace", "swiss_roll", "s_curve", "noisy_helix"]
    rlabels = {
        "linear_subspace": "Linear\nSubspace",
        "swiss_roll": "Swiss Roll",
        "s_curve": "S-Curve",
        "noisy_helix": "Noisy Helix",
    }
    methods = {
        "PCA (SVD)": lambda X: pca_svd(X, 2),
        "Kernel PCA (RBF)": lambda X: kernel_pca_rbf(X, 2),
        "Classical MDS": lambda X: classical_mds(X, 2),
        "Isomap (k=10)": lambda X: isomap(X, 2, n_neighbors=10),
    }
    seeds = list(range(6))
    n_samples = 240
    results = {
        "metadata": {
            "n_samples": n_samples,
            "seeds": seeds,
            "eval_k": 10,
            "isomap_k": 10,
            "kpca_gamma": "unsupervised_median_heuristic",
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "regimes": {},
    }

    for rname in regimes:
        results["regimes"][rname] = {}
        for mname, fn in methods.items():
            ts, cs, mss = [], [], []
            for s in seeds:
                X, _ = generate_manifold(rname, n=n_samples, seed=s)
                t0 = time.perf_counter()
                Z = fn(X)
                ms = (time.perf_counter() - t0) * 1000.0
                T, C = trustworthiness_continuity(X, Z, k=10)
                ts.append(T)
                cs.append(C)
                mss.append(ms)
            results["regimes"][rname][mname] = {
                "trust_median": round(float(np.median(ts)), 4),
                "trust_p25": round(float(np.percentile(ts, 25)), 4),
                "trust_p75": round(float(np.percentile(ts, 75)), 4),
                "cont_median": round(float(np.median(cs)), 4),
                "ms_median": round(float(np.median(mss)), 2),
                "ms_p25": round(float(np.percentile(mss, 25)), 2),
                "ms_p75": round(float(np.percentile(mss, 75)), 2),
            }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifold_metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # Plot 3-panel chart
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "PCA (SVD)": "#64748b",
        "Kernel PCA (RBF)": "#f59e0b",
        "Classical MDS": "#0ea5e9",
        "Isomap (k=10)": "#10b981",
    }
    mnames = list(methods.keys())

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    fig.subplots_adjust(top=0.80, bottom=0.18, left=0.06, right=0.98, wspace=0.28)

    # Panel 1: Trustworthiness T(10)
    ax = axes[0]
    x = np.arange(len(regimes))
    w = 0.18
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["trust_median"] for r in regimes]
        lo = [meds[j] - results["regimes"][r][m]["trust_p25"] for j, r in enumerate(regimes)]
        hi = [results["regimes"][r][m]["trust_p75"] - meds[j] for j, r in enumerate(regimes)]
        ax.bar(x + (i - 1.5) * w, meds, width=w, color=colors[m], label=m, yerr=[lo, hi], capsize=2.5, error_kw={"lw": 1.0})
    ax.set_title("A. Neighborhood Trustworthiness T(10)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.5)
    ax.set_ylabel("Trustworthiness (Median & IQR)")
    ax.set_ylim(0.55, 1.04)
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel 2: Continuity C(10)
    ax = axes[1]
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["cont_median"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, meds, width=w, color=colors[m], label=m, alpha=0.9)
    ax.set_title("B. Neighborhood Continuity C(10)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.5)
    ax.set_ylabel("Continuity (Median)")
    ax.set_ylim(0.55, 1.04)
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel 3: Single-threaded Runtime (ms, log scale)
    ax = axes[2]
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["ms_median"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, meds, width=w, color=colors[m], label=m, alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("C. Single-Thread Runtime (N=240, ms)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.5)
    ax.set_ylabel("Median Wall-Clock Time (ms, log)")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.96), fontsize=9.5)
    fig.savefig(out_dir / "manifold_benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    run_all()
