#!/usr/bin/env python3
"""Batch 39 P15 Exploratory R&D: 2D Multimodal Black-Box Bayesian Optimization (V3 Hardened).

Compares GP-EI (Expected Improvement), GP-UCB (beta=2.0), GP-PI (standardized xi=0.01),
and Random Search on randomized shifted 2D Branin-Hoo functions (budget=25 evals: 5 init + 20 BO)
across 12 seeds (3901..3912).
V3 fixes: exact continuous analytical global minimum f_star=0.39788736 (eliminating discrete grid
leakage), shared 40x40 candidate pool X_grid for all 4 methods including Random Search, and
standardized xi = 0.01 * y_std.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3901, 3913))
T_CRIT_DF11 = 2.201
BRANIN_GLOBAL_MIN = 0.39788735772973816
VERDICT_EN = {
    "成立": "SUPPORTED",
    "有条件成立": "CONDITIONALLY SUPPORTED",
    "部分成立": "PARTIALLY SUPPORTED",
    "已否证": "FALSIFIED",
}


def norm_pdf(z: np.ndarray) -> np.ndarray:
    return np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)


def norm_cdf(z: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))


def branin_shifted(X: np.ndarray, shift: np.ndarray) -> np.ndarray:
    x1 = X[:, 0] * 15.0 - 5.0 + shift[0]
    x2 = X[:, 1] * 15.0 + shift[1]
    a = 1.0
    b = 5.1 / (4.0 * math.pi * math.pi)
    c = 5.0 / math.pi
    r = 6.0
    s = 10.0
    t = 1.0 / (8.0 * math.pi)
    return a * (x2 - b * x1 * x1 + c * x1 - r) ** 2 + s * (1.0 - t) * np.cos(x1) + s


def rbf_kernel(X1: np.ndarray, X2: np.ndarray, ell: float = 0.22, sf2: float = 1.0) -> np.ndarray:
    sq = np.sum((X1[:, None, :] - X2[None, :, :]) ** 2, axis=2)
    return sf2 * np.exp(-0.5 * sq / (ell * ell))


def gp_predict(X_train: np.ndarray, y_train: np.ndarray, X_cand: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    y_mean = float(np.mean(y_train))
    y_std = float(np.std(y_train)) + 1e-8
    yn = (y_train - y_mean) / y_std
    K = rbf_kernel(X_train, X_train) + 1e-5 * np.eye(len(X_train))
    L = np.linalg.cholesky(K)
    alpha = np.linalg.solve(L.T, np.linalg.solve(L, yn))
    K_s = rbf_kernel(X_train, X_cand)
    mu_n = K_s.T @ alpha
    v = np.linalg.solve(L, K_s)
    var_n = np.maximum(1.0 - np.sum(v * v, axis=0), 1e-10)
    mu = mu_n * y_std + y_mean
    sigma = np.sqrt(var_n) * y_std
    return mu, sigma, y_std


def run_bo(method: str, X_init: np.ndarray, y_init: np.ndarray, shift: np.ndarray,
           X_grid: np.ndarray, n_bo: int, rng: np.random.Generator) -> np.ndarray:
    X = X_init.copy()
    y = y_init.copy()
    best_hist = [float(np.min(y))]
    n_grid = len(X_grid)
    for _ in range(n_bo):
        if method == "random":
            idx = int(rng.integers(0, n_grid))
            x_next = X_grid[idx : idx + 1]
        else:
            mu, sigma, y_std = gp_predict(X, y, X_grid)
            f_best = float(np.min(y))
            xi = 0.01 * y_std  # standardized xi
            if method == "gp_ei":
                imp = f_best - mu - xi
                z = imp / sigma
                acq = imp * norm_cdf(z) + sigma * norm_pdf(z)
            elif method == "gp_ucb":
                acq = -(mu - 2.0 * sigma)
            elif method == "gp_pi":
                z = (f_best - mu - xi) / sigma
                acq = norm_cdf(z)
            else:
                raise ValueError(method)
            idx = int(np.argmax(acq))
            x_next = X_grid[idx : idx + 1]
        y_next = branin_shifted(x_next, shift)
        X = np.vstack([X, x_next])
        y = np.concatenate([y, y_next])
        best_hist.append(float(np.min(y)))
    return np.array(best_hist)


def paired_t_test(a: np.ndarray, b: np.ndarray) -> dict[str, float | bool]:
    diff = b - a  # positive => a has lower regret
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if sd_d <= 1e-15:
        t_stat = float("inf") if mean_d > 0 else (-float("inf") if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / (sd_d / math.sqrt(len(diff)))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11 and mean_d > 0}


def run_benchmark() -> dict:
    methods = ["gp_ei", "gp_ucb", "gp_pi", "random"]
    n_init, n_bo = 5, 20
    g1 = np.linspace(0.0, 1.0, 40)
    xx, yy = np.meshgrid(g1, g1)
    X_grid = np.column_stack([xx.ravel(), yy.ravel()])

    regrets = {m: [] for m in methods}
    log_regrets = {m: [] for m in methods}
    curves = {m: np.zeros((len(SEEDS), n_bo + 1)) for m in methods}

    for idx, seed in enumerate(SEEDS):
        rng = np.random.default_rng(seed)
        shift = rng.uniform(-0.8, 0.8, size=2)
        f_star = BRANIN_GLOBAL_MIN  # Exact continuous global minimum (all 3 minima stay inside shifted domain)
        init_idx = rng.integers(0, len(X_grid), size=n_init)
        X_init = X_grid[init_idx]
        y_init = branin_shifted(X_init, shift)
        for m in methods:
            hist = run_bo(m, X_init, y_init, shift, X_grid, n_bo, np.random.default_rng(seed + 500))
            reg = np.maximum(hist - f_star, 1e-6)
            curves[m][idx] = reg
            regrets[m].append(float(reg[-1]))
            log_regrets[m].append(math.log10(float(reg[-1])))

    ei_log = np.array(log_regrets["gp_ei"])
    tests = {
        b: paired_t_test(ei_log, np.array(log_regrets[b]))
        for b in ("gp_ucb", "gp_pi", "random")
    }
    ucb_vs_rand = paired_t_test(np.array(log_regrets["gp_ucb"]), np.array(log_regrets["random"]))
    pi_vs_rand = paired_t_test(np.array(log_regrets["gp_pi"]), np.array(log_regrets["random"]))

    if tests["random"]["significant"] and tests["gp_ucb"]["significant"] and tests["gp_pi"]["significant"]:
        verdict = "成立"
    elif tests["random"]["significant"] and (tests["gp_ucb"]["significant"] or tests["gp_pi"]["significant"]):
        verdict = "有条件成立"
    elif tests["random"]["significant"]:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": SEEDS,
        "budget": n_init + n_bo,
        "f_star_reference": "exact_continuous_branin_global_min_0.39788736",
        "xi_mode": "standardized_0.01_times_y_std",
        "df": len(SEEDS) - 1,
        "t_crit": T_CRIT_DF11,
        "verdict": verdict,
        "mean_final_regret": {m: float(np.mean(regrets[m])) for m in methods},
        "median_final_regret": {m: float(np.median(regrets[m])) for m in methods},
        "mean_log10_regret": {m: float(np.mean(log_regrets[m])) for m in methods},
        "paired_t_gpei_vs": tests,
        "paired_t_gpucb_vs_random": ucb_vs_rand,
        "paired_t_gppi_vs_random": pi_vs_rand,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)
    palette = {"gp_ei": "#2563eb", "gp_ucb": "#0891b2", "gp_pi": "#d97706", "random": "#dc2626"}
    names = {"gp_ei": "GP-EI", "gp_ucb": "GP-UCB", "gp_pi": "GP-PI", "random": "Random"}
    x_evals = np.arange(n_init, n_init + n_bo + 1)
    for m in methods:
        axes[0].semilogy(x_evals, np.median(curves[m], axis=0), label=names[m], color=palette[m], linewidth=2.0)
    axes[0].set_title("Median Simple Regret vs Evaluations (Continuous f*)", fontsize=10.5, fontweight="bold")
    axes[0].set_xlabel("Total Function Evaluations")
    axes[0].set_ylabel("f(x_best) - f* (log scale)")
    axes[0].grid(True, linestyle="--", alpha=0.4)
    axes[0].legend(fontsize=8.5)

    means = [np.mean(log_regrets[m]) for m in methods]
    sds = [np.std(log_regrets[m], ddof=1) for m in methods]
    bars = axes[1].bar([names[m] for m in methods], means, yerr=sds, capsize=4, color=[palette[m] for m in methods], alpha=0.88)
    axes[1].set_title("Final log10(Regret) at Eval 25 (12 seeds)", fontsize=10.5, fontweight="bold")
    axes[1].set_ylabel("Mean log10(Simple Regret)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    low_lim = min(m - s for m, s in zip(means, sds))
    high_lim = max(m + s for m, s in zip(means, sds))
    axes[1].set_ylim(low_lim - 0.65, max(0.8, high_lim + 0.35))
    for bar, val, sd in zip(bars, means, sds):
        axes[1].text(bar.get_x() + bar.get_width() / 2, val - sd - 0.12, f"{val:.2f}", ha="center", va="top", fontsize=8.5)

    fig.suptitle(f"2D Shifted Branin-Hoo Bayesian Optimization (df=11, Verdict: {VERDICT_EN[verdict]})", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return summary


def run_self_test() -> None:
    X = np.array([[0.1, 0.2], [0.8, 0.7], [0.4, 0.5]])
    y = branin_shifted(X, np.zeros(2))
    mu, sig, _ = gp_predict(X, y, X)
    assert np.max(np.abs(mu - y)) < 1e-2 and np.all(sig >= 0)
    print("[PASS] P15 GP Bayesian Optimization V3 self-test (1/1 assertion)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        res = run_benchmark()
        print(json.dumps(res, indent=2, ensure_ascii=False))
