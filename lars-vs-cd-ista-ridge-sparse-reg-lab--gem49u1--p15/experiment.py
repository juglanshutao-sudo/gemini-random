#!/usr/bin/env python3
"""
Batch 49 - P15 (V3): Pure LARS (Least Angle Regression) vs Warm-Start CD-Lasso, ISTA, and Ridge
for high-dimensional sparse linear recovery (n=120, p=200, 12 seeds 4901..4912).
V3 fixes: aligned 20-point log-spaced hyperparameter grids with warm-start CD-Lasso,
threshold-free Precision@s metric alongside F1, and refined inside-bar chart padding.
"""
import argparse
import json
import math
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_regression(n_train, n_val, n_test, p, regime, rng):
    n_tot = n_train + n_val + n_test
    if regime == "R1_Uncorr_Sparse":
        X = rng.standard_normal((n_tot, p))
        beta = np.zeros(p, dtype=np.float64)
        supp = rng.choice(p, size=10, replace=False)
        beta[supp] = rng.choice([-1.0, 1.0], size=10) * rng.uniform(1.5, 3.0, size=10)
    elif regime == "R2_Corr_Toeplitz":
        rho = 0.85
        idx = np.arange(p)
        Sigma = rho ** np.abs(idx[:, None] - idx[None, :])
        L = np.linalg.cholesky(Sigma)
        X = rng.standard_normal((n_tot, p)) @ L.T
        beta = np.zeros(p, dtype=np.float64)
        supp = rng.choice(p, size=10, replace=False)
        beta[supp] = rng.choice([-1.0, 1.0], size=10) * rng.uniform(1.5, 3.0, size=10)
    elif regime == "R3_Dense_Signal":
        X = rng.standard_normal((n_tot, p))
        beta = np.zeros(p, dtype=np.float64)
        supp = rng.choice(p, size=100, replace=False)
        beta[supp] = rng.normal(0.0, 0.45, size=100)
    else:
        raise ValueError(regime)

    signal = X @ beta
    sig_std = float(np.std(signal))
    noise = rng.normal(0.0, sig_std / math.sqrt(8.0), size=n_tot)
    y = signal + noise

    X_tr = X[:n_train]
    mu_x = X_tr.mean(axis=0)
    sd_x = X_tr.std(axis=0) + 1e-12
    X_tr = (X_tr - mu_x) / sd_x
    X_va = (X[n_train:n_train + n_val] - mu_x) / sd_x
    X_te = (X[n_train + n_val:] - mu_x) / sd_x

    mu_y = y[:n_train].mean()
    y_tr = y[:n_train] - mu_y
    y_va = y[n_train:n_train + n_val] - mu_y
    y_te = y[n_train + n_val:] - mu_y

    true_support = set(np.where(np.abs(beta) > 0)[0].tolist())
    return X_tr, y_tr, X_va, y_va, X_te, y_te, true_support


def fit_lars_path(X, y, max_steps=50):
    """Exact Pure Least Angle Regression (Efron et al., 2004) path."""
    n, p = X.shape
    max_steps = min(max_steps, n - 1, p)
    beta = np.zeros(p, dtype=np.float64)
    path = [beta.copy()]
    active = []
    inactive = list(range(p))
    mu = np.zeros(n, dtype=np.float64)

    for _ in range(max_steps):
        c = X.T @ (y - mu)
        if not inactive:
            break
        c_inact = np.abs(c[inactive])
        best_pos = int(np.argmax(c_inact))
        C = float(c_inact[best_pos])
        if C < 1e-10:
            break
        j_new = inactive.pop(best_pos)
        active.append(j_new)

        s = np.sign(c[active])
        s[s == 0] = 1.0
        Xa = X[:, active] * s[None, :]
        G = Xa.T @ Xa + 1e-10 * np.eye(len(active))
        ones = np.ones(len(active), dtype=np.float64)
        G_inv_1 = np.linalg.solve(G, ones)
        A = 1.0 / math.sqrt(max(float(ones @ G_inv_1), 1e-14))
        w = A * G_inv_1
        u = Xa @ w
        a = X.T @ u

        if not inactive:
            gamma = C / A
        else:
            gammas = []
            for j in inactive:
                g1 = (C - c[j]) / (A - a[j]) if abs(A - a[j]) > 1e-12 else -1.0
                g2 = (C + c[j]) / (A + a[j]) if abs(A + a[j]) > 1e-12 else -1.0
                if g1 > 1e-12:
                    gammas.append(g1)
                if g2 > 1e-12:
                    gammas.append(g2)
            gamma = min(gammas) if gammas else (C / A)
            gamma = min(gamma, C / A)

        beta_new = beta.copy()
        beta_new[active] += gamma * s * w
        beta = beta_new
        mu = mu + gamma * u
        path.append(beta.copy())
    return path


def soft_thresh(z, lam):
    if z > lam:
        return z - lam
    if z < -lam:
        return z + lam
    return 0.0


def fit_cd_lasso_path(X, y, lam_grid, max_iter=150, tol=1e-4):
    """Warm-started Coordinate Descent Lasso along decreasing lambda grid."""
    n, p = X.shape
    beta = np.zeros(p, dtype=np.float64)
    r = y.copy()
    col_norms = np.sum(X * X, axis=0) / n
    cands = []
    for lam in lam_grid:
        for _ in range(max_iter):
            max_diff = 0.0
            for j in range(p):
                old = beta[j]
                xj = X[:, j]
                if old != 0.0:
                    r += xj * old
                rho = float(np.dot(xj, r)) / n
                new = soft_thresh(rho, lam) / (col_norms[j] + 1e-12)
                beta[j] = new
                if new != 0.0:
                    r -= xj * new
                diff = abs(new - old)
                if diff > max_diff:
                    max_diff = diff
            if max_diff < tol:
                break
        cands.append(beta.copy())
    return cands


def fit_ista_path(X, y, lam_grid, max_iter=250):
    """Warm-started ISTA along decreasing lambda grid."""
    n, p = X.shape
    v = np.ones(p, dtype=np.float64) / math.sqrt(p)
    for _ in range(15):
        v = X.T @ (X @ v)
        nv = np.linalg.norm(v)
        if nv > 0:
            v /= nv
    L = float(np.linalg.norm(X @ v) ** 2) / n + 1e-8
    step = 1.0 / L
    beta = np.zeros(p, dtype=np.float64)
    cands = []
    for lam in lam_grid:
        for _ in range(max_iter):
            grad = (X.T @ (X @ beta - y)) / n
            z = beta - step * grad
            beta = np.sign(z) * np.maximum(np.abs(z) - step * lam, 0.0)
        cands.append(beta.copy())
    return cands


def fit_ridge_path(X, y, ridge_grid):
    n, p = X.shape
    XXT = (X @ X.T) / n
    I_n = np.eye(n, dtype=np.float64)
    cands = []
    for lam in ridge_grid:
        alpha = np.linalg.solve(XXT + lam * I_n, y / n)
        cands.append(X.T @ alpha)
    return cands


def support_f1(beta, true_support, thresh=1e-2):
    pred = set(np.where(np.abs(beta) > thresh)[0].tolist())
    if not pred and not true_support:
        return 1.0
    if not pred or not true_support:
        return 0.0
    tp = len(pred & true_support)
    prec = tp / len(pred)
    rec = tp / len(true_support)
    return 2.0 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0


def precision_at_s(beta, true_support):
    """Threshold-free Top-s ranking precision (fair for non-sparse Ridge)."""
    s = len(true_support)
    top_idx = set(np.argsort(np.abs(beta))[-s:].tolist())
    return len(top_idx & true_support) / float(s)


def paired_t_test(a, b):
    d = np.array(a, dtype=np.float64) - np.array(b, dtype=np.float64)
    n = len(d)
    mean_d = float(np.mean(d))
    std_d = float(np.std(d, ddof=1))
    t_stat = mean_d / (std_d / math.sqrt(n)) if std_d > 0 else (float("inf") if mean_d != 0 else 0.0)
    return mean_d, std_d, t_stat


def run_benchmark(out_dir: pathlib.Path):
    n_train, n_val, n_test, p = 120, 60, 200, 200
    seeds = list(range(4901, 4913))
    regimes = ["R1_Uncorr_Sparse", "R2_Corr_Toeplitz", "R3_Dense_Signal"]
    methods = ["LARS", "CD-Lasso", "ISTA", "Ridge"]

    raw = {r: {m: {"mse": [], "f1": [], "p_at_s": [], "time_ms": []} for m in methods} for r in regimes}

    for r_idx, regime in enumerate(regimes):
        for seed in seeds:
            rng = np.random.default_rng(seed * 100 + r_idx)
            X_tr, y_tr, X_va, y_va, X_te, y_te, true_supp = generate_regression(n_train, n_val, n_test, p, regime, rng)
            lam_max = float(np.max(np.abs(X_tr.T @ y_tr)) / n_train)
            lam_grid = [lam_max * f for f in np.geomspace(0.6, 0.008, 20)]
            ridge_grid = list(np.geomspace(0.02, 15.0, 20))

            t0 = time.perf_counter()
            path = fit_lars_path(X_tr, y_tr, max_steps=50)
            best_b = min(path, key=lambda b: float(np.mean((X_va @ b - y_va) ** 2)))
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["LARS"]["mse"].append(float(np.mean((X_te @ best_b - y_te) ** 2)))
            raw[regime]["LARS"]["f1"].append(support_f1(best_b, true_supp))
            raw[regime]["LARS"]["p_at_s"].append(precision_at_s(best_b, true_supp))
            raw[regime]["LARS"]["time_ms"].append(t_ms)

            t0 = time.perf_counter()
            cands = fit_cd_lasso_path(X_tr, y_tr, lam_grid)
            best_b = min(cands, key=lambda b: float(np.mean((X_va @ b - y_va) ** 2)))
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["CD-Lasso"]["mse"].append(float(np.mean((X_te @ best_b - y_te) ** 2)))
            raw[regime]["CD-Lasso"]["f1"].append(support_f1(best_b, true_supp))
            raw[regime]["CD-Lasso"]["p_at_s"].append(precision_at_s(best_b, true_supp))
            raw[regime]["CD-Lasso"]["time_ms"].append(t_ms)

            t0 = time.perf_counter()
            cands = fit_ista_path(X_tr, y_tr, lam_grid)
            best_b = min(cands, key=lambda b: float(np.mean((X_va @ b - y_va) ** 2)))
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["ISTA"]["mse"].append(float(np.mean((X_te @ best_b - y_te) ** 2)))
            raw[regime]["ISTA"]["f1"].append(support_f1(best_b, true_supp))
            raw[regime]["ISTA"]["p_at_s"].append(precision_at_s(best_b, true_supp))
            raw[regime]["ISTA"]["time_ms"].append(t_ms)

            t0 = time.perf_counter()
            cands = fit_ridge_path(X_tr, y_tr, ridge_grid)
            best_b = min(cands, key=lambda b: float(np.mean((X_va @ b - y_va) ** 2)))
            t_ms = (time.perf_counter() - t0) * 1000.0
            raw[regime]["Ridge"]["mse"].append(float(np.mean((X_te @ best_b - y_te) ** 2)))
            raw[regime]["Ridge"]["f1"].append(support_f1(best_b, true_supp))
            raw[regime]["Ridge"]["p_at_s"].append(precision_at_s(best_b, true_supp))
            raw[regime]["Ridge"]["time_ms"].append(t_ms)

    summary = {}
    stats = {}
    for regime in regimes:
        summary[regime] = {}
        for m in methods:
            d = raw[regime][m]
            summary[regime][m] = {
                "mean_mse": round(float(np.mean(d["mse"])), 3),
                "std_mse": round(float(np.std(d["mse"], ddof=1)), 3),
                "mean_f1": round(float(np.mean(d["f1"])), 3),
                "mean_prec_at_s": round(float(np.mean(d["p_at_s"])), 3),
                "mean_time_ms": round(float(np.mean(d["time_ms"])), 2),
                "floor_censored_count": 0,
            }
        md_cd, _, t_cd = paired_t_test(raw[regime]["LARS"]["mse"], raw[regime]["CD-Lasso"]["mse"])
        md_rd, _, t_rd = paired_t_test(raw[regime]["LARS"]["mse"], raw[regime]["Ridge"]["mse"])
        md_is, _, t_is = paired_t_test(raw[regime]["LARS"]["mse"], raw[regime]["ISTA"]["mse"])
        stats[regime] = {
            "lars_minus_cd_mse": round(md_cd, 3),
            "t_lars_vs_cd": round(t_cd, 3),
            "lars_beats_cd": abs(t_cd) > 2.201 and md_cd < 0,
            "lars_minus_ista_mse": round(md_is, 3),
            "t_lars_vs_ista": round(t_is, 3),
            "lars_beats_ista": abs(t_is) > 2.201 and md_is < 0,
            "lars_minus_ridge_mse": round(md_rd, 3),
            "t_lars_vs_ridge": round(t_rd, 3),
            "ridge_beats_lars": abs(t_rd) > 2.201 and md_rd > 0,
        }

    r1_lars_strong = (not stats["R1_Uncorr_Sparse"]["ridge_beats_lars"]) and (summary["R1_Uncorr_Sparse"]["LARS"]["mean_mse"] < summary["R1_Uncorr_Sparse"]["Ridge"]["mean_mse"] * 0.6)
    r3_ridge_wins = stats["R3_Dense_Signal"]["ridge_beats_lars"]

    if r1_lars_strong and not r3_ridge_wins:
        verdict = "成立"
        verdict_en = "SUPPORTED"
    elif r1_lars_strong and r3_ridge_wins:
        verdict = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif stats["R1_Uncorr_Sparse"]["lars_beats_ista"]:
        verdict = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict = "已否证"
        verdict_en = "REFUTED"

    results = {
        "batch": "20261231-gem-49u1",
        "project": "P15",
        "dims": f"n_train={n_train}, n_val={n_val}, n_test={n_test}, p={p}",
        "grid_points_cd_ista_ridge": 20,
        "seeds": seeds,
        "summary": summary,
        "paired_t_tests_df11_tcrit2_201": stats,
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160)
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    titles = [
        "R1: Uncorrelated Sparse (s=10)",
        "R2: Correlated Toeplitz (rho=0.85)",
        "R3: Dense Signal (s=100)",
    ]
    for ax, regime, title in zip(axes, regimes, titles):
        x = np.arange(len(methods))
        vals = [summary[regime][m]["mean_mse"] for m in methods]
        ps = [summary[regime][m]["mean_prec_at_s"] for m in methods]
        bars = ax.bar(x, vals, color=colors, width=0.62, edgecolor="#1e293b", linewidth=0.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(methods, fontsize=9.5)
        ax.set_ylabel("Test MSE (lower is better)", fontsize=9.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.margins(y=0.18)
        mx = max(vals)
        for bar, v, pat in zip(bars, vals, ps):
            h = bar.get_height()
            lbl = f"{v:.1f}\n(P@s={pat:.2f})" if regime != "R3_Dense_Signal" else f"{v:.1f}"
            if h >= mx * 0.25:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h * 0.5,
                    lbl,
                    ha="center", va="center",
                    color="white", fontsize=7.8, fontweight="bold"
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + mx * 0.03,
                    lbl.replace("\n", " "),
                    ha="center", va="bottom",
                    color="#0f172a", fontsize=7.8, fontweight="bold"
                )
    fig.suptitle(f"LARS vs Warm-Start CD-Lasso, ISTA & Ridge (n=120, p=200, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.8, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    out = pathlib.Path(__file__).resolve().parent
    res = run_benchmark(out)
    print(json.dumps({
        "verdict": res["verdict"],
        "verdict_en": res["verdict_en"],
        "summary": res["summary"],
        "stats": res["paired_t_tests_df11_tcrit2_201"],
    }, indent=2, ensure_ascii=False))
