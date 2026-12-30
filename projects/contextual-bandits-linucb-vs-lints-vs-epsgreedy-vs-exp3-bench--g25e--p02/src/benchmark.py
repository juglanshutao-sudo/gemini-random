"""Contextual Bandits Benchmark (V2): LinUCB vs D-LinUCB vs Cholesky LinTS vs EXP3."""
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def generate_env(T: int, K: int, d: int, sigma: float, drift_step: int | None, rng: np.random.Generator):
    theta1 = rng.normal(0, 1.0, size=d)
    theta1 /= np.linalg.norm(theta1)
    theta2 = -theta1.copy() if drift_step is not None else theta1.copy()

    contexts = rng.normal(0, 1.0, size=(T, K, d))
    contexts /= np.maximum(np.linalg.norm(contexts, axis=2, keepdims=True), 1e-8)

    true_means = np.empty((T, K), dtype=np.float64)
    for t in range(T):
        th = theta1 if (drift_step is None or t < drift_step) else theta2
        true_means[t] = 0.5 + 0.4 * (contexts[t] @ th)

    # V2 Fix (R1/R2 P0): Unclipped Gaussian rewards so E[r | x] == true_means exactly
    rewards = true_means + rng.normal(0, sigma, size=(T, K))
    opt_means = np.max(true_means, axis=1)
    return contexts, rewards, true_means, opt_means


def run_linucb(contexts, rewards, true_means, opt_means, alpha: float = 0.8, lam: float = 1.0):
    T, K, d = contexts.shape
    A_inv = np.eye(d) / lam
    b = np.zeros(d)
    regret = np.zeros(T)
    cum = 0.0
    for t in range(T):
        theta_hat = A_inv @ b
        X = contexts[t]
        means = X @ theta_hat
        unc = np.sqrt(np.maximum(np.sum((X @ A_inv) * X, axis=1), 0.0))
        a = int(np.argmax(means + alpha * unc))
        cum += opt_means[t] - true_means[t, a]
        regret[t] = cum
        x = X[a]
        Ax = A_inv @ x
        A_inv -= np.outer(Ax, Ax) / (1.0 + float(x @ Ax))
        A_inv = 0.5 * (A_inv + A_inv.T)
        b += rewards[t, a] * x
    return regret


def run_d_linucb(contexts, rewards, true_means, opt_means, gamma: float = 0.985, alpha: float = 0.8, lam: float = 1.0):
    """V2 Addition (R1 P0): Discounted LinUCB for non-stationary preference drift."""
    T, K, d = contexts.shape
    V = lam * np.eye(d)
    b = np.zeros(d)
    regret = np.zeros(T)
    cum = 0.0
    for t in range(T):
        V_inv = np.linalg.inv(V)
        theta_hat = V_inv @ b
        X = contexts[t]
        means = X @ theta_hat
        unc = np.sqrt(np.maximum(np.sum((X @ V_inv) * X, axis=1), 0.0))
        a = int(np.argmax(means + alpha * unc))
        cum += opt_means[t] - true_means[t, a]
        regret[t] = cum
        x = X[a]
        V = gamma * V + (1.0 - gamma) * lam * np.eye(d) + np.outer(x, x)
        b = gamma * b + rewards[t, a] * x
    return regret


def run_lints(contexts, rewards, true_means, opt_means, v: float, lam: float, rng: np.random.Generator):
    """V2 Fix (R1/R2 P1): Cholesky sampling + noise-calibrated exploration scale v."""
    T, K, d = contexts.shape
    A_inv = np.eye(d) / lam
    b = np.zeros(d)
    regret = np.zeros(T)
    cum = 0.0
    for t in range(T):
        theta_hat = A_inv @ b
        cov = 0.5 * (A_inv + A_inv.T) + 1e-9 * np.eye(d)
        L = np.linalg.cholesky(cov)
        theta_tilde = theta_hat + v * (L @ rng.standard_normal(d))
        X = contexts[t]
        a = int(np.argmax(X @ theta_tilde))
        cum += opt_means[t] - true_means[t, a]
        regret[t] = cum
        x = X[a]
        Ax = A_inv @ x
        A_inv -= np.outer(Ax, Ax) / (1.0 + float(x @ Ax))
        A_inv = 0.5 * (A_inv + A_inv.T)
        b += rewards[t, a] * x
    return regret


def run_exp3(contexts, rewards, true_means, opt_means, gamma: float, rng: np.random.Generator):
    """Context-free adversarial reference baseline with bounded reward scaling."""
    T, K, _ = contexts.shape
    log_w = np.zeros(K)
    regret = np.zeros(T)
    cum = 0.0
    for t in range(T):
        w = np.exp(log_w - np.max(log_w))
        probs = (1.0 - gamma) * (w / np.sum(w)) + gamma / K
        a = int(rng.choice(K, p=probs))
        cum += opt_means[t] - true_means[t, a]
        regret[t] = cum
        r_scaled = float(np.clip((rewards[t, a] + 1.0) / 3.0, 0.0, 1.0))
        log_w[a] += (gamma / K) * (r_scaled / max(probs[a], 1e-9))
    return regret


def run_benchmark():
    T, K, d, n_seeds = 600, 8, 6, 20
    regimes = {
        "stationary_low_noise": {"sigma": 0.1, "drift": None},
        "high_noise": {"sigma": 0.5, "drift": None},
        "abrupt_drift": {"sigma": 0.1, "drift": 300},
    }
    algos = ["LinUCB", "D-LinUCB", "LinTS", "EXP3 (Context-Free)"]
    summary = {}
    curves = {}

    for rname, cfg in regimes.items():
        all_reg = {a: [] for a in algos}
        all_ms = {a: [] for a in algos}
        sigma = cfg["sigma"]
        v_ts = max(0.25, 0.65 * sigma)

        for s in range(n_seeds):
            ss = np.random.SeedSequence(1000 + s)
            env_rng, ts_rng, exp_rng = [np.random.default_rng(c) for c in ss.spawn(3)]
            ctx, rew, tmeans, omeans = generate_env(T, K, d, sigma, cfg["drift"], env_rng)
            runners = {
                "LinUCB": lambda: run_linucb(ctx, rew, tmeans, omeans, alpha=0.8),
                "D-LinUCB": lambda: run_d_linucb(ctx, rew, tmeans, omeans, gamma=0.985, alpha=0.8),
                "LinTS": lambda: run_lints(ctx, rew, tmeans, omeans, v=v_ts, lam=1.0, rng=ts_rng),
                "EXP3 (Context-Free)": lambda: run_exp3(ctx, rew, tmeans, omeans, gamma=0.12, rng=exp_rng),
            }
            for aname, fn in runners.items():
                t0 = time.perf_counter_ns()
                reg = fn()
                all_ms[aname].append((time.perf_counter_ns() - t0) / 1e6)
                all_reg[aname].append(reg)

        summary[rname] = {"sigma": sigma, "drift_step": cfg["drift"], "algos": {}}
        curves[rname] = {}
        for aname in algos:
            arr = np.array(all_reg[aname])
            finals = arr[:, -1]
            curves[rname][aname] = {
                "median": np.median(arr, axis=0),
                "q25": np.percentile(arr, 25, axis=0),
                "q75": np.percentile(arr, 75, axis=0),
            }
            summary[rname]["algos"][aname] = {
                "final_regret_mean": round(float(np.mean(finals)), 3),
                "final_regret_std_ddof1": round(float(np.std(finals, ddof=1)), 3),
                "final_regret_median": round(float(np.median(finals)), 3),
                "final_regret_iqr": round(float(np.percentile(finals, 75) - np.percentile(finals, 25)), 3),
                "runtime_median_ms": round(float(np.median(all_ms[aname])), 3),
                "runtime_iqr_ms": round(float(np.percentile(all_ms[aname], 75) - np.percentile(all_ms[aname], 25)), 3),
            }
    return {"T": T, "K": K, "d": d, "n_seeds": n_seeds, "regimes": summary}, curves


def plot_results(metrics: dict, curves: dict, out_png: Path):
    colors = {
        "LinUCB": "#0072B2",
        "D-LinUCB": "#CC79A7",
        "LinTS": "#009E73",
        "EXP3 (Context-Free)": "#D55E00",
    }
    titles = {
        "stationary_low_noise": r"Stationary ($\sigma=0.1$, no drift)",
        "high_noise": r"High Reward Noise ($\sigma=0.5$, no drift)",
        "abrupt_drift": r"Abrupt Drift ($\theta \to -\theta$ at $t=300$, $\sigma=0.1$)",
    }
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.2), dpi=150)
    t = np.arange(1, metrics["T"] + 1)

    for ax, (rname, rdata) in zip(axes, curves.items()):
        for aname, cdata in rdata.items():
            ax.plot(t, cdata["median"], lw=2.2, color=colors[aname], label=aname)
            ax.fill_between(t, cdata["q25"], cdata["q75"], color=colors[aname], alpha=0.16)
        if rname == "abrupt_drift":
            ax.axvline(300, color="#333333", ls="--", lw=1.2)
            ax.text(308, ax.get_ylim()[1] * 0.88, "Drift t=300", fontsize=8.5, color="#333333")
        ax.set_title(titles[rname], fontsize=10.5)
        ax.set_xlabel("Round $t$")
        ax.set_ylabel("Cumulative Pseudo-Regret $R(t)$")
        ax.grid(True, alpha=0.3)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.94), ncol=4, frameon=True)
    fig.suptitle(f"Contextual Bandits Benchmark (T={metrics['T']}, K={metrics['K']}, d={metrics['d']}, median & IQR, {metrics['n_seeds']} seeds)", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    metrics, curves = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    plot_results(metrics, curves, root / "assets" / "benchmark.png")
    print("P02 V2 done")


if __name__ == "__main__":
    main()
