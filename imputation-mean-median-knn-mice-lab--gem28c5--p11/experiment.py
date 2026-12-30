#!/usr/bin/env python3
"""Exploratory R&D Lab P11 (Batch 28): Missing Data Imputation Benchmark (12 Seeds).

Compares 4 imputation methods across 12 seeds (N=180, D=5, 20% missing entries):
  - Mean Imputation (baseline)
  - Median Imputation
  - k-NN Imputation (k=5 standardized Euclidean distance on observed dimensions)
  - Iterative Ridge Regression (MICE, 5 cycles)

Regimes:
  - mcar_linear: Correlated multivariate Gaussian features with 20% MCAR missingness.
  - mar_skewed: Heavy-tailed exponential/outlier-contaminated nonlinear features with 20% MAR missingness.

Preregistered Hypotheses:
  H1 (MCAR Linear): Iterative Ridge (MICE) reduces missing-entry RMSE by >= 30% vs Mean Imputation.
  H2 (MCAR Linear kNN): k-NN Imputation reduces RMSE by >= 20% vs Mean Imputation.
  H3 (MAR Skewed + Outliers): Iterative Ridge (MICE) still achieves lower RMSE than Median Imputation under heavy outliers.
"""
import argparse, json, math, random, statistics, sys
from pathlib import Path
import numpy as np

SEEDS = list(range(2801, 2813))
N_ROWS = 180
N_COLS = 5


def gen_dataset(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    z = rng.normal(0.0, 1.0, size=(N_ROWS, 2))
    W = np.array([
        [1.2, 0.3],
        [1.0, -0.8],
        [0.8, 0.9],
        [-1.1, 0.5],
        [0.6, -1.2],
    ])
    X = z @ W.T + rng.normal(0.0, 0.25, size=(N_ROWS, N_COLS))
    mask = np.zeros((N_ROWS, N_COLS), dtype=bool)

    if regime == "mcar_linear":
        mask = rng.random((N_ROWS, N_COLS)) < 0.20
    else:
        # Nonlinear + heavy-tailed outliers + MAR missingness
        X[:, 2] = np.exp(np.clip(0.5 * X[:, 0], -2, 2)) + rng.normal(0, 0.3, N_ROWS)
        X[:, 4] = X[:, 1] ** 2 - 1.0 + rng.normal(0, 0.3, N_ROWS)
        # Inject 4% extreme corrupted entries in observed predictors
        out_mask = rng.random((N_ROWS, N_COLS)) < 0.04
        X[out_mask] += rng.choice([-1.0, 1.0], size=int(out_mask.sum())) * 18.0
        # MAR: columns 1..4 missingness depends on column 0 > 0.3
        for j in range(1, N_COLS):
            probs = np.where(X[:, 0] > 0.3, 0.38, 0.10)
            mask[:, j] = rng.random(N_ROWS) < probs
        mask[:, 0] = rng.random(N_ROWS) < 0.10

    # Ensure no all-missing rows
    for i in range(N_ROWS):
        if mask[i].all():
            mask[i, 0] = False
    return X, mask


def impute_mean(X_obs, mask):
    out = X_obs.copy()
    for j in range(X_obs.shape[1]):
        obs = X_obs[~mask[:, j], j]
        out[mask[:, j], j] = float(np.mean(obs)) if len(obs) else 0.0
    return out


def impute_median(X_obs, mask):
    out = X_obs.copy()
    for j in range(X_obs.shape[1]):
        obs = X_obs[~mask[:, j], j]
        out[mask[:, j], j] = float(np.median(obs)) if len(obs) else 0.0
    return out


def impute_knn(X_obs, mask, k: int = 5):
    base = impute_mean(X_obs, mask)
    mu = np.mean(base, axis=0)
    sd = np.std(base, axis=0) + 1e-8
    Z = (X_obs - mu) / sd
    out = base.copy()
    n, d = X_obs.shape
    for i in range(n):
        if not mask[i].any():
            continue
        for j in range(d):
            if not mask[i, j]:
                continue
            cand = np.where(~mask[:, j])[0]
            # Distance over mutually observed columns != j
            dists = []
            for r in cand:
                shared = (~mask[i]) & (~mask[r])
                shared[j] = False
                if shared.any():
                    dist = float(np.mean((Z[i, shared] - Z[r, shared]) ** 2))
                else:
                    dist = 1e6
                dists.append((dist, X_obs[r, j]))
            dists.sort(key=lambda x: x[0])
            top = dists[:k]
            w_sum, val_sum = 0.0, 0.0
            for dist, val in top:
                w = 1.0 / (math.sqrt(dist) + 1e-3)
                w_sum += w
                val_sum += w * val
            out[i, j] = val_sum / w_sum
    return out


def impute_mice_ridge(X_obs, mask, n_iter: int = 5, lam: float = 1e-2):
    out = impute_mean(X_obs, mask)
    n, d = X_obs.shape
    for _ in range(n_iter):
        for j in range(d):
            miss = mask[:, j]
            if not miss.any():
                continue
            obs = ~miss
            other = [c for c in range(d) if c != j]
            A = np.column_stack([np.ones(int(obs.sum())), out[obs][:, other]])
            y = out[obs, j]
            reg = np.eye(A.shape[1]) * lam
            reg[0, 0] = 0.0
            w = np.linalg.solve(A.T @ A + reg, A.T @ y)
            A_miss = np.column_stack([np.ones(int(miss.sum())), out[miss][:, other]])
            out[miss, j] = A_miss @ w
    return out


def eval_rmse(X_true, X_imp, mask) -> float:
    diff = X_imp[mask] - X_true[mask]
    return float(np.sqrt(np.mean(diff ** 2)))


def run_self_test() -> int:
    X, mask = gen_dataset("mcar_linear", 2801)
    X_obs = X.copy()
    X_obs[mask] = np.nan
    for fn in (impute_mean, impute_median, impute_knn, impute_mice_ridge):
        imp = fn(X_obs, mask)
        assert np.isfinite(imp).all()
        assert np.allclose(imp[~mask], X[~mask])
    print("[PASS] P11 imputation self-test passed (all 4 methods preserve observed entries & produce finite values).")
    return 0


def run_benchmark():
    algos = [
        ("Mean", impute_mean),
        ("Median", impute_median),
        ("kNN", impute_knn),
        ("MICE_Ridge", impute_mice_ridge),
    ]
    regimes = ["mcar_linear", "mar_skewed"]
    summary = {r: {} for r in regimes}
    for r in regimes:
        for name, fn in algos:
            rmses = []
            for sd in SEEDS:
                X, mask = gen_dataset(r, sd)
                X_obs = X.copy()
                X_obs[mask] = np.nan
                imp = fn(X_obs, mask)
                rmses.append(eval_rmse(X, imp, mask))
            summary[r][name] = {
                "rmse_mean": round(statistics.mean(rmses), 4),
                "rmse_std": round(statistics.stdev(rmses), 4),
            }

    m_mean = summary["mcar_linear"]["Mean"]["rmse_mean"]
    m_mice = summary["mcar_linear"]["MICE_Ridge"]["rmse_mean"]
    m_knn = summary["mcar_linear"]["kNN"]["rmse_mean"]
    red_mice = (m_mean - m_mice) / m_mean * 100.0
    red_knn = (m_mean - m_knn) / m_mean * 100.0

    h1 = red_mice >= 30.0
    h2 = red_knn >= 20.0
    h3 = summary["mar_skewed"]["MICE_Ridge"]["rmse_mean"] < summary["mar_skewed"]["Median"]["rmse_mean"]

    verdict = "成立 (Supported)" if (h1 and h2 and h3) else ("部分成立 (Partially Supported)" if (h1 or h2 or h3) else "已否证 (Falsified)")
    res = {
        "batch_id": "20261230-gem-28c5",
        "project_id": "imputation-mean-median-knn-mice-lab--gem28c5--p11",
        "seeds": SEEDS,
        "summary": summary,
        "hypothesis_checks": {
            "H1_mice_mcar_reduction_pct": round(red_mice, 2),
            "H1_pass": h1,
            "H2_knn_mcar_reduction_pct": round(red_knn, 2),
            "H2_pass": h2,
            "H3_mice_vs_median_mar_skewed": [
                summary["mar_skewed"]["MICE_Ridge"]["rmse_mean"],
                summary["mar_skewed"]["Median"]["rmse_mean"],
            ],
            "H3_pass": h3,
        },
        "official_verdict": verdict,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    names = [a[0] for a in algos]
    colors = ["#64748b", "#f59e0b", "#38bdf8", "#10b981"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    for ax, r, title in zip(axes, regimes, ["MCAR Linear Correlated (20% Missing)", "MAR Nonlinear + Heavy Outliers"]):
        vals = [summary[r][n]["rmse_mean"] for n in names]
        stds = [summary[r][n]["rmse_std"] for n in names]
        bars = ax.bar(names, vals, yerr=stds, capsize=4, color=colors, edgecolor="#0f172a")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Missing-Entry RMSE (Lower is Better)")
        ax.grid(axis="y", alpha=0.3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + max(vals) * 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("Missing Data Imputation Benchmark (12 Seeds, N=180, D=5)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"[P11] Verdict={verdict} | H1={h1} ({red_mice:.1f}%) H2={h2} ({red_knn:.1f}%) H3={h3}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(run_self_test())
    run_benchmark()
