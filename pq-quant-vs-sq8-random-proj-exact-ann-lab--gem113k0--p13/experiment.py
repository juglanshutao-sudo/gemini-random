#!/usr/bin/env python3
"""Exploratory R&D: Product Quantization (PQ 64x payload compression) vs SQ8 (4x), Random Projection (8x),
and Exact L2 Search across 3 vector distributions (12 seeds, paired t-tests)."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(11301, 11313))
N_DB = 1200
N_Q = 60
DIM = 64
K_NN = 10
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def kmeans_block(X: np.ndarray, k: int, rng: np.random.Generator, iters: int = 12) -> tuple[np.ndarray, np.ndarray]:
    if k < 1 or k > X.shape[0]:
        raise ValueError(f"k={k} must be in [1, {X.shape[0]}]")
    idx = rng.choice(X.shape[0], size=k, replace=False)
    C = X[idx].copy()
    for _ in range(iters):
        d2 = np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2)
        labels = np.argmin(d2, axis=1)
        for j in range(k):
            pts = X[labels == j]
            if len(pts) > 0:
                C[j] = pts.mean(axis=0)
    d2 = np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2)
    return C, np.argmin(d2, axis=1)

def recall_at_k(true_nn: np.ndarray, pred_nn: np.ndarray) -> float:
    hits = 0
    for t, p in zip(true_nn, pred_nn):
        hits += len(set(t.tolist()) & set(p.tolist()))
    return hits / (true_nn.shape[0] * true_nn.shape[1])

def gen_vectors(regime: str, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    if regime == "clustered_gaussian":
        centers = rng.normal(0, 2.2, size=(12, DIM))
        c_db = rng.integers(0, 12, size=N_DB)
        c_q = rng.integers(0, 12, size=N_Q)
        X = centers[c_db] + rng.normal(0, 0.55, size=(N_DB, DIM))
        Q = centers[c_q] + rng.normal(0, 0.55, size=(N_Q, DIM))
    elif regime == "correlated_subspace":
        X_parts, Q_parts = [], []
        for _ in range(8):
            A = rng.normal(0, 1.0, size=(3, 8))
            X_parts.append(rng.normal(0, 1.0, size=(N_DB, 3)) @ A + rng.normal(0, 0.15, size=(N_DB, 8)))
            Q_parts.append(rng.normal(0, 1.0, size=(N_Q, 3)) @ A + rng.normal(0, 0.15, size=(N_Q, 8)))
        X = np.hstack(X_parts)
        Q = np.hstack(Q_parts)
    else:  # isotropic_uniform
        X = rng.uniform(-1.0, 1.0, size=(N_DB, DIM))
        Q = rng.uniform(-1.0, 1.0, size=(N_Q, DIM))
    return X.astype(np.float32), Q.astype(np.float32)

def eval_seed(regime: str, r_idx: int, seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed + r_idx * 1000)
    X, Q = gen_vectors(regime, rng)

    d_exact = np.sum((Q[:, None, :] - X[None, :, :]) ** 2, axis=2)
    true_nn = np.argsort(d_exact, axis=1)[:, :K_NN]

    # 1. PQ (M=8 subspaces of 8D, K=16 centroids -> 4 bytes/vec payload + 4096 B shared codebook)
    M, ds, Kc = 8, DIM // 8, 16
    dist_pq = np.zeros((N_Q, N_DB), dtype=np.float32)
    for m in range(M):
        s, e = m * ds, (m + 1) * ds
        C, codes = kmeans_block(X[:, s:e], Kc, rng, iters=10)
        lut = np.sum((Q[:, None, s:e] - C[None, :, :]) ** 2, axis=2)
        dist_pq += lut[:, codes]
    pq_nn = np.argsort(dist_pq, axis=1)[:, :K_NN]

    # 2. SQ8 (per-dim min-max uint8 -> 64 bytes/vec = 4x compression)
    mn = X.min(axis=0)
    mx = X.max(axis=0)
    scale = np.where(mx > mn, mx - mn, 1.0)
    Xq_u8 = np.clip(np.round((X - mn) / scale * 255.0), 0, 255).astype(np.uint8)
    X_rec = mn + (Xq_u8.astype(np.float32) / 255.0) * scale
    d_sq8 = np.sum((Q[:, None, :] - X_rec[None, :, :]) ** 2, axis=2)
    sq8_nn = np.argsort(d_sq8, axis=1)[:, :K_NN]

    # 3. Random Projection (JL d'=8 float32 -> 32 bytes/vec = 8x compression)
    R = rng.normal(0, 1.0 / math.sqrt(8), size=(DIM, 8)).astype(np.float32)
    Xp, Qp = X @ R, Q @ R
    d_rp = np.sum((Qp[:, None, :] - Xp[None, :, :]) ** 2, axis=2)
    rp_nn = np.argsort(d_rp, axis=1)[:, :K_NN]

    return {
        "PQ-64x": recall_at_k(true_nn, pq_nn),
        "SQ8-4x": recall_at_k(true_nn, sq8_nn),
        "RandProj-8x": recall_at_k(true_nn, rp_nn),
        "Exact-L2": 1.0,
    }

def paired_t(a: list[float], b: list[float]) -> tuple[float, float, bool]:
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-12 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(d))
    return mean_d, t_stat, abs(t_stat) > T_CRIT_11

def main() -> None:
    regimes = ["clustered_gaussian", "correlated_subspace", "isotropic_uniform"]
    methods = ["PQ-64x", "SQ8-4x", "RandProj-8x", "Exact-L2"]
    raw = {r: {m: [] for m in methods} for r in regimes}
    for r_idx, r in enumerate(regimes):
        for seed in SEEDS:
            res = eval_seed(r, r_idx, seed)
            for m in methods:
                raw[r][m].append(res[m])

    summary = {}
    pq_beats_rp = {}
    for r in regimes:
        means = {m: float(np.mean(raw[r][m])) for m in methods}
        stds = {m: float(np.std(raw[r][m], ddof=1)) for m in methods}
        tests = {}
        for base in ("RandProj-8x", "SQ8-4x"):
            md, ts, sig = paired_t(raw[r]["PQ-64x"], raw[r][base])
            tests[f"PQ_vs_{base}"] = {"mean_diff_recall": round(md, 4), "t_stat": round(ts, 2), "significant": sig, "pq_better": bool(md > 0 and sig)}
        pq_beats_rp[r] = tests["PQ_vs_RandProj-8x"]["pq_better"]
        summary[r] = {"mean_recall10": {k: round(v, 4) for k, v in means.items()}, "std_recall10": {k: round(v, 4) for k, v in stds.items()}, "paired_t": tests}

    if pq_beats_rp["clustered_gaussian"] and pq_beats_rp["correlated_subspace"] and not pq_beats_rp["isotropic_uniform"]:
        verdict = "有条件成立"
    elif all(pq_beats_rp.values()):
        verdict = "成立"
    elif any(pq_beats_rp.values()):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "pq-quant-vs-sq8-random-proj-exact-ann-lab--gem113k0--p13",
        "seeds": len(SEEDS),
        "N_DB": N_DB, "N_Q": N_Q, "DIM": DIM, "K_NN": K_NN,
        "bytes_per_vector": {"PQ-64x": 4, "RandProj-8x": 32, "SQ8-4x": 64, "Exact-L2": 256},
        "shared_overhead_bytes": {"PQ-64x_codebook": 4096, "RandProj-8x_matrix": 2048, "SQ8-4x_minmax": 512},
        "compression_vs_fp32": {"PQ-64x": 64.0, "SQ8-4x": 4.0, "RandProj-8x": 8.0, "Exact-L2": 1.0},
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#059669", "#d97706", "#475569"]
    titles = {
        "clustered_gaussian": "Regime A: Clustered Gaussian",
        "correlated_subspace": "Regime B: Correlated Subspaces",
        "isotropic_uniform": "Regime C: Isotropic Uniform",
    }
    for ax, r in zip(axes, regimes):
        ys = [summary[r]["mean_recall10"][m] for m in methods]
        es = [summary[r]["std_recall10"][m] for m in methods]
        bars = ax.bar(methods, ys, yerr=es, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(titles[r], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Recall@10 (higher=better)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8, rotation=10)
        ax.set_ylim(0, 1.18)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"P13: PQ (4B/vec) vs SQ8 (64B) / RandProj (32B) / Exact-L2 (12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close(fig)
    print(f"P13 DONE verdict={verdict} pq_beats_rp={pq_beats_rp}")

if __name__ == "__main__":
    main()
