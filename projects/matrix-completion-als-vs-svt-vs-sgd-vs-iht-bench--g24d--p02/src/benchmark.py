import json, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_low_rank_matrix(m: int, n: int, rank: int, noise_std: float, rng: np.random.Generator):
    U = rng.normal(0.0, 1.0 / np.sqrt(rank), size=(m, rank))
    V = rng.normal(0.0, 1.0 / np.sqrt(rank), size=(n, rank))
    M_true = U @ V.T
    M_noisy = M_true + rng.normal(0.0, noise_std, size=(m, n))
    return M_true, M_noisy


def solve_als(M_obs: np.ndarray, mask: np.ndarray, rank: int, lam: float = 0.06, n_iter: int = 25, seed: int = 0) -> np.ndarray:
    m, n = M_obs.shape
    rank = min(rank, min(m, n))
    rng = np.random.default_rng(seed)
    U = rng.normal(0.0, 0.2, size=(m, rank))
    V = rng.normal(0.0, 0.2, size=(n, rank))
    eye = lam * np.eye(rank)
    for _ in range(n_iter):
        for i in range(m):
            idx = mask[i]
            if not np.any(idx):
                U[i] = 0.0
                continue
            Vi = V[idx]
            U[i] = np.linalg.solve(Vi.T @ Vi + eye, Vi.T @ M_obs[i, idx])
        for j in range(n):
            idx = mask[:, j]
            if not np.any(idx):
                V[j] = 0.0
                continue
            Uj = U[idx]
            V[j] = np.linalg.solve(Uj.T @ Uj + eye, Uj.T @ M_obs[idx, j])
    return U @ V.T


def solve_svt(M_obs: np.ndarray, mask: np.ndarray, tau: float = 0.45, delta: float = 1.0, n_iter: int = 90) -> np.ndarray:
    # Cai-Candes-Shen (2010) dual-ascent Singular Value Thresholding (SVT)
    if not (0.0 < delta < 2.0):
        raise ValueError("delta must be in (0, 2) for stability")
    Y = np.zeros_like(M_obs)
    X = np.zeros_like(M_obs)
    obs_vals = M_obs * mask
    for _ in range(n_iter):
        U, s, Vt = np.linalg.svd(Y, full_matrices=False)
        s_shrunk = np.maximum(s - tau, 0.0)
        X = (U * s_shrunk) @ Vt
        Y = Y + delta * (obs_vals - X * mask)
    return X


def solve_soft_impute(M_obs: np.ndarray, mask: np.ndarray, tau: float = 0.45, n_iter: int = 90) -> np.ndarray:
    # Mazumder-Hastie-Tibshirani (2010) Soft-Impute / Proximal-IST
    X = np.zeros_like(M_obs)
    obs_vals = M_obs * mask
    for _ in range(n_iter):
        Z = obs_vals + X * (~mask)
        U, s, Vt = np.linalg.svd(Z, full_matrices=False)
        s_shrunk = np.maximum(s - tau, 0.0)
        X = (U * s_shrunk) @ Vt
    return X


def solve_sgd(M_obs: np.ndarray, mask: np.ndarray, rank: int, lr: float = 0.12, lam: float = 0.03, n_epochs: int = 80, seed: int = 0) -> np.ndarray:
    # Vectorized mini-batch SGD on factor matrices (eliminates pure-Python scalar overhead)
    m, n = M_obs.shape
    rank = min(rank, min(m, n))
    rng = np.random.default_rng(seed)
    U = rng.normal(0.0, 0.15, size=(m, rank))
    V = rng.normal(0.0, 0.15, size=(n, rank))
    obs_vals = M_obs * mask
    for ep in range(n_epochs):
        step = lr / (1.0 + 0.015 * ep)
        E = (U @ V.T - obs_vals) * mask
        grad_U = E @ V + lam * U
        grad_V = E.T @ U + lam * V
        U -= step * grad_U
        V -= step * grad_V
    return U @ V.T


def solve_iht(M_obs: np.ndarray, mask: np.ndarray, rank: int, step: float = 1.0, n_iter: int = 90) -> np.ndarray:
    m, n = M_obs.shape
    rank = min(rank, min(m, n))
    X = np.zeros_like(M_obs)
    obs_vals = M_obs * mask
    for _ in range(n_iter):
        Z = X - step * (X * mask - obs_vals)
        U, s, Vt = np.linalg.svd(Z, full_matrices=False)
        X = (U[:, :rank] * s[:rank]) @ Vt[:rank, :]
    return X


def eval_test_rel_rmse(M_true: np.ndarray, X_hat: np.ndarray, mask: np.ndarray) -> float:
    unobs = ~mask
    return float(np.linalg.norm((M_true - X_hat)[unobs]) / (np.linalg.norm(M_true[unobs]) + 1e-12))


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139)):
    m, n, rank = 48, 48, 4
    obs_rates = [0.25, 0.40, 0.55, 0.70]
    noise_std = 0.03
    methods = ["ALS", "Soft-Impute", "SGD-Batch", "IHT"]
    results = {}

    for p in obs_rates:
        key = f"obs_{int(p * 100)}pct"
        # Density-scaled shrinkage for nuclear-norm Soft-Impute
        tau_p = 0.22 * (1.0 / np.sqrt(p))
        stats = {k: {"rel_rmse": [], "ms": []} for k in methods}
        for seed in seeds:
            rng = np.random.default_rng(seed)
            M_true, M_noisy = generate_low_rank_matrix(m, n, rank, noise_std, rng)
            mask = rng.random((m, n)) < p
            M_obs = np.where(mask, M_noisy, 0.0)

            runners = {
                "ALS": lambda: solve_als(M_obs, mask, rank=rank, lam=0.06, n_iter=25, seed=seed),
                "Soft-Impute": lambda: solve_soft_impute(M_obs, mask, tau=tau_p, n_iter=100),
                "SGD-Batch": lambda: solve_sgd(M_obs, mask, rank=rank, lr=0.05, lam=0.03, n_epochs=180, seed=seed),
                "IHT": lambda: solve_iht(M_obs, mask, rank=rank, step=1.0, n_iter=90),
            }
            for k, fn in runners.items():
                t0 = time.perf_counter()
                X_hat = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                stats[k]["rel_rmse"].append(eval_test_rel_rmse(M_true, X_hat, mask))
                stats[k]["ms"].append(dt_ms)

        results[key] = {
            k: {
                "rel_rmse_mean": round(float(np.mean(v["rel_rmse"])), 4),
                "rel_rmse_std": round(float(np.std(v["rel_rmse"])), 4),
                "runtime_ms": round(float(np.mean(v["ms"])), 2),
                "runtime_median_ms": round(float(np.median(v["ms"])), 2),
            }
            for k, v in stats.items()
        }
    return results, list(seeds)


def plot_results(results: dict, n_seeds: int, out_png: Path):
    colors = {"ALS": "#0072B2", "Soft-Impute": "#009E73", "SGD-Batch": "#E69F00", "IHT": "#D55E00"}
    markers = {"ALS": "o", "Soft-Impute": "s", "SGD-Batch": "^", "IHT": "D"}
    methods = ["ALS", "Soft-Impute", "SGD-Batch", "IHT"]
    keys = ["obs_25pct", "obs_40pct", "obs_55pct", "obs_70pct"]
    pcts = np.array([25, 40, 55, 70], dtype=float)
    dodge = {"ALS": -0.9, "Soft-Impute": -0.3, "SGD-Batch": 0.3, "IHT": 0.9}

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2), dpi=150)

    for m in methods:
        means = [results[k][m]["rel_rmse_mean"] for k in keys]
        stds = [results[k][m]["rel_rmse_std"] for k in keys]
        axes[0].errorbar(pcts + dodge[m], means, yerr=stds, marker=markers[m], lw=2.0, capsize=3.5, label=m, color=colors[m])
    axes[0].set_xticks([25, 40, 55, 70])
    axes[0].set_xlim(21.5, 73.5)
    axes[0].set_xlabel("Observed Entry Fraction (%)")
    axes[0].set_ylabel("Unobserved Relative RMSE (lower is better)")
    axes[0].set_title(f"Accuracy vs. Sampling Density (48×48, r=4, mean ± 1 SD, n={n_seeds})")
    axes[0].grid(alpha=0.3)

    for m in methods:
        med_ms = [results[k][m]["runtime_median_ms"] for k in keys]
        axes[1].plot(pcts, med_ms, marker=markers[m], lw=2.0, label=m, color=colors[m])
    axes[1].set_yscale("log")
    axes[1].set_xticks([25, 40, 55, 70])
    axes[1].set_xlim(21.5, 73.5)
    axes[1].set_xlabel("Observed Entry Fraction (%)")
    axes[1].set_ylabel("Median Runtime (ms, log scale)")
    axes[1].set_title("Runtime Scaling vs. Sampling Density (Vectorized)")
    axes[1].grid(True, which="both", alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=True)
    fig.suptitle("Low-Rank Matrix Completion Benchmark V2: ALS vs Soft-Impute vs Vectorized SGD vs IHT", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"version": "V2", "matrix_shape": [48, 48], "rank": 4, "noise_std": 0.03, "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, len(seeds), root / "assets" / "benchmark.png")
    print("P02 V2 done")


if __name__ == "__main__":
    main()
