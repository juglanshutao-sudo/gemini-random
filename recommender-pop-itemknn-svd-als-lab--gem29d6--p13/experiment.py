#!/usr/bin/env python3
"""Exploratory R&D Lab P13 (Batch 29): Collaborative Filtering Matrix Completion Benchmark (12 Seeds).

Compares 4 collaborative filtering estimators on U=60 x I=40 rank-3 rating matrices (zero test leakage):
  - GlobalMean (global mean + shrunk user/item bias)
  - ItemKNN (cosine item-item similarity weighted k=8 ratings)
  - TruncSVD (zero-filled mean-centered rank-3 SVD)
  - ALS_Reg (Regularized Alternating Least Squares strictly on observed train entries)

Regimes:
  - dense_lowrank: 45% observed train ratings
  - sparse_cold: 14% observed train ratings

Preregistered Hypotheses:
  H1 (Dense Low-Rank): ALS_Reg reduces test RMSE by >= 35% vs GlobalMean and beats TruncSVD.
  H2 (Sparse Cold): ALS_Reg achieves lower test RMSE than ItemKNN.
  H3 (Runtime): ALS_Reg is faster than GlobalMean.
"""
import argparse, json, time
from pathlib import Path
import numpy as np

SEEDS = list(range(2901, 2913))
N_USERS, N_ITEMS, RANK = 60, 40, 3


def gen_matrix(density: float, seed: int):
    rng = np.random.default_rng(seed)
    U = rng.normal(0.0, 1.0, (N_USERS, RANK))
    V = rng.normal(0.0, 1.0, (N_ITEMS, RANK))
    bu = rng.normal(0.0, 0.4, (N_USERS, 1))
    bi = rng.normal(0.0, 0.4, (1, N_ITEMS))
    R_true = 3.0 + bu + bi + U @ V.T
    R_obs = R_true + rng.normal(0.0, 0.35, (N_USERS, N_ITEMS))
    mask = rng.random((N_USERS, N_ITEMS))
    train_mask = mask < density
    test_mask = (mask >= density) & (mask < density + 0.20)
    return R_obs, train_mask, test_mask


def fit_global_bias(R: np.ndarray, M: np.ndarray) -> np.ndarray:
    mu = R[M].mean()
    bu = np.zeros(N_USERS)
    bi = np.zeros(N_ITEMS)
    for u in range(N_USERS):
        idx = M[u]
        if idx.any():
            bu[u] = (R[u, idx] - mu).sum() / (idx.sum() + 3.0)
    for i in range(N_ITEMS):
        idx = M[:, i]
        if idx.any():
            bi[i] = (R[idx, i] - mu - bu[idx]).sum() / (idx.sum() + 3.0)
    return mu + bu[:, None] + bi[None, :]


def fit_item_knn(R: np.ndarray, M: np.ndarray, k: int = 8) -> np.ndarray:
    base = fit_global_bias(R, M)
    res = np.where(M, R - base, 0.0)
    norms = np.linalg.norm(res, axis=0) + 1e-9
    sim = (res.T @ res) / (norms[:, None] * norms[None, :])
    np.fill_diagonal(sim, 0.0)
    pred = base.copy()
    for u in range(N_USERS):
        obs_i = np.where(M[u])[0]
        if len(obs_i) == 0:
            continue
        for i in range(N_ITEMS):
            s = sim[i, obs_i]
            top = np.argsort(-np.abs(s))[:k]
            w = s[top]
            denom = np.sum(np.abs(w))
            if denom > 1e-8:
                pred[u, i] += float(np.dot(w, res[u, obs_i[top]]) / denom)
    return pred


def fit_trunc_svd(R: np.ndarray, M: np.ndarray, rank: int = RANK) -> np.ndarray:
    base = fit_global_bias(R, M)
    centered = np.where(M, R - base, 0.0)
    U, s, Vt = np.linalg.svd(centered, full_matrices=False)
    return base + (U[:, :rank] * s[:rank]) @ Vt[:rank, :]


def fit_als_reg(R: np.ndarray, M: np.ndarray, rank: int = RANK, lam: float = 0.6, iters: int = 18) -> np.ndarray:
    base = fit_global_bias(R, M)
    res = R - base
    rng = np.random.default_rng(42)
    U = rng.normal(0.0, 0.3, (N_USERS, rank))
    V = rng.normal(0.0, 0.3, (N_ITEMS, rank))
    I_r = np.eye(rank) * lam
    for _ in range(iters):
        for u in range(N_USERS):
            idx = M[u]
            if idx.any():
                Vu = V[idx]
                U[u] = np.linalg.solve(Vu.T @ Vu + I_r, Vu.T @ res[u, idx])
        for i in range(N_ITEMS):
            idx = M[:, i]
            if idx.any():
                Ui = U[idx]
                V[i] = np.linalg.solve(Ui.T @ Ui + I_r, Ui.T @ res[idx, i])
    return base + U @ V.T


METHODS = {"GlobalMean": fit_global_bias, "ItemKNN": fit_item_knn, "TruncSVD": fit_trunc_svd, "ALS_Reg": fit_als_reg}


def run_benchmark(out_dir: Path):
    res = {reg: {m: {"rmse": [], "time_ms": []} for m in METHODS} for reg in ("dense_lowrank", "sparse_cold")}
    for seed in SEEDS:
        for reg, dens in (("dense_lowrank", 0.45), ("sparse_cold", 0.14)):
            R, tr_m, te_m = gen_matrix(dens, seed * 29 + (0 if reg == "dense_lowrank" else 11))
            for name, fn in METHODS.items():
                t0 = time.perf_counter()
                pred = fn(R, tr_m)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                rmse = float(np.sqrt(np.mean((pred[te_m] - R[te_m]) ** 2)))
                res[reg][name]["rmse"].append(rmse)
                res[reg][name]["time_ms"].append(dt_ms)

    summary = {
        reg: {
            m: {
                "rmse_mean": round(float(np.mean(res[reg][m]["rmse"])), 4),
                "rmse_std": round(float(np.std(res[reg][m]["rmse"], ddof=1)), 4),
                "time_ms_mean": round(float(np.mean(res[reg][m]["time_ms"])), 3),
            }
            for m in METHODS
        }
        for reg in ("dense_lowrank", "sparse_cold")
    }
    red_pct = (1.0 - summary["dense_lowrank"]["ALS_Reg"]["rmse_mean"] / summary["dense_lowrank"]["GlobalMean"]["rmse_mean"]) * 100.0
    h1 = (red_pct >= 35.0 and summary["dense_lowrank"]["ALS_Reg"]["rmse_mean"] < summary["dense_lowrank"]["TruncSVD"]["rmse_mean"])
    h2 = summary["sparse_cold"]["ALS_Reg"]["rmse_mean"] < summary["sparse_cold"]["ItemKNN"]["rmse_mean"]
    h3 = summary["dense_lowrank"]["ALS_Reg"]["time_ms_mean"] < summary["dense_lowrank"]["GlobalMean"]["time_ms_mean"]
    passed = sum([h1, h2, h3])
    verdict = "成立 (Supported)" if passed == 3 else ("部分成立 (Partially Supported)" if passed >= 1 else "已否证 (Falsified)")

    payload = {
        "batch_id": "20261230-gem-29d6",
        "project_id": "recommender-pop-itemknn-svd-als-lab--gem29d6--p13",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_als_dense_reduction_pct": round(red_pct, 2),
            "H1_pass": h1,
            "H2_als_vs_itemknn_sparse": [summary["sparse_cold"]["ALS_Reg"]["rmse_mean"], summary["sparse_cold"]["ItemKNN"]["rmse_mean"]],
            "H2_pass": h2,
            "H3_als_vs_global_ms": [summary["dense_lowrank"]["ALS_Reg"]["time_ms_mean"], summary["dense_lowrank"]["GlobalMean"]["time_ms_mean"]],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=140)
    names = list(METHODS.keys())
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    for ax, reg, title in zip(axes, ("dense_lowrank", "sparse_cold"), ("Dense 45% Observed (Test RMSE)", "Sparse 14% Cold-Start (Test RMSE)")):
        means = [summary[reg][m]["rmse_mean"] for m in names]
        stds = [summary[reg][m]["rmse_std"] for m in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_ylabel("Held-Out Rating RMSE (lower is better)")
        ax.set_title(title, fontweight="bold")
        top_y = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top_y * 1.18)
        ax.grid(axis="y", alpha=0.25)
        for b, val, sd in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width()/2, val + sd + top_y * 0.025, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Collaborative Filtering Matrix Completion Benchmark (12 Seeds)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"[P13] Verdict={verdict} | H1={h1} (red={red_pct:.1f}%) H2={h2} H3={h3}")


def self_test():
    R, tr, te = gen_matrix(0.5, 99)
    for fn in METHODS.values():
        P = fn(R, tr)
        assert P.shape == R.shape and np.all(np.isfinite(P))
    print("[PASS] P13 recommender self-test passed.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)
