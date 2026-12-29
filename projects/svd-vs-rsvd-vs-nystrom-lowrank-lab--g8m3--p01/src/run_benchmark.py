"""Run V2 low-rank approximation benchmark with warmed single-threaded timing and clean Pareto plot."""
from __future__ import annotations

import json
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lowrank_methods import (
    approximation_errors,
    exact_truncated_svd,
    make_psd_matrix,
    nystrom_approximation,
    randomized_svd,
)

RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)


def _call_method(m_name: str, A: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    if m_name == "Exact-SVD":
        return exact_truncated_svd(A, k)
    if m_name == "rSVD (q=0)":
        return randomized_svd(A, k, oversampling=10, n_iter=0, rng=rng)
    if m_name == "rSVD (q=1)":
        return randomized_svd(A, k, oversampling=10, n_iter=1, rng=rng)
    if m_name == "rSVD (q=2)":
        return randomized_svd(A, k, oversampling=10, n_iter=2, rng=rng)
    if m_name == "Nystrom-Uniform":
        return nystrom_approximation(A, k, oversampling=10, sampling="uniform", rng=rng)
    if m_name == "Nystrom-DiagColNorm":
        return nystrom_approximation(A, k, oversampling=10, sampling="diag_colnorm", rng=rng)
    if m_name == "Nystrom-RidgeLev":
        return nystrom_approximation(A, k, oversampling=10, sampling="ridge_leverage", rng=rng)
    raise ValueError(m_name)


def run_all() -> dict:
    n = 300
    ranks = [5, 10, 20, 40, 60]
    seeds = [0, 1, 2, 3, 4]
    regimes = ["fast_decay_psd", "slow_decay_psd", "coherent_spiked_psd"]
    methods = [
        "Exact-SVD",
        "rSVD (q=0)",
        "rSVD (q=1)",
        "rSVD (q=2)",
        "Nystrom-Uniform",
        "Nystrom-DiagColNorm",
        "Nystrom-RidgeLev",
    ]

    records = []
    for regime in regimes:
        matrices = [make_psd_matrix(regime, n=n, seed=s) for s in seeds]
        for k in ranks:
            for m_name in methods:
                # Per-method warmup
                _ = _call_method(m_name, matrices[0], k, np.random.default_rng(999))
                fros, specs, times_ms = [], [], []
                n_time_reps = 3 if m_name == "Exact-SVD" else 5
                for s_idx, A in enumerate(matrices):
                    rng = np.random.default_rng(1000 + s_idx * 17 + k)
                    A_hat = _call_method(m_name, A, k, rng)
                    errs = approximation_errors(A, A_hat)
                    fros.append(errs["rel_fro"])
                    specs.append(errs["rel_spec"])
                    # Dedicated warmed timing loop
                    rep_ts = []
                    for r_i in range(n_time_reps):
                        t0 = time.perf_counter()
                        _call_method(m_name, A, k, np.random.default_rng(2000 + r_i))
                        rep_ts.append((time.perf_counter() - t0) * 1000.0)
                    times_ms.append(float(np.median(rep_ts)))

                records.append({
                    "regime": regime,
                    "rank": k,
                    "method": m_name,
                    "rel_fro_mean": float(np.mean(fros)),
                    "rel_fro_std": float(np.std(fros, ddof=1)),
                    "rel_spec_mean": float(np.mean(specs)),
                    "rel_spec_std": float(np.std(specs, ddof=1)),
                    "time_ms_median": float(np.median(times_ms)),
                    "time_ms_iqr": float(np.percentile(times_ms, 75) - np.percentile(times_ms, 25)),
                })

    summary = {"n": n, "oversampling_p": 10, "ranks": ranks, "seeds": len(seeds), "records": records}
    with open(os.path.join(RESULTS_DIR, "lowrank_metrics.json"), "w") as f:
        json.dump(summary, f, indent=2)

    plot_results(records)
    return summary


def plot_results(records: list[dict]) -> None:
    colors = {
        "Exact-SVD": "#1f2937",
        "rSVD (q=0)": "#ef4444",
        "rSVD (q=1)": "#f59e0b",
        "rSVD (q=2)": "#10b981",
        "Nystrom-Uniform": "#8b5cf6",
        "Nystrom-DiagColNorm": "#2563eb",
        "Nystrom-RidgeLev": "#0891b2",
    }
    markers = {
        "Exact-SVD": "s",
        "rSVD (q=0)": "^",
        "rSVD (q=1)": "v",
        "rSVD (q=2)": "o",
        "Nystrom-Uniform": "x",
        "Nystrom-DiagColNorm": "D",
        "Nystrom-RidgeLev": "P",
    }

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.0), dpi=160)

    # Panel 1: Slow Decay PSD - Rel Frobenius Error vs Rank (mean +/- 1 SD)
    ax = axes[0]
    for m in colors:
        sub = [r for r in records if r["regime"] == "slow_decay_psd" and r["method"] == m]
        xs = np.array([r["rank"] for r in sub])
        ys = np.array([r["rel_fro_mean"] for r in sub])
        sd = np.array([r["rel_fro_std"] for r in sub])
        ls = "--" if m == "Exact-SVD" else "-"
        ax.plot(xs, ys, label=m, color=colors[m], marker=markers[m], linestyle=ls, linewidth=1.7, markersize=5)
        ax.fill_between(xs, ys - sd, ys + sd, color=colors[m], alpha=0.12)
    ax.set_title("Slow-Decay PSD (i^-0.7)\nRel. Frobenius Error vs Rank k (mean +/- 1 SD)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Target Rank k")
    ax.set_ylabel("Relative Frobenius Error")
    ax.grid(True, alpha=0.3)

    # Panel 2: Coherent Spiked PSD - Rel Spectral Error vs Rank (log y)
    ax = axes[1]
    for m in colors:
        sub = [r for r in records if r["regime"] == "coherent_spiked_psd" and r["method"] == m]
        xs = np.array([r["rank"] for r in sub])
        ys = np.array([r["rel_spec_mean"] for r in sub])
        ls = "--" if m == "Exact-SVD" else "-"
        ax.semilogy(xs, ys, label=m, color=colors[m], marker=markers[m], linestyle=ls, linewidth=1.7, markersize=5)
    ax.set_title("Coherent Spiked PSD (Rotated 2-Sparse)\nRel. Spectral Error vs Rank k", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Target Rank k")
    ax.set_ylabel("Relative Spectral Error (log scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel 3: Accuracy vs Runtime Pareto at k=20 (Coherent Spiked) with non-overlapping offsets
    ax = axes[2]
    sub_p = [r for r in records if r["regime"] == "coherent_spiked_psd" and r["rank"] == 20]
    offsets = {
        "Nystrom-Uniform": (8, -14),
        "Nystrom-DiagColNorm": (8, 12),
        "Nystrom-RidgeLev": (-15, 16),
        "rSVD (q=0)": (-10, 18),
        "rSVD (q=1)": (-38, -20),
        "rSVD (q=2)": (14, 14),
        "Exact-SVD": (-58, 12),
    }
    xs_all, ys_all = [], []
    for r in sub_p:
        m = r["method"]
        xv, yv = r["time_ms_median"], r["rel_fro_mean"]
        xs_all.append(xv)
        ys_all.append(yv)
        ax.scatter(xv, yv, color=colors[m], marker=markers[m], s=85, zorder=4)
        ox, oy = offsets.get(m, (6, 6))
        ax.annotate(
            m, (xv, yv), textcoords="offset points", xytext=(ox, oy), fontsize=7.8,
            arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.7),
        )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(min(xs_all) * 0.55, max(xs_all) * 2.1)
    ax.set_ylim(min(ys_all) * 0.45, max(ys_all) * 2.2)
    ax.set_title("Accuracy-vs-Runtime Pareto\n(Coherent Spiked PSD, n=300, k=20)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Warmed Median Runtime (ms, log)")
    ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.6, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("Low-Rank Approximation Lab: Exact SVD vs Randomized SVD vs Nystrom (n=300, oversampling p=10)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.10, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "lowrank_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    summary = run_all()
    print(f"Saved P01 V2 benchmark ({len(summary['records'])} records)")
    for r in summary["records"]:
        if r["rank"] == 20 and r["regime"] == "coherent_spiked_psd":
            print(f"  [{r['regime']}] {r['method']:20s} fro={r['rel_fro_mean']:.4f} spec={r['rel_spec_mean']:.4f} t={r['time_ms_median']:.2f}ms")
