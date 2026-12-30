#!/usr/bin/env python3
"""
P11 Exploratory R&D Lab: High-Dimensional Correlated-Sparse vs Dense-Isotropic Regression
Compares OLS-PinV, Ridge-L2, Lasso-CD, and ElasticNet-CD across 12 fixed seeds (3401..3412).
"""
import argparse, json, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3401, 3413))
T_CRIT_11 = 2.201

def soft_threshold(z: float, thresh: float) -> float:
    if z > thresh:
        return z - thresh
    if z < -thresh:
        return z + thresh
    return 0.0

def fit_ols_pinv(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.pinv(X) @ y

def fit_ridge(X: np.ndarray, y: np.ndarray, lam: float) -> np.ndarray:
    p = X.shape[1]
    return np.linalg.solve(X.T @ X + lam * np.eye(p), X.T @ y)

def fit_elastic_net_cd(X: np.ndarray, y: np.ndarray, lam1: float, lam2: float, max_iter: int = 300, tol: float = 1e-6) -> np.ndarray:
    """Coordinate descent minimizing (1/(2n))||y - Xw||^2 + lam1*||w||_1 + 0.5*lam2*||w||_2^2."""
    n, p = X.shape
    w = np.zeros(p)
    r = y.copy()
    col_sq = np.sum(X * X, axis=0) / n
    for _ in range(max_iter):
        max_diff = 0.0
        for j in range(p):
            old_wj = w[j]
            xj = X[:, j]
            rho = (xj @ r) / n + col_sq[j] * old_wj
            denom = col_sq[j] + lam2
            new_wj = soft_threshold(rho, lam1) / denom if denom > 0 else 0.0
            if new_wj != old_wj:
                r -= xj * (new_wj - old_wj)
                w[j] = new_wj
                max_diff = max(max_diff, abs(new_wj - old_wj))
        if max_diff < tol:
            break
    return w

def select_ridge(X_tr, y_tr, X_val, y_val):
    best_w, best_mse = None, float("inf")
    for lam in [0.1, 1.0, 5.0, 20.0, 80.0, 250.0]:
        w = fit_ridge(X_tr, y_tr, lam)
        mse = float(np.mean((X_val @ w - y_val) ** 2))
        if mse < best_mse:
            best_mse, best_w = mse, w
    return best_w

def select_lasso(X_tr, y_tr, X_val, y_val):
    best_w, best_mse = None, float("inf")
    for lam1 in [0.01, 0.03, 0.08, 0.18, 0.35]:
        w = fit_elastic_net_cd(X_tr, y_tr, lam1=lam1, lam2=0.0)
        mse = float(np.mean((X_val @ w - y_val) ** 2))
        if mse < best_mse:
            best_mse, best_w = mse, w
    return best_w

def select_enet(X_tr, y_tr, X_val, y_val):
    best_w, best_mse = None, float("inf")
    for lam1 in [0.01, 0.04, 0.10, 0.22]:
        for lam2 in [0.02, 0.10, 0.40]:
            w = fit_elastic_net_cd(X_tr, y_tr, lam1=lam1, lam2=lam2)
            mse = float(np.mean((X_val @ w - y_val) ** 2))
            if mse < best_mse:
                best_mse, best_w = mse, w
    return best_w

def generate_data(regime: str, rng: np.random.Generator, n_tr=90, n_val=60, n_te=300, p=60):
    n = n_tr + n_val + n_te
    if regime == "correlated_sparse":
        # 3 correlated blocks of 5 active features each (rho=0.85 within block), 45 noise features
        X = rng.normal(0.0, 1.0, size=(n, p))
        for b in range(3):
            z = rng.normal(0.0, 1.0, size=(n, 1))
            X[:, b * 5 : (b + 1) * 5] = math.sqrt(0.85) * z + math.sqrt(0.15) * rng.normal(0.0, 1.0, size=(n, 5))
        w_true = np.zeros(p)
        w_true[0:5] = 0.8
        w_true[5:10] = -0.8
        w_true[10:15] = 0.6
        noise_sd = 2.0
    else:
        # Dense isotropic signal across all 60 features
        X = rng.normal(0.0, 1.0, size=(n, p))
        w_true = rng.normal(0.0, 0.35, size=p)
        noise_sd = 2.0
    y = X @ w_true + rng.normal(0.0, noise_sd, size=n)
    return (X[:n_tr], y[:n_tr]), (X[n_tr:n_tr+n_val], y[n_tr:n_tr+n_val]), (X[n_tr+n_val:], y[n_tr+n_val:])

def paired_t(a, b):
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (sd_d / math.sqrt(len(d))) if sd_d > 1e-12 else 0.0
    return {
        "mean_diff": round(mean_d, 5),
        "sd_diff": round(sd_d, 5),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": int(np.sum(d < 0)),
        "total_seeds": len(d),
    }

def run_self_test() -> int:
    rng = np.random.default_rng(99)
    X = rng.normal(0, 1, size=(80, 10))
    y = X @ np.array([2.0, -1.5, 0, 0, 0, 0, 0, 0, 0, 0]) + rng.normal(0, 0.1, size=80)
    w_r = fit_ridge(X, y, 80.0 * 0.5)
    w_cd = fit_elastic_net_cd(X, y, lam1=0.0, lam2=0.5, max_iter=500, tol=1e-9)
    assert np.allclose(w_r, w_cd, atol=1e-4), f"CD ridge mismatch: {np.max(np.abs(w_r - w_cd))}"
    w_l1 = fit_elastic_net_cd(X, y, lam1=0.1, lam2=0.0)
    assert np.sum(np.abs(w_l1) < 1e-6) >= 5, "Lasso failed to produce sparsity"
    print("P11 self-test: 2/2 KKT ridge-equivalence & sparsity checks PASSED")
    return 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        raise SystemExit(run_self_test())

    methods = ["OLS-PinV", "Ridge-L2", "Lasso-CD", "ElasticNet-CD"]
    regimes = ["correlated_sparse", "dense_isotropic"]
    per_seed = {r: {m: [] for m in methods} for r in regimes}

    for seed in SEEDS:
        for reg in regimes:
            rng = np.random.default_rng(seed * 10 + (1 if reg == "correlated_sparse" else 2))
            (X_tr, y_tr), (X_val, y_val), (X_te, y_te) = generate_data(reg, rng)
            ws = {
                "OLS-PinV": fit_ols_pinv(X_tr, y_tr),
                "Ridge-L2": select_ridge(X_tr, y_tr, X_val, y_val),
                "Lasso-CD": select_lasso(X_tr, y_tr, X_val, y_val),
                "ElasticNet-CD": select_enet(X_tr, y_tr, X_val, y_val),
            }
            for m, w in ws.items():
                rmse = float(np.sqrt(np.mean((X_te @ w - y_te) ** 2)))
                per_seed[reg][m].append(round(rmse, 5))

    summary = {
        r: {
            m: {"rmse_mean": round(float(np.mean(per_seed[r][m])), 4), "rmse_sd": round(float(np.std(per_seed[r][m], ddof=1)), 4)}
            for m in methods
        }
        for r in regimes
    }
    tests = {
        "sparse_enet_vs_ols": paired_t(per_seed["correlated_sparse"]["ElasticNet-CD"], per_seed["correlated_sparse"]["OLS-PinV"]),
        "sparse_enet_vs_ridge": paired_t(per_seed["correlated_sparse"]["ElasticNet-CD"], per_seed["correlated_sparse"]["Ridge-L2"]),
        "sparse_enet_vs_lasso": paired_t(per_seed["correlated_sparse"]["ElasticNet-CD"], per_seed["correlated_sparse"]["Lasso-CD"]),
        "dense_ridge_vs_lasso": paired_t(per_seed["dense_isotropic"]["Ridge-L2"], per_seed["dense_isotropic"]["Lasso-CD"]),
    }
    c1 = tests["sparse_enet_vs_ols"]["significant"] and tests["sparse_enet_vs_ols"]["mean_diff"] < 0
    c2 = tests["sparse_enet_vs_ridge"]["significant"] and tests["sparse_enet_vs_ridge"]["mean_diff"] < 0
    c3 = tests["sparse_enet_vs_lasso"]["significant"] and tests["sparse_enet_vs_lasso"]["mean_diff"] < 0
    c4 = tests["dense_ridge_vs_lasso"]["significant"] and tests["dense_ridge_vs_lasso"]["mean_diff"] < 0
    if c1 and c2 and c3 and c4:
        verdict, verdict_en = "成立", "Supported"
    elif c1 and (c2 or c3):
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    out = {
        "project_id": "elasticnet-lasso-ridge-sparse-lab--gem34c1--p11",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_sparse_enet_beats_ols": c1,
            "c2_sparse_enet_beats_ridge": c2,
            "c3_sparse_enet_beats_lasso": c3,
            "c4_dense_ridge_beats_lasso": c4,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
        "per_seed": per_seed,
    }
    out_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), dpi=130)
    colors = ["#64748b", "#38bdf8", "#f59e0b", "#10b981"]
    titles = [("correlated_sparse", "Correlated-Sparse (p=60, n=90)"), ("dense_isotropic", "Dense-Isotropic (p=60, n=90)")]
    for ax, (reg, title) in zip(axes, titles):
        means = [summary[reg][m]["rmse_mean"] for m in methods]
        sds = [summary[reg][m]["rmse_sd"] for m in methods]
        bars = ax.bar(methods, means, yerr=sds, capsize=4, color=colors, edgecolor="#0f172a", alpha=0.9)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Test RMSE (lower is better)")
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", rotation=18)
        ax.set_ylim(0, max(m + s for m, s in zip(means, sds)) * 1.16)
        for b, val, sd in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, val + sd + 0.06, f"{val:.2f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle(f"P11: OLS vs Ridge vs Lasso vs ElasticNet (12 seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)
    print(f"P11 done: verdict={verdict} ({verdict_en}) | c1={c1} c2={c2} c3={c3} c4={c4}")

if __name__ == "__main__":
    main()
