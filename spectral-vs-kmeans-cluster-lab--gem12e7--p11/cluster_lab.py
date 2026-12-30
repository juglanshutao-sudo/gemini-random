#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Non-Convex vs Density-Heterogeneous Clustering — K-Means++ vs Spectral (Normalized Laplacian) vs DBSCAN.

Preregistered Hypotheses:
- H1 (Non-Convex Geometry — Concentric Rings & Two-Moons): Across 12 seeds (N=360), Normalized Spectral
  Clustering (k-NN affinity) and DBSCAN achieve Adjusted Rand Index (ARI) >= 0.90 on concentric rings
  and two-moons, outperforming K-Means++ by >= +0.50 ARI.
- H2 (Density-Heterogeneous Gaussian Blobs): On 3 Gaussian clusters with 5x spread disparity
  (sigma in {0.20, 0.50, 1.00}), K-Means++ beats fixed-epsilon DBSCAN by >= +0.20 ARI while running
  >= 5x faster than O(N^3) Spectral eigendecomposition.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def adjusted_rand_index(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    _, t_idx = np.unique(y_true, return_inverse=True)
    _, p_idx = np.unique(y_pred, return_inverse=True)
    nt, np_ = t_idx.max() + 1, p_idx.max() + 1
    cont = np.zeros((nt, np_), dtype=np.int64)
    np.add.at(cont, (t_idx, p_idx), 1)
    comb2 = lambda x: x * (x - 1) // 2
    sum_comb = float(comb2(cont).sum())
    sum_a = float(comb2(cont.sum(axis=1)).sum())
    sum_b = float(comb2(cont.sum(axis=0)).sum())
    n = len(y_true)
    tot = float(comb2(n))
    if tot == 0:
        return 1.0
    exp = (sum_a * sum_b) / tot
    max_idx = 0.5 * (sum_a + sum_b)
    if max_idx == exp:
        return 0.0
    return float((sum_comb - exp) / (max_idx - exp))


def kmeans_pp(X: np.ndarray, k: int, rng: np.random.Generator, n_init: int = 5, max_iter: int = 50) -> np.ndarray:
    n = len(X)
    best_labels = np.zeros(n, dtype=int)
    best_inertia = float("inf")
    for _ in range(n_init):
        centers = np.empty((k, X.shape[1]), dtype=float)
        centers[0] = X[rng.integers(n)]
        for c in range(1, k):
            d2 = np.min(np.sum((X[:, None, :] - centers[None, :c, :]) ** 2, axis=2), axis=1)
            probs = d2 / max(1e-12, d2.sum())
            centers[c] = X[rng.choice(n, p=probs)]
        for _ in range(max_iter):
            dists = np.sum((X[:, None, :] - centers[None, :, :]) ** 2, axis=2)
            labels = np.argmin(dists, axis=1)
            new_centers = np.array([X[labels == j].mean(axis=0) if np.any(labels == j) else centers[j] for j in range(k)])
            if np.allclose(new_centers, centers, atol=1e-6):
                break
            centers = new_centers
        inertia = float(np.sum((X - centers[labels]) ** 2))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels
    return best_labels


def spectral_clustering(X: np.ndarray, k: int, n_neighbors: int, rng: np.random.Generator) -> np.ndarray:
    d2 = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
    n = len(X)
    W = np.zeros((n, n), dtype=float)
    nn = np.argpartition(d2, n_neighbors + 1, axis=1)[:, : n_neighbors + 1]
    for i in range(n):
        for j in nn[i]:
            if i != j:
                W[i, j] = 1.0
    W = np.maximum(W, W.T)
    deg = W.sum(axis=1)
    inv_sqrt = np.where(deg > 0, 1.0 / np.sqrt(np.maximum(deg, 1e-12)), 0.0)
    L_sym = np.eye(n) - (inv_sqrt[:, None] * W * inv_sqrt[None, :])
    _, eigvecs = np.linalg.eigh(L_sym)
    U = eigvecs[:, :k]
    norms = np.linalg.norm(U, axis=1, keepdims=True)
    U = U / np.maximum(norms, 1e-12)
    return kmeans_pp(U, k, rng, n_init=5)


def dbscan(X: np.ndarray, eps: float, min_samples: int = 5) -> np.ndarray:
    d2 = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
    adj = [np.flatnonzero(d2[i] <= eps * eps) for i in range(len(X))]
    labels = np.full(len(X), -1, dtype=int)
    cid = 0
    for i in range(len(X)):
        if labels[i] != -1 or len(adj[i]) < min_samples:
            continue
        labels[i] = cid
        stack = list(adj[i])
        while stack:
            q = stack.pop()
            if labels[q] == -1:
                labels[q] = cid
                if len(adj[q]) >= min_samples:
                    stack.extend(adj[q])
        cid += 1
    return labels


def estimate_kdist_eps(X: np.ndarray, min_samples: int = 6, quantile: float = 0.85) -> float:
    """Label-free k-distance heuristic (Ester et al. 1996): quantile of k-th nearest-neighbor distances."""
    d = np.sqrt(np.maximum(0.0, np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)))
    kth = np.partition(d, min_samples, axis=1)[:, min_samples]
    return float(np.quantile(kth, quantile))


def make_concentric(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    half = n // 2
    t1 = rng.uniform(0, 2 * np.pi, half)
    t2 = rng.uniform(0, 2 * np.pi, n - half)
    r1 = 1.0 + rng.normal(0, 0.07, half)
    r2 = 2.6 + rng.normal(0, 0.07, n - half)
    X1 = np.column_stack([r1 * np.cos(t1), r1 * np.sin(t1)])
    X2 = np.column_stack([r2 * np.cos(t2), r2 * np.sin(t2)])
    return np.vstack([X1, X2]), np.array([0] * half + [1] * (n - half))


def make_moons(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    half = n // 2
    t1 = rng.uniform(0, np.pi, half)
    t2 = rng.uniform(0, np.pi, n - half)
    X1 = np.column_stack([np.cos(t1), np.sin(t1)]) + rng.normal(0, 0.07, (half, 2))
    X2 = np.column_stack([1.0 - np.cos(t2), 0.35 - np.sin(t2)]) + rng.normal(0, 0.07, (n - half, 2))
    return np.vstack([X1, X2]), np.array([0] * half + [1] * (n - half))


def make_hetero_blobs(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    m = n // 3
    X1 = rng.normal([0.0, 0.0], 0.20, (m, 2))
    X2 = rng.normal([2.2, 0.0], 0.50, (m, 2))
    X3 = rng.normal([6.5, 0.0], 1.00, (n - 2 * m, 2))
    return np.vstack([X1, X2, X3]), np.array([0] * m + [1] * m + [2] * (n - 2 * m))


def run_experiment(n_seeds: int = 12) -> dict:
    n = 360
    datasets = ["concentric_rings", "two_moons", "hetero_blobs"]
    methods = ["KMeans_PP", "Spectral_kNN", "DBSCAN", "DBSCAN_AutoEps"]
    raw_ari = {ds: {m: [] for m in methods} for ds in datasets}
    raw_ms = {ds: {m: [] for m in methods} for ds in datasets}
    raw_noise = {ds: {m: [] for m in ["DBSCAN", "DBSCAN_AutoEps"]} for ds in datasets}

    for seed in range(n_seeds):
        # Independent RNG streams per (seed, dataset, method) to avoid cross-method RNG coupling
        specs = [
            ("concentric_rings", *make_concentric(n, np.random.default_rng(121100 + seed * 10 + 1)), 2, 10, 0.45),
            ("two_moons", *make_moons(n, np.random.default_rng(121100 + seed * 10 + 2)), 2, 10, 0.24),
            ("hetero_blobs", *make_hetero_blobs(n, np.random.default_rng(121100 + seed * 10 + 3)), 3, 12, 0.42),
        ]
        for ds_idx, (ds, X, y, k, nn, eps) in enumerate(specs):
            rng_km = np.random.default_rng(221100 + seed * 100 + ds_idx * 10 + 1)
            rng_sp = np.random.default_rng(221100 + seed * 100 + ds_idx * 10 + 2)

            t0 = time.perf_counter()
            yp = kmeans_pp(X, k, rng_km)
            raw_ms[ds]["KMeans_PP"].append((time.perf_counter() - t0) * 1000.0)
            raw_ari[ds]["KMeans_PP"].append(adjusted_rand_index(y, yp))

            t0 = time.perf_counter()
            yp = spectral_clustering(X, k, nn, rng_sp)
            raw_ms[ds]["Spectral_kNN"].append((time.perf_counter() - t0) * 1000.0)
            raw_ari[ds]["Spectral_kNN"].append(adjusted_rand_index(y, yp))

            t0 = time.perf_counter()
            yp = dbscan(X, eps=eps, min_samples=6)
            raw_ms[ds]["DBSCAN"].append((time.perf_counter() - t0) * 1000.0)
            raw_ari[ds]["DBSCAN"].append(adjusted_rand_index(y, yp))
            raw_noise[ds]["DBSCAN"].append(float(np.mean(yp == -1) * 100.0))

            t0 = time.perf_counter()
            auto_eps = estimate_kdist_eps(X, min_samples=6, quantile=0.85)
            yp = dbscan(X, eps=auto_eps, min_samples=6)
            raw_ms[ds]["DBSCAN_AutoEps"].append((time.perf_counter() - t0) * 1000.0)
            raw_ari[ds]["DBSCAN_AutoEps"].append(adjusted_rand_index(y, yp))
            raw_noise[ds]["DBSCAN_AutoEps"].append(float(np.mean(yp == -1) * 100.0))

    summary: dict = {"config": {"n_seeds": n_seeds, "N": n, "datasets": datasets}, "datasets": {}}
    for ds in datasets:
        summary["datasets"][ds] = {}
        for m in methods:
            entry = {
                "mean_ari": round(float(np.mean(raw_ari[ds][m])), 4),
                "std_ari": round(float(np.std(raw_ari[ds][m], ddof=1)), 4),
                "mean_ms": round(float(np.mean(raw_ms[ds][m])), 2),
            }
            if m in raw_noise[ds]:
                entry["mean_noise_rate_pct"] = round(float(np.mean(raw_noise[ds][m])), 2)
            summary["datasets"][ds][m] = entry

    km_nc = 0.5 * (summary["datasets"]["concentric_rings"]["KMeans_PP"]["mean_ari"] + summary["datasets"]["two_moons"]["KMeans_PP"]["mean_ari"])
    sp_nc = 0.5 * (summary["datasets"]["concentric_rings"]["Spectral_kNN"]["mean_ari"] + summary["datasets"]["two_moons"]["Spectral_kNN"]["mean_ari"])
    db_nc = 0.5 * (summary["datasets"]["concentric_rings"]["DBSCAN"]["mean_ari"] + summary["datasets"]["two_moons"]["DBSCAN"]["mean_ari"])
    km_hb = summary["datasets"]["hetero_blobs"]["KMeans_PP"]["mean_ari"]
    db_hb = summary["datasets"]["hetero_blobs"]["DBSCAN"]["mean_ari"]
    km_ms = summary["datasets"]["hetero_blobs"]["KMeans_PP"]["mean_ms"]
    sp_ms = summary["datasets"]["hetero_blobs"]["Spectral_kNN"]["mean_ms"]

    summary["derived"] = {
        "h1_spectral_min_nonconvex_ari": min(summary["datasets"]["concentric_rings"]["Spectral_kNN"]["mean_ari"], summary["datasets"]["two_moons"]["Spectral_kNN"]["mean_ari"]),
        "h1_dbscan_min_nonconvex_ari": min(summary["datasets"]["concentric_rings"]["DBSCAN"]["mean_ari"], summary["datasets"]["two_moons"]["DBSCAN"]["mean_ari"]),
        "h1_spectral_minus_kmeans_nonconvex_ari": round(sp_nc - km_nc, 4),
        "h1_dbscan_minus_kmeans_nonconvex_ari": round(db_nc - km_nc, 4),
        "h2_kmeans_minus_dbscan_hetero_ari": round(km_hb - db_hb, 4),
        "h2_spectral_over_kmeans_ms_ratio": round(sp_ms / max(1e-6, km_ms), 2),
        "diag_dbscan_auto_eps_min_nonconvex_ari": min(summary["datasets"]["concentric_rings"]["DBSCAN_AutoEps"]["mean_ari"], summary["datasets"]["two_moons"]["DBSCAN_AutoEps"]["mean_ari"]),
        "diag_dbscan_auto_eps_hetero_ari": summary["datasets"]["hetero_blobs"]["DBSCAN_AutoEps"]["mean_ari"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    datasets = ["concentric_rings", "two_moons", "hetero_blobs"]
    ds_labels = ["Concentric Rings\n(Non-Convex)", "Two Moons\n(Non-Convex)", "Heterogeneous Blobs\n(5x Density Ratio)"]
    methods = [
        ("KMeans_PP", "#dc2626", "K-Means++"),
        ("Spectral_kNN", "#2563eb", "Spectral (k-NN)"),
        ("DBSCAN", "#16a34a", "DBSCAN (fixed ε)"),
        ("DBSCAN_AutoEps", "#9333ea", "DBSCAN (auto k-dist ε)"),
    ]
    x = np.arange(len(datasets))
    w = 0.20
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=140)
    for idx, (m, col, lbl) in enumerate(methods):
        ys = [summary["datasets"][ds][m]["mean_ari"] for ds in datasets]
        es = [summary["datasets"][ds][m]["std_ari"] for ds in datasets]
        ax1.bar(x + (idx - 1.5) * w, ys, w, yerr=es, capsize=2.5, color=col, label=lbl)
        tms = [summary["datasets"][ds][m]["mean_ms"] for ds in datasets]
        ax2.bar(x + (idx - 1.5) * w, tms, w, color=col, label=lbl)
    ax1.set_xticks(x)
    ax1.set_xticklabels(ds_labels, fontsize=8.8)
    ax1.set_ylabel("Adjusted Rand Index (ARI)")
    ax1.set_ylim(-0.05, 1.18)
    ax1.set_title("Clustering Accuracy Across Geometries", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=7.8, loc="lower right")

    ax2.set_xticks(x)
    ax2.set_xticklabels(ds_labels, fontsize=8.8)
    ax2.set_yscale("log")
    ax2.set_ylabel("Mean Runtime per Dataset (ms) [log]")
    ax2.set_title("Computational Cost (N=360)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", which="both", alpha=0.25)
    ax2.legend(fontsize=7.8)

    fig.suptitle("K-Means++ vs Spectral Clustering vs DBSCAN (Fixed & Auto-ε, 12 Seeds)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(0)
    X, y = make_concentric(180, rng)
    ari_sp = adjusted_rand_index(y, spectral_clustering(X, 2, 10, np.random.default_rng(1)))
    ari_km = adjusted_rand_index(y, kmeans_pp(X, 2, np.random.default_rng(2)))
    auto_eps = estimate_kdist_eps(X, min_samples=6)
    assert ari_sp > 0.90 and ari_km < 0.25 and auto_eps > 0.0
    print(f"cluster_lab self-test: PASS (concentric rings ARI: Spectral={ari_sp:.3f} vs KMeans++={ari_km:.3f}, auto_eps={auto_eps:.3f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
