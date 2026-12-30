import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_bandit_env(T: int, K: int, d: int, regime: str, rng: np.random.Generator):
    X = rng.normal(0.0, 1.0, size=(T, K, d))
    X /= np.maximum(np.linalg.norm(X, axis=2, keepdims=True), 1e-8)
    theta1 = rng.normal(0.0, 1.0, size=d)
    theta1 /= np.linalg.norm(theta1)
    if regime == "stationary_low_noise":
        means = np.einsum("tkd,d->tk", X, theta1)
        noise = rng.normal(0.0, 0.1, size=(T, K))
    elif regime == "high_noise":
        means = np.einsum("tkd,d->tk", X, theta1)
        noise = rng.normal(0.0, 0.5, size=(T, K))
    elif regime == "abrupt_drift":
        theta2 = -theta1 + 0.5 * rng.normal(0.0, 1.0, size=d)
        theta2 /= np.linalg.norm(theta2)
        means = np.zeros((T, K))
        means[: T // 2] = np.einsum("tkd,d->tk", X[: T // 2], theta1)
        means[T // 2 :] = np.einsum("tkd,d->tk", X[T // 2 :], theta2)
        noise = rng.normal(0.0, 0.15, size=(T, K))
    else:
        raise ValueError(f"Unknown regime: {regime}")
    rewards = np.clip(0.5 + 0.4 * means + noise, 0.0, 1.0)
    opt_means = np.max(0.5 + 0.4 * means, axis=1)
    true_means = 0.5 + 0.4 * means
    return X, rewards, true_means, opt_means


def run_linucb(X, rewards, true_means, alpha: float = 0.8, lam: float = 1.0):
    T, K, d = X.shape
    A_inv = (1.0 / lam) * np.eye(d)
    b = np.zeros(d)
    chosen_means = np.zeros(T)
    for t in range(T):
        theta_hat = A_inv @ b
        Xt = X[t]
        preds = Xt @ theta_hat
        # Vectorized quadratic form x^T A^{-1} x
        unc = np.sqrt(np.maximum(np.sum((Xt @ A_inv) * Xt, axis=1), 0.0))
        a = int(np.argmax(preds + alpha * unc))
        chosen_means[t] = true_means[t, a]
        x = Xt[a]
        r = rewards[t, a]
        # Sherman-Morrison rank-1 inverse update
        Ax = A_inv @ x
        A_inv -= np.outer(Ax, Ax) / (1.0 + float(np.dot(x, Ax)))
        b += r * x
    return chosen_means


def run_lints(X, rewards, true_means, v: float = 0.25, lam: float = 1.0, seed: int = 0):
    T, K, d = X.shape
    rng = np.random.default_rng(seed)
    A_inv = (1.0 / lam) * np.eye(d)
    b = np.zeros(d)
    chosen_means = np.zeros(T)
    for t in range(T):
        mu = A_inv @ b
        cov = (v * v) * A_inv
        theta_s = rng.multivariate_normal(mu, 0.5 * (cov + cov.T))
        a = int(np.argmax(X[t] @ theta_s))
        chosen_means[t] = true_means[t, a]
        x = X[t, a]
        r = rewards[t, a]
        Ax = A_inv @ x
        A_inv -= np.outer(Ax, Ax) / (1.0 + float(np.dot(x, Ax)))
        b += r * x
    return chosen_means


def run_eps_greedy_ridge(X, rewards, true_means, eps0: float = 0.15, lam: float = 1.0, seed: int = 0):
    T, K, d = X.shape
    rng = np.random.default_rng(seed)
    A_inv = (1.0 / lam) * np.eye(d)
    b = np.zeros(d)
    chosen_means = np.zeros(T)
    for t in range(T):
        eps = eps0 / math.sqrt(1.0 + 0.02 * t)
        if rng.random() < eps:
            a = int(rng.integers(0, K))
        else:
            a = int(np.argmax(X[t] @ (A_inv @ b)))
        chosen_means[t] = true_means[t, a]
        x = X[t, a]
        r = rewards[t, a]
        Ax = A_inv @ x
        A_inv -= np.outer(Ax, Ax) / (1.0 + float(np.dot(x, Ax)))
        b += r * x
    return chosen_means


def run_exp3(X, rewards, true_means, gamma: float = 0.12, seed: int = 0):
    # Context-blind adversarial baseline EXP3 (Auer et al. 2002)
    T, K, _ = X.shape
    rng = np.random.default_rng(seed)
    log_w = np.zeros(K)
    chosen_means = np.zeros(T)
    for t in range(T):
        m = np.max(log_w)
        w = np.exp(log_w - m)
        p = (1.0 - gamma) * (w / np.sum(w)) + (gamma / K)
        a = int(rng.choice(K, p=p))
        chosen_means[t] = true_means[t, a]
        r_hat = rewards[t, a] / p[a]
        log_w[a] += (gamma / K) * r_hat
    return chosen_means


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139), T: int = 600, K: int = 8, d: int = 6):
    regimes = ["stationary_low_noise", "high_noise", "abrupt_drift"]
    methods = ["LinUCB", "LinTS", "Eps-Greedy-Ridge", "EXP3"]
    results = {}
    trajectories = {}

    for reg in regimes:
        stats = {m: {"regret": [], "ms": [], "traj": []} for m in methods}
        for seed in seeds:
            rng = np.random.default_rng(seed)
            X, rewards, true_means, opt_means = generate_bandit_env(T, K, d, reg, rng)
            runners = {
                "LinUCB": lambda: run_linucb(X, rewards, true_means, alpha=0.8),
                "LinTS": lambda: run_lints(X, rewards, true_means, v=0.25, seed=seed),
                "Eps-Greedy-Ridge": lambda: run_eps_greedy_ridge(X, rewards, true_means, eps0=0.15, seed=seed),
                "EXP3": lambda: run_exp3(X, rewards, true_means, gamma=0.12, seed=seed),
            }
            for m, fn in runners.items():
                t0 = time.perf_counter()
                cm = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cum_reg = np.cumsum(opt_means - cm)
                stats[m]["regret"].append(float(cum_reg[-1]))
                stats[m]["ms"].append(dt_ms)
                stats[m]["traj"].append(cum_reg)

        results[reg] = {
            m: {
                "final_regret_mean": round(float(np.mean(v["regret"])), 3),
                "final_regret_std": round(float(np.std(v["regret"])), 3),
                "runtime_median_ms": round(float(np.median(v["ms"])), 2),
            }
            for m, v in stats.items()
        }
        trajectories[reg] = {m: (np.mean(v["traj"], axis=0), np.std(v["traj"], axis=0)) for m, v in stats.items()}
    return results, trajectories, list(seeds)


def plot_results(results: dict, trajectories: dict, n_seeds: int, out_png: Path):
    colors = {"LinUCB": "#0072B2", "LinTS": "#009E73", "Eps-Greedy-Ridge": "#E69F00", "EXP3": "#D55E00"}
    methods = ["LinUCB", "LinTS", "Eps-Greedy-Ridge", "EXP3"]
    regs = ["stationary_low_noise", "high_noise", "abrupt_drift"]
    titles = {"stationary_low_noise": "Stationary (Low Noise)", "high_noise": "High Reward Noise (σ=0.5)", "abrupt_drift": "Abrupt Preference Drift (t=300)"}

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), dpi=150)
    t = np.arange(len(trajectories[regs[0]]["LinUCB"][0]))
    for ax, reg in zip(axes, regs):
        if reg == "abrupt_drift":
            ax.axvline(300, color="#111827", ls="--", lw=1.0)
        for m in methods:
            mu, sd = trajectories[reg][m]
            ax.plot(t, mu, lw=2.0, color=colors[m], label=m)
            ax.fill_between(t, mu - sd, mu + sd, color=colors[m], alpha=0.14)
        ax.set_xlabel("Round t")
        ax.set_ylabel("Cumulative Pseudo-Regret R(t)")
        ax.set_title(titles[reg])
        ax.grid(alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, frameon=True)
    fig.suptitle(f"Contextual Bandits Benchmark (T=600, K=8, d=6, mean ± 1 SD, n={n_seeds} seeds)", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    results, trajectories, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"T": 600, "K": 8, "d": 6, "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(results, trajectories, len(seeds), root / "assets" / "benchmark.png")
    print("P02 done")


if __name__ == "__main__":
    main()
