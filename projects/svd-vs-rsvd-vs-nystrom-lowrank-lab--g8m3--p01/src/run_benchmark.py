"""Run low-rank approximation benchmark and generate Pareto + accuracy plots."""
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


def run_all() -> dict:
    n = 400
    ranks = [5, 10, 20, 40, 60]
    seeds = [0, 1, 2, 3, 4]
    regimes = ["fast_decay_psd", "slow_decay_psd", "coherent_spiked_psd"]
    methods = [
        "Exact-SVD",
        "rSVD (q=0)",
        "rSVD (q=1)",
        "rSVD (q=2)",
        "Nystrom-Uniform",
        "Nystrom-Leverage",
    ]

    records = []
    for regime in regimes:
        matrices = [make_psd_matrix(regime, n=n, seed=s) for s in seeds]
        # Warmup BLAS once
        _ = randomized_svd(matrices[0], k=10, n_iter=0, rng=np.random.default_rng(99))
        for k in ranks:
            for m_name in methods:
                fros, specs, times_ms = [], [], []
                for s_idx, A in enumerate(matrices):
                    rng = np.random.default_rng(1000 + s_idx * 17 + k)
                    t0 = time.perf_counter()
                    if m_name == "Exact-SVD":
                        A_hat = exact_truncated_svd(A, k)
                    elif m_name == "rSVD (q=0)":
                        A_hat = randomized_svd(A, k, oversampling=10, n_iter=0, rng=rng)
                    elif m_name == "rSVD (q=1)":
                        A_hat = randomized_svd(A, k, oversampling=10, n_iter=1, rng=rng)
                    elif m_name == "rSVD (q=2)":
                        A_hat = randomized_svd(A, k, oversampling=10, n_iter=2, rng=rng)
                    elif m_name == "Nystrom-Uniform":
                        A_hat = nystrom_approximation(A, k, oversampling=10, sampling="uniform", rng=rng)
                    elif m_name == "Nystrom-Leverage":
                        A_hat = nystrom_approximation(A, k, oversampling=10, sampling="diag_leverage", rng=rng)
                    else:
                        raise ValueError(m_name)
                    dt_ms = (time.perf_counter() - t0) * 1000.0
                    errs = approximation_errors(A, A_hat)
                    fros.append(errs["rel_fro"])
                    specs.append(errs["rel_spec"])
                    times_ms.append(dt_ms)

                records.append({
                    "regime": regime,
                    "rank": k,
                    "method": m_name,
                    "rel_fro_mean": float(np.mean(fros)),
                    "rel_fro_std": float(np.std(fros)),
                    "rel_spec_mean": float(np.mean(specs)),
                    "rel_spec_std": float(np.std(specs)),
                    "time_ms_median": float(np.median(times_ms)),
                })

    summary = {"n": n, "ranks": ranks, "seeds": len(seeds), "records": records}
    out_json = os.path.join(RESULTS_DIR, "lowrank_metrics.json")
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)

    plot_results(records, ranks)
    return summary


def plot_results(records: list[dict], ranks: list[int]) -> None:
    colors = {
        "Exact-SVD": "#1f2937",
        "rSVD (q=0)": "#ef4444",
        "rSVD (q=1)": "#f59e0b",
        "rSVD (q=2)": "#10b981",
        "Nystrom-Uniform": "#8b5cf6",
        "Nystrom-Leverage": "#2563eb",
    }
    markers = {
        "Exact-SVD": "s",
        "rSVD (q=0)": "^",
        "rSVD (q=1)": "v",
        "rSVD (q=2)": "o",
        "Nystrom-Uniform": "x",
        "Nystrom-Leverage": "D",
    }

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: Slow Decay PSD - Rel Frobenius Error vs Rank
    ax = axes[0]
    for m in colors:
        sub = [r for r in records if r["regime"] == "slow_decay_psd" and r["method"] == m]
        xs = [r["rank"] for r in sub]
        ys = [r["rel_fro_mean"] for r in sub]
        ls = "--" if m == "Exact-SVD" else "-"
        ax.plot(xs, ys, label=m, color=colors[m], marker=markers[m], linestyle=ls, linewidth=1.8, markersize=5)
    ax.set_title("Slow-Decay PSD (i^-0.7)\nRel. Frobenius Error vs Rank k", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Target Rank k")
    ax.set_ylabel("Relative Frobenius Error (mean, 5 seeds)")
    ax.grid(True, alpha=0.3)

    # Panel 2: Coherent Spiked PSD - Rel Spectral Error vs Rank (log y)
    ax = axes[1]
    for m in colors:
        sub = [r for r in records if r["regime"] == "coherent_spiked_psd" and r["method"] == m]
        xs = [r["rank"] for r in sub]
        ys = [r["rel_spec_mean"] for r in sub]
        ls = "--" if m == "Exact-SVD" else "-"
        ax.semilogy(xs, ys, label=m, color=colors[m], marker=markers[m], linestyle=ls, linewidth=1.8, markersize=5)
    ax.set_title("Coherent Spiked PSD\nRel. Spectral Error vs Rank k", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Target Rank k")
    ax.set_ylabel("Relative Spectral Error (log scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel 3: Accuracy vs Runtime Pareto at k=20 (Coherent Spiked)
    ax = axes[2]
    sub_p = [r for r in records if r["regime"] == "coherent_spiked_psd" and r["rank"] == 20]
    for r in sub_p:
        m = r["method"]
        ax.scatter(r["time_ms_median"], r["rel_fro_mean"], color=colors[m], marker=markers[m], s=85, zorder=4, label=m)
        offset_y = 6 if "q=0" not in m else -12
        ax.annotate(m, (r["time_ms_median"], r["rel_fro_mean"]), textcoords="offset points", xytext=(5, offset_y), fontsize=7.8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("Accuracy-vs-Runtime Pareto\n(Coherent Spiked PSD, n=400, k=20)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Median Wall-Clock Runtime (ms, log)")
    ax.set_ylabel("Relative Frobenius Error (log)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=True, fontsize=8.8, bbox_to_anchor=(0.5, -0.02))
    fig.suptitle("Low-Rank Approximation Lab: Exact SVD vs Randomized SVD vs Nystrom (n=400, p=10)", fontsize=12.5, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    plt.savefig(os.path.join(RESULTS_DIR, "lowrank_benchmark.png"), dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    summary = run_all()
    print(f"Saved P01 benchmark ({len(summary['records'])} records)")
    for r in summary["records"]:
        if r["rank"] == 20 and r["regime"] in ("slow_decay_psd", "coherent_spiked_psd"):
            print(f"  [{r['regime']}] {r['method']:17s} fro={r['rel_fro_mean']:.4f} spec={r['rel_spec_mean']:.4f} t={r['time_ms_median']:.2f}ms")
