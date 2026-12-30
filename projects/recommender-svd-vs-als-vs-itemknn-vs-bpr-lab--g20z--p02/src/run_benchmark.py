"""Implicit-Feedback Top-K Recommender Benchmark (Batch g20z P02 V2)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from recommenders import (
    generate_implicit_data,
    fit_puresvd,
    fit_ease_r,
    fit_implicit_als,
    fit_item_knn,
    fit_bpr_sgd,
    fit_popularity,
    eval_topk,
)


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("sparse_uniform", 0.06, 0.0),
        ("dense_uniform", 0.16, 0.0),
        ("skewed_popularity", 0.08, 1.8),
    ]
    methods = ["PureSVD", "EASE^R", "Implicit ALS", "ItemKNN", "BPR-SGD", "Popularity"]
    seeds = 10
    results = {}
    wilcoxon_tests = {}

    for rname, density, skew in regimes:
        results[rname] = {}
        raw_ndcg = {m: [] for m in methods}
        datasets = [generate_implicit_data(120, 100, rank=8, density=density, seed=200 + s, pop_skew=skew) for s in range(seeds)]
        for m in methods:
            ndcgs, recalls, covs, times = [], [], [], []
            for s, (train, test) in enumerate(datasets):
                t0 = time.perf_counter()
                if m == "PureSVD":
                    scores = fit_puresvd(train, rank=8)
                elif m == "EASE^R":
                    scores = fit_ease_r(train, l2=25.0)
                elif m == "Implicit ALS":
                    scores = fit_implicit_als(train, rank=8, alpha=15.0, reg=0.8, iters=10, seed=s)
                elif m == "ItemKNN":
                    scores = fit_item_knn(train, k=20)
                elif m == "BPR-SGD":
                    scores = fit_bpr_sgd(train, rank=8, lr=0.05, reg=0.01, epochs=25, seed=s)
                else:
                    scores = fit_popularity(train)
                dt = (time.perf_counter() - t0) * 1000.0
                ev = eval_topk(scores, train, test, k=10)
                ndcgs.append(ev["ndcg10"])
                recalls.append(ev["recall10"])
                covs.append(ev["coverage"])
                times.append(dt)
            raw_ndcg[m] = ndcgs
            results[rname][m] = {
                "ndcg_med": float(np.median(ndcgs)),
                "ndcg_p25": float(np.percentile(ndcgs, 25)),
                "ndcg_p75": float(np.percentile(ndcgs, 75)),
                "recall_med": float(np.median(recalls)),
                "coverage_med": float(np.median(covs)),
                "coverage_p25": float(np.percentile(covs, 25)),
                "coverage_p75": float(np.percentile(covs, 75)),
                "ms_med": float(np.median(times)),
                "ms_p25": float(np.percentile(times, 25)),
                "ms_p75": float(np.percentile(times, 75)),
            }
        # Paired Wilcoxon tests on NDCG@10 (n=10 seeds)
        best_m = max(methods, key=lambda mm: results[rname][mm]["ndcg_med"])
        stat_pop, p_pop = wilcoxon(raw_ndcg[best_m], raw_ndcg["Popularity"])
        comp_m = "EASE^R" if best_m != "EASE^R" else "PureSVD"
        stat_cmp, p_cmp = wilcoxon(raw_ndcg[best_m], raw_ndcg[comp_m])
        wilcoxon_tests[rname] = {
            "best_model": best_m,
            "vs_popularity_p": round(float(p_pop), 5),
            f"vs_{comp_m}_p": round(float(p_cmp), 5),
        }

    (out_dir / "recommender_metrics.json").write_text(
        json.dumps({"seeds": seeds, "regimes": results, "wilcoxon_tests": wilcoxon_tests}, indent=2),
        encoding="utf-8",
    )

    fig, axes = plt.subplots(1, 3, figsize=(16.2, 5.0), dpi=150)
    colors = ["#1f77b4", "#17becf", "#2ca02c", "#ff7f0e", "#9467bd", "#7f7f7f"]
    rlabels = ["Sparse Uniform\n(6%)", "Dense Uniform\n(16%)", "Popularity Skew\n(8%)"]
    x = np.arange(len(regimes))
    w = 0.13

    for ax_idx, (metric_key, p25_key, p75_key, title, ylabel) in enumerate([
        ("ndcg_med", "ndcg_p25", "ndcg_p75", "A. Top-10 Ranking Quality (IQR, seeds=10)", "Median NDCG@10"),
        ("coverage_med", "coverage_p25", "coverage_p75", "B. Catalog Coverage@10 (IQR, seeds=10)", "Catalog Coverage Ratio"),
    ]):
        ax = axes[ax_idx]
        for mi, m in enumerate(methods):
            vals = [results[r[0]][m][metric_key] for r in regimes]
            lo = [max(0.0, results[r[0]][m][metric_key] - results[r[0]][m][p25_key]) for r in regimes]
            hi = [max(0.0, results[r[0]][m][p75_key] - results[r[0]][m][metric_key]) for r in regimes]
            ax.bar(x + (mi - 2.5) * w, vals, width=w, color=colors[mi], label=m, yerr=[lo, hi], capsize=2.0, alpha=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(rlabels, fontsize=8.5)
        ax.set_title(title, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    ms_vals = [results["sparse_uniform"][m]["ms_med"] for m in methods]
    bars = ax.barh(methods, ms_vals, color=colors, alpha=0.9)
    ax.set_xscale("log")
    ax.set_title("C. Training Runtime (Sparse, Log Scale)", fontweight="bold")
    ax.set_xlabel("Median Runtime (ms, seeds=10)")
    ax.set_xlim(right=max(ms_vals) * 14.0)
    for b, v in zip(bars, ms_vals):
        ax.text(v * 1.18, b.get_y() + b.get_height() / 2, f"{v:.2f} ms", va="center", fontsize=8.5)
    ax.grid(True, which="both", axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=True, fontsize=8.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Implicit-Feedback Top-K Recommenders: PureSVD vs EASE^R vs ALS vs ItemKNN vs BPR-SGD (Batch g20z P02 V2)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "recommender_benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    main()
