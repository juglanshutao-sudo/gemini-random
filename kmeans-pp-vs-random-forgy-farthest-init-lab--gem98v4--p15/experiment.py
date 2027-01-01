#!/usr/bin/env python3
"""Exploratory R&D (P15 / gem98v4): k-means++ vs Forgy Random vs Farthest-First vs Uniform Range Initialization.

Evaluates 4 centroid seeding strategies across 12 reproducible seeds in two regimes (K=8, d=4):
  1) clean_separated: 8 well-separated Gaussian clusters (N=640)
  2) outlier_contaminated: 8 clusters + 12 far-field outliers (distance ~18 sigma)
Metrics: Final Within-Cluster SSE (lower is better) and Lloyd iterations to convergence.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(101, 113))
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "SUPPORTED", "有条件成立": "CONDITIONALLY SUPPORTED", "部分成立": "PARTIALLY SUPPORTED", "已否证": "REFUTED"}


def paired_t_df11(diffs: list[float]) -> dict[str, float | bool]:
    n = len(diffs)
    assert n == 12
    mean_d = sum(diffs) / n
    var_d = sum((x - mean_d) ** 2 for x in diffs) / (n - 1)
    if var_d <= 1e-18:
        deterministic = abs(mean_d) > 1e-15
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": math.inf if deterministic else 0.0,
            "significant_p05": deterministic,
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": t_stat,
        "significant_p05": abs(t_stat) > T_CRIT_DF11,
        "deterministic": False,
    }


def generate_data(rng: np.random.Generator, regime: str, k: int = 8, d: int = 4) -> np.ndarray:
    centers = rng.uniform(-12.0, 12.0, size=(k, d))
    # Enforce minimum separation between true cluster centers
    for i in range(k):
        while any(np.linalg.norm(centers[i] - centers[j]) < 5.5 for j in range(i)):
            centers[i] = rng.uniform(-12.0, 12.0, size=d)
    pts = [centers[i] + rng.normal(0.0, 0.75, size=(80, d)) for i in range(k)]
    X = np.vstack(pts)
    if regime == "outlier_contaminated":
        outliers = rng.uniform(-32.0, 32.0, size=(12, d))
        # Ensure outliers are far from all centers
        for idx in range(len(outliers)):
            while np.min(np.linalg.norm(centers - outliers[idx], axis=1)) < 14.0:
                outliers[idx] = rng.uniform(-35.0, 35.0, size=d)
        X = np.vstack([X, outliers])
    return X


def init_kmeans_pp(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = X.shape[0]
    centroids = np.empty((k, X.shape[1]))
    centroids[0] = X[rng.integers(0, n)]
    dist_sq = np.sum((X - centroids[0]) ** 2, axis=1)
    for c in range(1, k):
        total = float(np.sum(dist_sq))
        if total <= 1e-12:
            idx = int(rng.integers(0, n))
        else:
            probs = dist_sq / total
            idx = int(rng.choice(n, p=probs))
        centroids[c] = X[idx]
        new_d = np.sum((X - centroids[c]) ** 2, axis=1)
        dist_sq = np.minimum(dist_sq, new_d)
    return centroids


def init_forgy(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    idx = rng.choice(X.shape[0], size=k, replace=False)
    return X[idx].copy()


def init_farthest_first(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = X.shape[0]
    centroids = np.empty((k, X.shape[1]))
    centroids[0] = X[rng.integers(0, n)]
    dist_sq = np.sum((X - centroids[0]) ** 2, axis=1)
    for c in range(1, k):
        idx = int(np.argmax(dist_sq))
        centroids[c] = X[idx]
        new_d = np.sum((X - centroids[c]) ** 2, axis=1)
        dist_sq = np.minimum(dist_sq, new_d)
    return centroids


def init_uniform_range(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    lo = np.min(X, axis=0)
    hi = np.max(X, axis=0)
    return rng.uniform(lo, hi, size=(k, X.shape[1]))


def run_lloyd(X: np.ndarray, init_c: np.ndarray, rng: np.random.Generator, max_iter: int = 100) -> tuple[float, int]:
    centroids = init_c.copy()
    k = centroids.shape[0]
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        dists = np.sum((X[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
        labels = np.argmin(dists, axis=1)
        new_c = np.empty_like(centroids)
        for c in range(k):
            mask = labels == c
            if np.any(mask):
                new_c[c] = np.mean(X[mask], axis=0)
            else:
                new_c[c] = X[rng.integers(0, X.shape[0])]
        shift = float(np.sum((new_c - centroids) ** 2))
        centroids = new_c
        if shift < 1e-8:
            break
    final_dists = np.sum((X[:, None, :] - centroids[None, :, :]) ** 2, axis=2)
    sse = float(np.sum(np.min(final_dists, axis=1)))
    return sse, iters


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    inits = {
        "KMeans_PlusPlus": init_kmeans_pp,
        "Forgy_Random": init_forgy,
        "Farthest_First": init_farthest_first,
        "Uniform_Range": init_uniform_range,
    }
    regimes = ["clean_separated", "outlier_contaminated"]
    raw = {r: {m: [] for m in inits} for r in regimes}

    for seed in SEEDS:
        for r_idx, regime in enumerate(regimes):
            data_rng = np.random.default_rng(seed * 53 + r_idx)
            X = generate_data(data_rng, regime, k=8, d=4)
            # Average over 5 independent initializations per seed for stable per-seed expectation
            for m_idx, (name, fn) in enumerate(inits.items()):
                sses, iters_list = [], []
                for rep in range(5):
                    init_rng = np.random.default_rng(seed * 1000 + r_idx * 100 + m_idx * 10 + rep)
                    c0 = fn(X, 8, init_rng)
                    sse, iters = run_lloyd(X, c0, init_rng)
                    sses.append(sse)
                    iters_list.append(iters)
                raw[regime][name].append({
                    "seed": seed,
                    "sse": float(np.mean(sses)),
                    "iters": float(np.mean(iters_list)),
                })

    summary = {}
    for regime in regimes:
        summary[regime] = {}
        for name in inits:
            rows = raw[regime][name]
            summary[regime][name] = {
                "sse_mean": float(np.mean([x["sse"] for x in rows])),
                "sse_sd": float(np.std([x["sse"] for x in rows], ddof=1)),
                "iters_mean": float(np.mean([x["iters"] for x in rows])),
                "iters_sd": float(np.std([x["iters"] for x in rows], ddof=1)),
            }

    tests = {
        "H1_kpp_lower_sse_than_forgy_clean": paired_t_df11([
            raw["clean_separated"]["Forgy_Random"][i]["sse"] - raw["clean_separated"]["KMeans_PlusPlus"][i]["sse"]
            for i in range(len(SEEDS))
        ]),
        "H2_kpp_lower_sse_than_uniform_clean": paired_t_df11([
            raw["clean_separated"]["Uniform_Range"][i]["sse"] - raw["clean_separated"]["KMeans_PlusPlus"][i]["sse"]
            for i in range(len(SEEDS))
        ]),
        "H3_kpp_lower_sse_than_farthest_outlier": paired_t_df11([
            raw["outlier_contaminated"]["Farthest_First"][i]["sse"] - raw["outlier_contaminated"]["KMeans_PlusPlus"][i]["sse"]
            for i in range(len(SEEDS))
        ]),
        "H4_kpp_fewer_iters_than_forgy_clean": paired_t_df11([
            raw["clean_separated"]["Forgy_Random"][i]["iters"] - raw["clean_separated"]["KMeans_PlusPlus"][i]["iters"]
            for i in range(len(SEEDS))
        ]),
        "H5_kpp_vs_farthest_clean": paired_t_df11([
            raw["clean_separated"]["Farthest_First"][i]["sse"] - raw["clean_separated"]["KMeans_PlusPlus"][i]["sse"]
            for i in range(len(SEEDS))
        ]),
    }

    h1 = tests["H1_kpp_lower_sse_than_forgy_clean"]["significant_p05"] and tests["H1_kpp_lower_sse_than_forgy_clean"]["mean_diff"] > 0
    h2 = tests["H2_kpp_lower_sse_than_uniform_clean"]["significant_p05"] and tests["H2_kpp_lower_sse_than_uniform_clean"]["mean_diff"] > 0
    h3 = tests["H3_kpp_lower_sse_than_farthest_outlier"]["significant_p05"] and tests["H3_kpp_lower_sse_than_farthest_outlier"]["mean_diff"] > 0
    h4 = tests["H4_kpp_fewer_iters_than_forgy_clean"]["significant_p05"] and tests["H4_kpp_fewer_iters_than_forgy_clean"]["mean_diff"] > 0
    farthest_beats_kpp_clean = tests["H5_kpp_vs_farthest_clean"]["significant_p05"] and tests["H5_kpp_vs_farthest_clean"]["mean_diff"] < 0

    if h1 and h2 and h3 and h4 and not farthest_beats_kpp_clean:
        verdict = "成立"
    elif h1 and h2 and h3:
        # k-means++ beats Forgy/Uniform and resists outliers vs Farthest-First,
        # but Farthest-First achieves lower SSE on clean well-separated clusters
        verdict = "有条件成立"
    elif h1 or h2:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "P15_kmeans_pp_vs_forgy_farthest_uniform_init",
        "seeds": SEEDS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    names = list(inits.keys())
    labels = ["k-means++", "Forgy\nRandom", "Farthest\nFirst", "Uniform\nRange"]
    x = np.arange(len(names))
    w = 0.36

    # Panel 1: Final SSE
    s_clean = [summary["clean_separated"][n]["sse_mean"] for n in names]
    e_clean = [summary["clean_separated"][n]["sse_sd"] for n in names]
    s_out = [summary["outlier_contaminated"][n]["sse_mean"] for n in names]
    e_out = [summary["outlier_contaminated"][n]["sse_sd"] for n in names]
    axes[0].bar(x - w / 2, s_clean, w, yerr=e_clean, capsize=3, label="Clean Separated (K=8)", color="#2563eb", alpha=0.9)
    axes[0].bar(x + w / 2, s_out, w, yerr=e_out, capsize=3, label="Outlier Contaminated (+12)", color="#ef4444", alpha=0.9)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=9)
    axes[0].set_ylabel("Final SSE (lower is better)")
    axes[0].set_title("Within-Cluster SSE by Seeding Method")
    axes[0].legend(frameon=False, fontsize=8.5)
    axes[0].grid(axis="y", linestyle="--", alpha=0.35)

    # Panel 2: Lloyd Iterations
    i_clean = [summary["clean_separated"][n]["iters_mean"] for n in names]
    ie_clean = [summary["clean_separated"][n]["iters_sd"] for n in names]
    i_out = [summary["outlier_contaminated"][n]["iters_mean"] for n in names]
    ie_out = [summary["outlier_contaminated"][n]["iters_sd"] for n in names]
    axes[1].bar(x - w / 2, i_clean, w, yerr=ie_clean, capsize=3, label="Clean Separated (K=8)", color="#10b981", alpha=0.9)
    axes[1].bar(x + w / 2, i_out, w, yerr=ie_out, capsize=3, label="Outlier Contaminated (+12)", color="#f59e0b", alpha=0.9)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels, fontsize=9)
    axes[1].set_ylabel("Lloyd Iterations to Converge")
    axes[1].set_title("Convergence Speed (12-seed mean ± SD)")
    axes[1].legend(frameon=False, fontsize=8.5)
    axes[1].grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle(f"P15 k-means Seeding Benchmark (12 Seeds, df=11) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)

    print(f"P15 DONE: verdict={verdict} | H1_t={tests['H1_kpp_lower_sse_than_forgy_clean']['t_stat']:.2f} H2_t={tests['H2_kpp_lower_sse_than_uniform_clean']['t_stat']:.2f} H3_t={tests['H3_kpp_lower_sse_than_farthest_outlier']['t_stat']:.2f} H4_t={tests['H4_kpp_fewer_iters_than_forgy_clean']['t_stat']:.2f}")


if __name__ == "__main__":
    main()
