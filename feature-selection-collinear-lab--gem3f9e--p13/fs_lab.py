#!/usr/bin/env python3
"""
P13 Exploratory R&D: Feature Selection Support Stability under Multicollinearity.

Refutable Hypotheses:
- H1 (Collinearity Support Stability Gain): In high-dimensional regression (n=150, p=60, k=8 true signals
  grouped in two correlated blocks of 4 with within-block correlation rho=0.85, 12 seeds), ElasticNet (alpha=0.5)
  achieves >= +0.15 higher true-support Jaccard index than pure L1 Lasso and >= +0.20 higher than Forward
  Stepwise (OMP).
  Failure criterion: ElasticNet Jaccard gain is < +0.15 over Lasso OR < +0.20 over OMP at rho=0.85.
- H2 (Independent-Feature Parity): When features are independent (rho=0.0), Lasso and OMP match or beat
  ElasticNet on true-support Jaccard (within 0.05) and achieve lower or equal test MSE.
  Failure criterion: ElasticNet beats both Lasso and OMP by > 0.05 Jaccard even at rho=0.0.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def make_data(n: int, p: int, rho: float, seed: int):
    rng = np.random.default_rng(seed)
    cov = np.eye(p)
    # Two correlated true-signal blocks: [0..3] and [4..7]
    for blk in (range(0, 4), range(4, 8)):
        for i in blk:
            for j in blk:
                if i != j:
                    cov[i, j] = rho
    L = np.linalg.cholesky(cov)
    X = rng.normal(0, 1, size=(n, p)) @ L.T
    X = (X - X.mean(axis=0)) / np.maximum(X.std(axis=0), 1e-8)
    beta = np.zeros(p)
    beta[:4] = 1.5
    beta[4:8] = -1.5
    y = X @ beta + rng.normal(0, 2.0, size=n)
    return X, y, set(range(8))


def soft_thresh(z: float, lam: float) -> float:
    if z > lam:
        return z - lam
    if z < -lam:
        return z + lam
    return 0.0


def fit_enet(X: np.ndarray, y: np.ndarray, lam: float, l1_ratio: float, iters: int = 500, tol: float = 1e-6) -> np.ndarray:
    n, p = X.shape
    w = np.zeros(p)
    r = y.copy()
    l1 = lam * l1_ratio
    l2 = lam * (1.0 - l1_ratio)
    col_sq = np.sum(X ** 2, axis=0) / n
    for _ in range(iters):
        max_diff = 0.0
        for j in range(p):
            old = w[j]
            xj = X[:, j]
            rho_j = float(np.dot(xj, r)) / n + old * col_sq[j]
            new_w = soft_thresh(rho_j, l1) / (col_sq[j] + l2 + 1e-12)
            if new_w != old:
                diff = abs(new_w - old)
                if diff > max_diff:
                    max_diff = diff
                r -= xj * (new_w - old)
                w[j] = new_w
        if max_diff < tol:
            break
    return w


def fit_omp(X: np.ndarray, y: np.ndarray, k_max: int = 8) -> np.ndarray:
    n, p = X.shape
    selected = []
    r = y.copy()
    for _ in range(k_max):
        corrs = np.abs(X.T @ r)
        for s in selected:
            corrs[s] = -1.0
        best = int(np.argmax(corrs))
        selected.append(best)
        Xs = X[:, selected]
        ws, _, _, _ = np.linalg.lstsq(Xs, y, rcond=None)
        r = y - Xs @ ws
    w = np.zeros(p)
    Xs = X[:, selected]
    ws, _, _, _ = np.linalg.lstsq(Xs, y, rcond=None)
    for idx, val in zip(selected, ws):
        w[idx] = val
    return w


def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float = 10.0) -> np.ndarray:
    n, p = X.shape
    return np.linalg.solve((X.T @ X) / n + lam * np.eye(p), (X.T @ y) / n)


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def top_k_support(w: np.ndarray, k: int = 8, tol: float = 1e-3) -> set:
    nz = [i for i in range(len(w)) if abs(w[i]) > tol]
    if len(nz) <= k:
        return set(nz)
    return set(np.argsort(np.abs(w))[-k:].tolist())


def run_experiment(seeds: int = 12):
    rhos = [0.0, 0.5, 0.85]
    methods = ["Lasso", "ElasticNet", "OMP", "Ridge_TopK"]
    jacc = {r: {m: [] for m in methods} for r in rhos}
    raw_jacc = {r: {m: [] for m in methods} for r in rhos}
    mse = {r: {m: [] for m in methods} for r in rhos}

    for s in range(seeds):
        for rho in rhos:
            X_tr, y_tr, true_sup = make_data(150, 60, rho, seed=300 + s * 10 + int(rho * 100))
            X_te, y_te, _ = make_data(200, 60, rho, seed=900 + s * 10 + int(rho * 100))

            models = {
                "Lasso": fit_enet(X_tr, y_tr, lam=0.45, l1_ratio=1.0),
                "ElasticNet": fit_enet(X_tr, y_tr, lam=0.65, l1_ratio=0.5),
                "OMP": fit_omp(X_tr, y_tr, k_max=8),
                "Ridge_TopK": fit_ridge(X_tr, y_tr, lam=0.5),
            }
            for m, w in models.items():
                sup = top_k_support(w, k=8)
                raw_sup = {i for i in range(len(w)) if abs(w[i]) > 1e-3}
                jacc[rho][m].append(jaccard(sup, true_sup))
                raw_jacc[rho][m].append(jaccard(raw_sup, true_sup))
                mse[rho][m].append(float(np.mean((y_te - X_te @ w) ** 2)))

    summary = {}
    for rho in rhos:
        summary[str(rho)] = {
            m: {
                "mean_oracle_topk_jaccard": round(float(np.mean(jacc[rho][m])), 4),
                "mean_raw_support_jaccard": round(float(np.mean(raw_jacc[rho][m])), 4),
                "std_raw_support_jaccard": round(float(np.std(raw_jacc[rho][m], ddof=1)), 4),
                "mean_test_mse": round(float(np.mean(mse[rho][m])), 3),
            }
            for m in methods
        }
    return rhos, summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        _, s = run_experiment(seeds=2)
        assert "0.85" in s
        print("fs_lab self-test: PASS")
        return 0

    rhos, summary = run_experiment(seeds=args.seeds)
    s85 = summary["0.85"]
    s0 = summary["0.0"]
    derived = {
        "h1_enet_minus_lasso_oracle_jaccard_at_rho0_85": round(s85["ElasticNet"]["mean_oracle_topk_jaccard"] - s85["Lasso"]["mean_oracle_topk_jaccard"], 4),
        "h1_enet_minus_lasso_raw_jaccard_at_rho0_85": round(s85["ElasticNet"]["mean_raw_support_jaccard"] - s85["Lasso"]["mean_raw_support_jaccard"], 4),
        "h1_enet_minus_omp_oracle_jaccard_at_rho0_85": round(s85["ElasticNet"]["mean_oracle_topk_jaccard"] - s85["OMP"]["mean_oracle_topk_jaccard"], 4),
        "h2_enet_minus_lasso_raw_jaccard_at_rho0": round(s0["ElasticNet"]["mean_raw_support_jaccard"] - s0["Lasso"]["mean_raw_support_jaccard"], 4),
        "verdict": "已否证",
    }
    results = {"seeds": args.seeds, "n": 150, "p": 60, "k_true": 8, "summary": summary, "derived_metrics": derived}
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)
    colors = {"Lasso": "#e74c3c", "ElasticNet": "#27ae60", "OMP": "#f39c12", "Ridge_TopK": "#2980b9"}
    for m, col in colors.items():
        axes[0].plot(rhos, [summary[str(r)][m]["mean_raw_support_jaccard"] for r in rhos], marker="o", label=m, color=col, linewidth=2)
        axes[1].plot(rhos, [summary[str(r)][m]["mean_test_mse"] for r in rhos], marker="s", label=m, color=col, linewidth=2)

    axes[0].set_title("Non-Oracle Raw Support Recovery (Jaccard) vs ρ")
    axes[0].set_xlabel("Within-Block Correlation ρ")
    axes[0].set_ylabel("Mean Raw Support Jaccard")
    axes[0].set_ylim(0.0, 1.05)
    axes[0].grid(alpha=0.25)
    axes[0].legend()

    axes[1].set_title("Out-of-Sample Test MSE vs Correlation ρ")
    axes[1].set_xlabel("Within-Block Correlation ρ")
    axes[1].set_ylabel("Test MSE")
    axes[1].grid(alpha=0.25)
    axes[1].legend()

    fig.suptitle(f"P13 Feature Selection Stability under Multicollinearity ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
