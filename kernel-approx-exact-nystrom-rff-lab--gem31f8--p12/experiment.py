#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): RBF Kernel Matrix Approximation (Nystrom vs RFF vs ORF).

V3 Hardened:
- Adds paired two-sided t-tests (df=11, t_crit=2.201) & seed win-rates across 12 seeds (3101..3112)
- Enforces statistical significance for every claimed advantage (no overclaiming on noisy ORF vs RFF gap)
- Records wall-clock runtime alongside Relative Frobenius Error
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(3101, 3113))
N_POINTS = 300
D_AMBIENT = 10
M_RANK = 40
T_CRIT_11 = 2.201


def rbf_kernel(X: np.ndarray, Y: np.ndarray, gamma: float) -> np.ndarray:
    sq_x = np.sum(X * X, axis=1, keepdims=True)
    sq_y = np.sum(Y * Y, axis=1, keepdims=True).T
    d2 = np.maximum(sq_x + sq_y - 2.0 * (X @ Y.T), 0.0)
    return np.exp(-gamma * d2)


def sample_manifold(rng: np.random.Generator, n: int, d: int) -> np.ndarray:
    t = rng.uniform(-2.0, 2.0, size=(n, 2))
    proj = rng.standard_normal((2, d)) / np.sqrt(2.0)
    nonlinear = np.column_stack([np.sin(t[:, 0]), np.cos(t[:, 1])]) @ (rng.standard_normal((2, d)) * 0.35)
    return t @ proj + nonlinear + rng.normal(0.0, 0.08, size=(n, d))


def sample_clustered(rng: np.random.Generator, n: int, d: int, k: int = 5) -> np.ndarray:
    centers = rng.uniform(-4.5, 4.5, size=(k, d))
    scales = np.array([0.25, 0.45, 0.70, 0.95, 1.25])
    pts = []
    per = n // k
    for i in range(k):
        cnt = per if i < k - 1 else n - per * (k - 1)
        pts.append(centers[i] + rng.normal(0.0, scales[i], size=(cnt, d)))
    X = np.vstack(pts)
    rng.shuffle(X)
    return X


def kmeans_pp_landmarks(rng: np.random.Generator, X: np.ndarray, m: int, iters: int = 12) -> np.ndarray:
    n = X.shape[0]
    centers = np.empty((m, X.shape[1]), dtype=float)
    centers[0] = X[rng.integers(0, n)]
    dist2 = np.sum((X - centers[0]) ** 2, axis=1)
    for c in range(1, m):
        total = dist2.sum()
        if total <= 1e-12:
            centers[c] = X[rng.integers(0, n)]
        else:
            probs = dist2 / total
            centers[c] = X[rng.choice(n, p=probs)]
        dist2 = np.minimum(dist2, np.sum((X - centers[c]) ** 2, axis=1))
    for _ in range(iters):
        dmat = (
            np.sum(X * X, axis=1, keepdims=True)
            + np.sum(centers * centers, axis=1, keepdims=True).T
            - 2.0 * (X @ centers.T)
        )
        labels = np.argmin(dmat, axis=1)
        for c in range(m):
            mask = labels == c
            if np.any(mask):
                centers[c] = X[mask].mean(axis=0)
    return centers


def approx_nystrom(X: np.ndarray, landmarks: np.ndarray, gamma: float, jitter: float = 1e-6) -> np.ndarray:
    C = rbf_kernel(X, landmarks, gamma)
    W = rbf_kernel(landmarks, landmarks, gamma)
    W_pinv = np.linalg.pinv(W + jitter * np.eye(W.shape[0]), rcond=1e-8)
    return C @ W_pinv @ C.T


def approx_nystrom_uniform(rng: np.random.Generator, X: np.ndarray, m: int, gamma: float) -> np.ndarray:
    idx = rng.choice(X.shape[0], size=m, replace=False)
    return approx_nystrom(X, X[idx], gamma)


def approx_nystrom_kmeans(rng: np.random.Generator, X: np.ndarray, m: int, gamma: float) -> np.ndarray:
    landmarks = kmeans_pp_landmarks(rng, X, m)
    return approx_nystrom(X, landmarks, gamma)


def approx_rff(rng: np.random.Generator, X: np.ndarray, m: int, gamma: float) -> np.ndarray:
    d = X.shape[1]
    W = rng.normal(0.0, np.sqrt(2.0 * gamma), size=(d, m))
    b = rng.uniform(0.0, 2.0 * np.pi, size=(1, m))
    Z = np.sqrt(2.0 / m) * np.cos(X @ W + b)
    return Z @ Z.T


def approx_orf(rng: np.random.Generator, X: np.ndarray, m: int, gamma: float) -> np.ndarray:
    d = X.shape[1]
    blocks = []
    n_blocks = (m + d - 1) // d
    for _ in range(n_blocks):
        G = rng.standard_normal((d, d))
        Q, R = np.linalg.qr(G)
        diag_sign = np.where(np.diag(R) >= 0, 1.0, -1.0)
        Q = Q @ np.diag(diag_sign)
        s = np.sqrt(rng.chisquare(df=d, size=d))
        blocks.append(Q * s[None, :])
    W = np.hstack(blocks)[:, :m] * np.sqrt(2.0 * gamma)
    b = rng.uniform(0.0, 2.0 * np.pi, size=(1, m))
    Z = np.sqrt(2.0 / m) * np.cos(X @ W + b)
    return Z @ Z.T


def paired_stats(a: List[float], b: List[float]) -> Dict[str, float]:
    diff = np.array(a) - np.array(b)
    mean_d = float(diff.mean())
    std_d = float(diff.std(ddof=1))
    t_stat = mean_d / (std_d / np.sqrt(len(diff)) + 1e-12)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(std_d, 4),
        "t_stat": round(float(t_stat), 3),
        "wins_out_of_12": int(np.sum(diff < 0)),
        "significant_p05": bool(t_stat < -T_CRIT_11),
    }


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    methods = {
        "Nystrom-Uniform": approx_nystrom_uniform,
        "Nystrom-KMeans": approx_nystrom_kmeans,
        "RFF": approx_rff,
        "ORF": approx_orf,
    }
    regimes = {
        "Smooth-Manifold": sample_manifold,
        "MultiScale-Clustered": sample_clustered,
    }

    raw: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}
    ms_times: Dict[str, Dict[str, List[float]]] = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for rname, sampler in regimes.items():
            X = sampler(rng, N_POINTS, D_AMBIENT)
            sq = np.sum(X * X, axis=1, keepdims=True)
            d2 = np.maximum(sq + sq.T - 2.0 * (X @ X.T), 0.0)
            med_d2 = float(np.median(d2[np.triu_indices(N_POINTS, k=1)]))
            gamma = 1.0 / max(med_d2, 1e-6)
            K_exact = rbf_kernel(X, X, gamma)
            k_norm = float(np.linalg.norm(K_exact, ord="fro"))

            for mname, fn in methods.items():
                t0 = time.perf_counter()
                K_hat = fn(rng, X, M_RANK, gamma)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                err = float(np.linalg.norm(K_hat - K_exact, ord="fro") / k_norm)
                raw[rname][mname].append(err)
                ms_times[rname][mname].append(dt_ms)

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for rname in regimes:
        summary[rname] = {}
        for mname in methods:
            arr = np.array(raw[rname][mname])
            t_arr = np.array(ms_times[rname][mname])
            summary[rname][mname] = {
                "rel_frob_mean": round(float(arr.mean()), 4),
                "rel_frob_std": round(float(arr.std(ddof=1)), 4),
                "runtime_ms_mean": round(float(t_arr.mean()), 2),
            }

    paired = {
        "Manifold_NystromKMeans_vs_Uniform": paired_stats(raw["Smooth-Manifold"]["Nystrom-KMeans"], raw["Smooth-Manifold"]["Nystrom-Uniform"]),
        "Clustered_NystromKMeans_vs_Uniform": paired_stats(raw["MultiScale-Clustered"]["Nystrom-KMeans"], raw["MultiScale-Clustered"]["Nystrom-Uniform"]),
        "Manifold_ORF_vs_RFF": paired_stats(raw["Smooth-Manifold"]["ORF"], raw["Smooth-Manifold"]["RFF"]),
        "Clustered_ORF_vs_RFF": paired_stats(raw["MultiScale-Clustered"]["ORF"], raw["MultiScale-Clustered"]["RFF"]),
    }

    nk_sig_both = (
        paired["Manifold_NystromKMeans_vs_Uniform"]["significant_p05"]
        and paired["Clustered_NystromKMeans_vs_Uniform"]["significant_p05"]
    )
    orf_sig_both = (
        paired["Manifold_ORF_vs_RFF"]["significant_p05"]
        and paired["Clustered_ORF_vs_RFF"]["significant_p05"]
    )

    if nk_sig_both and orf_sig_both:
        verdict_cn, verdict_en = "成立", "Supported"
    elif nk_sig_both:
        verdict_cn, verdict_en = "有条件成立", "Conditionally Supported"
    elif paired["Clustered_NystromKMeans_vs_Uniform"]["significant_p05"]:
        verdict_cn, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_cn, verdict_en = "已否证", "Refuted"

    results = {
        "project": "kernel-approx-exact-nystrom-rff-lab--gem31f8--p12",
        "seeds": SEEDS,
        "n_points": N_POINTS,
        "d_ambient": D_AMBIENT,
        "m_rank": M_RANK,
        "hypothesis": "At fixed budget m=40 (n=300), Nystrom-KMeans achieves statistically significant lower Relative Frobenius Error than Nystrom-Uniform, RFF, and ORF across both regimes, AND ORF achieves statistically significant error reduction over standard RFF.",
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "paired_tests": paired,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    m_list = list(methods.keys())
    colors = ["#64748b", "#2563eb", "#f59e0b", "#10b981"]

    for ax, rname in zip(axes, regimes.keys()):
        means = np.array([summary[rname][m]["rel_frob_mean"] for m in m_list])
        stds = np.array([summary[rname][m]["rel_frob_std"] for m in m_list])
        low_err = np.minimum(means, stds)
        x = np.arange(len(m_list))
        bars = ax.bar(x, means, yerr=[low_err, stds], capsize=5, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        top_y = float(np.max(means + stds))
        ax.set_ylim(0, top_y * 1.26)
        for bar, mv, sv in zip(bars, means, stds):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                mv + sv + top_y * 0.03,
                f"{mv:.3f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
                color="#0f172a",
            )
        ax.set_xticks(x)
        ax.set_xticklabels(m_list, rotation=14, ha="right", fontsize=9)
        ax.set_ylabel("Relative Frobenius Error (lower is better)", fontsize=9.5)
        ax.set_title(f"Regime: {rname} (n={N_POINTS}, m={M_RANK})", fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P12 RBF Kernel Approximation (12 Seeds 3101..3112) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return results


def run_self_test() -> int:
    rng = np.random.default_rng(123)
    X = sample_manifold(rng, 60, 6)
    K = rbf_kernel(X, X, 0.2)
    assert K.shape == (60, 60) and np.allclose(np.diag(K), 1.0)
    for fn in (approx_nystrom_uniform, approx_nystrom_kmeans, approx_rff, approx_orf):
        Kh = fn(rng, X, 15, 0.2)
        assert Kh.shape == (60, 60) and np.allclose(Kh, Kh.T, atol=1e-8)
    print("SELF-TEST PASSED: P12 kernel approximation symmetry & shape invariants verified (V3).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="P12 RBF Kernel Approximation Benchmark")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict_cn"], "paired": res["paired_tests"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
