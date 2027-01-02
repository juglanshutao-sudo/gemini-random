#!/usr/bin/env python3
"""Benchmark PCA, Kernel PCA, Classical MDS, and Isomap across 4 manifolds (V2)."""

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
    intrinsic_spearman,
    isomap_with_info,
    kernel_pca_rbf,
    pca_svd,
    trustworthiness_continuity,
)


def run_all():
    regimes = ["linear_subspace", "swiss_roll", "s_curve", "noisy_helix"]
    rlabels = {
        "linear_subspace": "Linear\nSubspace",
        "swiss_roll": "Swiss Roll\n(h=16)",
        "s_curve": "S-Curve",
        "noisy_helix": "Noisy Helix",
    }
    methods = {
        "PCA (SVD)": lambda X: (pca_svd(X, 2), 1),
        "Kernel PCA (RBF)": lambda X: (kernel_pca_rbf(X, 2), 1),
        "Classical MDS": lambda X: (classical_mds(X, 2), 1),
        "Isomap (k=7)": lambda X: isomap_with_info(X, 2, n_neighbors=7),
    }
    seeds = list(range(6))
    n_samples = 420
    eval_k = 15
    results = {
        "metadata": {
            "n_samples": n_samples,
            "seeds": seeds,
            "eval_k": eval_k,
            "isomap_k": 7,
            "kpca_gamma": "unsupervised_median_heuristic",
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
            "isomap_sp_backend": "scipy.sparse.csgraph.shortest_path",
        },
        "regimes": {},
    }

    # Warm-up
    Xw, _ = generate_manifold("linear_subspace", n=120, seed=99)
    for fn in methods.values():
        fn(Xw)

    for rname in regimes:
        results["regimes"][rname] = {}
        for mname, fn in methods.items():
            ts, cs, rhos, mss, comps = [], [], [], [], []
            for s in seeds:
                X, t_param = generate_manifold(rname, n=n_samples, seed=s)
                t0 = time.perf_counter()
                Z, n_comp = fn(X)
                ms = (time.perf_counter() - t0) * 1000.0
                T, C = trustworthiness_continuity(X, Z, k=eval_k)
                rho = intrinsic_spearman(Z, t_param)
                ts.append(T)
                cs.append(C)
                rhos.append(rho)
                mss.append(ms)
                comps.append(n_comp)
            results["regimes"][rname][mname] = {
                "trust_median": round(float(np.median(ts)), 4),
                "trust_p25": round(float(np.percentile(ts, 25)), 4),
                "trust_p75": round(float(np.percentile(ts, 75)), 4),
                "cont_median": round(float(np.median(cs)), 4),
                "cont_p25": round(float(np.percentile(cs, 25)), 4),
                "cont_p75": round(float(np.percentile(cs, 75)), 4),
                "spearman_median": round(float(np.median(rhos)), 4),
                "ms_median": round(float(np.median(mss)), 2),
                "ms_p25": round(float(np.percentile(mss, 25)), 2),
                "ms_p75": round(float(np.percentile(mss, 75)), 2),
                "n_components_max": int(max(comps)),
            }

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifold_metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # Plot 3-panel dot-and-IQR errorbar chart (no truncated/log bars)
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "PCA (SVD)": "#64748b",
        "Kernel PCA (RBF)": "#f59e0b",
        "Classical MDS": "#0ea5e9",
        "Isomap (k=7)": "#10b981",
    }
    markers = {"PCA (SVD)": "s", "Kernel PCA (RBF)": "^", "Classical MDS": "o", "Isomap (k=7)": "D"}
    mnames = list(methods.keys())
    offsets = [-0.21, -0.07, 0.07, 0.21]

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.19, left=0.06, right=0.98, wspace=0.27)
    x = np.arange(len(regimes))

    # Panel A: Trustworthiness T(15)
    ax = axes[0]
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["trust_median"] for r in regimes]
        lo = [meds[j] - results["regimes"][r][m]["trust_p25"] for j, r in enumerate(regimes)]
        hi = [results["regimes"][r][m]["trust_p75"] - meds[j] for j, r in enumerate(regimes)]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt=markers[m], color=colors[m],
            label=m, markersize=6.8, capsize=3.0, linewidth=1.4, elinewidth=1.3,
        )
    ax.set_title(f"A. Trustworthiness T({eval_k})", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("Trustworthiness (Median & IQR)")
    ax.set_ylim(0.68, 1.03)
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel B: Continuity C(15)
    ax = axes[1]
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["cont_median"] for r in regimes]
        lo = [meds[j] - results["regimes"][r][m]["cont_p25"] for j, r in enumerate(regimes)]
        hi = [results["regimes"][r][m]["cont_p75"] - meds[j] for j, r in enumerate(regimes)]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt=markers[m], color=colors[m],
            label=m, markersize=6.8, capsize=3.0, linewidth=1.4, elinewidth=1.3,
        )
    ax.set_title(f"B. Continuity C({eval_k})", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("Continuity (Median & IQR)")
    ax.set_ylim(0.68, 1.03)
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel C: Single-Thread Runtime (ms, log scale dot+IQR)
    ax = axes[2]
    for i, m in enumerate(mnames):
        meds = [results["regimes"][r][m]["ms_median"] for r in regimes]
        lo = [max(0.0, meds[j] - results["regimes"][r][m]["ms_p25"]) for j, r in enumerate(regimes)]
        hi = [max(0.0, results["regimes"][r][m]["ms_p75"] - meds[j]) for j, r in enumerate(regimes)]
        ax.errorbar(
            x + offsets[i], meds, yerr=[lo, hi], fmt=markers[m], color=colors[m],
            label=m, markersize=6.8, capsize=3.0, linewidth=1.4, elinewidth=1.3,
        )
    ax.set_yscale("log")
    ax.set_ylim(0.05, 150.0)
    ax.set_yticks([0.1, 1.0, 10.0, 100.0])
    ax.set_yticklabels(["0.1", "1", "10", "100"])
    ax.set_title(f"C. Single-Thread Runtime (N={n_samples}, ms)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([rlabels[r] for r in regimes], fontsize=8.3)
    ax.set_ylabel("Wall-Clock Time (ms, log scale)")
    ax.grid(True, axis="y", which="major", linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle(f"Manifold Learning Benchmark (N={n_samples}, 6 Seeds, eval_k={eval_k}, isomap_k=7)", fontsize=11.2, fontweight="bold", y=0.97)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.90), fontsize=9.2)
    fig.text(0.5, 0.02, "Note: PCA and Classical MDS are mathematically identical on Euclidean distances (hence overlapping T/C); Isomap uses compiled scipy.sparse.csgraph.", ha="center", fontsize=8.0, color="#475569")
    fig.savefig(out_dir / "manifold_benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    run_all()
