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


def solve_als(M_obs: np.ndarray, mask: np.ndarray, rank: int, lam: float = 0.08, n_iter: int = 25, seed: int = 0) -> np.ndarray:
    m, n = M_obs.shape
    rng = np.random.default_rng(seed)
    U = rng.normal(0.0, 0.2, size=(m, rank))
    V = rng.normal(0.0, 0.2, size=(n, rank))
    eye = lam * np.eye(rank)
    for _ in range(n_iter):
        for i in range(m):
            idx = mask[i]
            if not np.any(idx):
                continue
            Vi = V[idx]
            U[i] = np.linalg.solve(Vi.T @ Vi + eye, Vi.T @ M_obs[i, idx])
        for j in range(n):
            idx = mask[:, j]
            if not np.any(idx):
                continue
            Uj = U[idx]
            V[j] = np.linalg.solve(Uj.T @ Uj + eye, Uj.T @ M_obs[idx, j])
    return U @ V.T


def solve_svt(M_obs: np.ndarray, mask: np.ndarray, tau: float = 0.6, delta: float = 1.2, n_iter: int = 90) -> np.ndarray:
    # Proximal nuclear-norm SVT (Soft-Impute / Cai-Candes-Shen fixed-point iteration)
    X = np.zeros_like(M_obs)
    obs_vals = M_obs * mask
    for _ in range(n_iter):
        Z = X + delta * (obs_vals - X * mask)
        U, s, Vt = np.linalg.svd(Z, full_matrices=False)
        s_shrunk = np.maximum(s - tau, 0.0)
        X = (U * s_shrunk) @ Vt
    return X


def solve_sgd(M_obs: np.ndarray, mask: np.ndarray, rank: int, lr: float = 0.04, lam: float = 0.05, n_epochs: int = 60, seed: int = 0) -> np.ndarray:
    m, n = M_obs.shape
    rng = np.random.default_rng(seed)
    U = rng.normal(0.0, 0.15, size=(m, rank))
    V = rng.normal(0.0, 0.15, size=(n, rank))
    rows, cols = np.where(mask)
    vals = M_obs[rows, cols]
    order = np.arange(len(rows))
    for ep in range(n_epochs):
        rng.shuffle(order)
        step = lr / (1.0 + 0.02 * ep)
        for k in order:
            i, j, y = rows[k], cols[k], vals[k]
            err = y - float(np.dot(U[i], V[j]))
            u_old = U[i].copy()
            U[i] += step * (err * V[j] - lam * U[i])
            V[j] += step * (err * u_old - lam * V[j])
    return U @ V.T


def solve_iht(M_obs: np.ndarray, mask: np.ndarray, rank: int, step: float = 1.2, n_iter: int = 70) -> np.ndarray:
    X = np.zeros_like(M_obs)
    obs_vals = M_obs * mask
    for _ in range(n_iter):
        grad = (X * mask - obs_vals)
        Z = X - step * grad
        U, s, Vt = np.linalg.svd(Z, full_matrices=False)
        X = (U[:, :rank] * s[:rank]) @ Vt[:rank, :]
    return X


def eval_test_rel_rmse(M_true: np.ndarray, X_hat: np.ndarray, mask: np.ndarray) -> float:
    unobs = ~mask
    num = np.linalg.norm((M_true - X_hat)[unobs])
    den = np.linalg.norm(M_true[unobs]) + 1e-12
    return float(num / den)


def run_benchmark(seeds=(11, 23, 37, 53, 71)):
    m, n, rank = 48, 48, 4
    obs_rates = [0.25, 0.40, 0.55, 0.70]
    noise_std = 0.03
    methods = ["ALS", "SVT", "SGD", "IHT"]
    results = {}

    for p in obs_rates:
        key = f"obs_{int(p * 100)}pct"
        stats = {k: {"rel_rmse": [], "ms": []} for k in methods}
        for seed in seeds:
            rng = np.random.default_rng(seed)
            M_true, M_noisy = generate_low_rank_matrix(m, n, rank, noise_std, rng)
            mask = rng.random((m, n)) < p
            M_obs = np.where(mask, M_noisy, 0.0)

            runners = {
                "ALS": lambda: solve_als(M_obs, mask, rank=rank, lam=0.06, n_iter=25, seed=seed),
                "SVT": lambda: solve_svt(M_obs, mask, tau=0.45, delta=1.0, n_iter=90),
                "SGD": lambda: solve_sgd(M_obs, mask, rank=rank, lr=0.045, lam=0.03, n_epochs=65, seed=seed),
                "IHT": lambda: solve_iht(M_obs, mask, rank=rank, step=1.0, n_iter=85),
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
            }
            for k, v in stats.items()
        }
    return results


def plot_results(results: dict, out_png: Path):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), dpi=150)
    methods = ["ALS", "SVT", "SGD", "IHT"]
    colors = {"ALS": "#2563eb", "SVT": "#059669", "SGD": "#d97706", "IHT": "#dc2626"}
    keys = ["obs_25pct", "obs_40pct", "obs_55pct", "obs_70pct"]
    pcts = [25, 40, 55, 70]

    for m in methods:
        means = [results[k][m]["rel_rmse_mean"] for k in keys]
        stds = [results[k][m]["rel_rmse_std"] for k in keys]
        axes[0].errorbar(pcts, means, yerr=stds, marker="o", lw=2.0, capsize=4, label=m, color=colors[m])
    axes[0].set_xlabel("Observed Entry Fraction (%)")
    axes[0].set_ylabel("Unobserved Relative RMSE (lower is better)")
    axes[0].set_title("Matrix Completion Accuracy vs Sampling Density (48x48, r=4)")
    axes[0].grid(alpha=0.3)
    axes[0].legend()

    x = np.arange(len(methods))
    avg_ms = [float(np.mean([results[k][m]["runtime_ms"] for k in keys])) for m in methods]
    bars = axes[1].bar(x, avg_ms, color=[colors[m] for m in methods], alpha=0.9)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(methods)
    axes[1].set_ylabel("Mean Runtime (ms)")
    axes[1].set_title("Average Runtime Across Sampling Densities")
    axes[1].grid(axis="y", alpha=0.3)
    for b, val in zip(bars, avg_ms):
        axes[1].text(b.get_x() + b.get_width() / 2, val + max(avg_ms) * 0.02, f"{val:.1f} ms", ha="center", fontsize=9)

    fig.suptitle("Low-Rank Matrix Completion Benchmark: ALS vs SVT vs SGD vs IHT (5 seeds)", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"matrix_shape": [48, 48], "rank": 4, "noise_std": 0.03, "regimes": results}, f, indent=2)
    plot_results(results, root / "assets" / "benchmark.png")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
