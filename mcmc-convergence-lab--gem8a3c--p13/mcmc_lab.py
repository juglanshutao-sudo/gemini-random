#!/usr/bin/env python3
"""MCMC Convergence Lab — Random-Walk Metropolis-Hastings vs HMC (Batch 5 P13 - Exploratory R&D)
Refutable Hypotheses:
  H1 (Ill-Conditioned Correlated Gaussian): On a 2D Gaussian with correlation rho=0.98
     (kappa ~ 99, 10 seeds, matched log-density/gradient evaluation budget), HMC achieves
     >= 5x higher Effective Sample Size per 1,000 evaluations (ESS/1k evals) than tuned RWMH.
  H2 (Bimodal Energy-Barrier Failure Mode): On a 1D symmetric bimodal double-well mixture
     N(-4, 0.5^2) + N(+4, 0.5^2), standard HMC with small leapfrog step size fails to cross
     between modes (mode-visit imbalance > 0.35), whereas large-step RWMH crosses freely.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def compute_ess(chain: np.ndarray, max_lag: int = 200) -> float:
    x = chain - chain.mean()
    var = float(np.dot(x, x) / len(x))
    if var < 1e-12:
        return 1.0
    n = len(x)
    rho_sum = 0.0
    for lag in range(1, min(max_lag, n // 2)):
        ac = float(np.dot(x[:-lag], x[lag:]) / ((n - lag) * var))
        if ac <= 0:
            break
        rho_sum += ac
    return float(n / (1.0 + 2.0 * rho_sum))


def correlated_gaussian_logp_grad(q: np.ndarray, rho: float = 0.98) -> Tuple[float, np.ndarray]:
    inv_det = 1.0 / (1.0 - rho * rho)
    x, y = q[0], q[1]
    logp = -0.5 * inv_det * (x * x - 2.0 * rho * x * y + y * y)
    gx = -inv_det * (x - rho * y)
    gy = -inv_det * (y - rho * x)
    return float(logp), np.array([gx, gy])


def run_rwmh_2d(n_evals: int, step_std: float, rho: float, seed: int) -> Tuple[np.ndarray, float]:
    rng = np.random.default_rng(seed)
    q = np.zeros(2)
    lp, _ = correlated_gaussian_logp_grad(q, rho)
    samples = np.zeros((n_evals, 2))
    acc = 0
    for i in range(n_evals):
        prop = q + rng.normal(0, step_std, size=2)
        lp_prop, _ = correlated_gaussian_logp_grad(prop, rho)
        if math.log(rng.random()) < lp_prop - lp:
            q, lp = prop, lp_prop
            acc += 1
        samples[i] = q
    return samples, acc / n_evals


def run_hmc_2d(n_evals: int, eps: float, L: int, rho: float, seed: int) -> Tuple[np.ndarray, float]:
    rng = np.random.default_rng(seed)
    n_steps = max(1, n_evals // (L + 1))
    q = np.zeros(2)
    lp, grad = correlated_gaussian_logp_grad(q, rho)
    samples = np.zeros((n_steps, 2))
    acc = 0
    for i in range(n_steps):
        p0 = rng.normal(0, 1.0, size=2)
        p = p0.copy()
        q_new = q.copy()
        g_new = grad.copy()
        # Leapfrog integration
        p += 0.5 * eps * g_new
        for step in range(L):
            q_new += eps * p
            lp_new, g_new = correlated_gaussian_logp_grad(q_new, rho)
            if step != L - 1:
                p += eps * g_new
        p += 0.5 * eps * g_new
        H0 = -lp + 0.5 * float(np.dot(p0, p0))
        H1 = -lp_new + 0.5 * float(np.dot(p, p))
        if math.log(rng.random()) < H0 - H1:
            q, lp, grad = q_new, lp_new, g_new
            acc += 1
        samples[i] = q
    return samples, acc / n_steps


def bimodal_logp_grad(x: float, mu: float = 4.0, sigma: float = 0.5) -> Tuple[float, float]:
    # log(0.5*N(-mu,s^2) + 0.5*N(+mu,s^2))
    a = -0.5 * ((x + mu) / sigma) ** 2
    b = -0.5 * ((x - mu) / sigma) ** 2
    m = max(a, b)
    logp = m + math.log(math.exp(a - m) + math.exp(b - m)) - math.log(2.0)
    wa = math.exp(a - m)
    wb = math.exp(b - m)
    grad = (wa * (-(x + mu) / (sigma ** 2)) + wb * (-(x - mu) / (sigma ** 2))) / (wa + wb)
    return logp, grad


def run_bimodal_experiment(seeds: int = 10) -> Dict:
    hmc_imbal, rwmh_imbal = [], []
    for s in range(seeds):
        rng = np.random.default_rng(700 + s)
        # HMC starting at x = -4.0
        q = -4.0
        lp, g = bimodal_logp_grad(q)
        pos_cnt = 0
        steps = 800
        eps, L = 0.12, 10
        for _ in range(steps):
            p0 = float(rng.normal(0, 1.0))
            p, qn, gn = p0, q, g
            p += 0.5 * eps * gn
            for k in range(L):
                qn += eps * p
                lpn, gn = bimodal_logp_grad(qn)
                if k != L - 1:
                    p += eps * gn
            p += 0.5 * eps * gn
            if math.log(rng.random()) < (-lp + 0.5 * p0 * p0) - (-lpn + 0.5 * p * p):
                q, lp, g = qn, lpn, gn
            if q > 0:
                pos_cnt += 1
        hmc_imbal.append(abs((pos_cnt / steps) - 0.5))

        # Large-jump RWMH starting at x = -4.0 (matched eval budget = 8000)
        q = -4.0
        lp, _ = bimodal_logp_grad(q)
        pos_cnt = 0
        for _ in range(8000):
            prop = q + float(rng.normal(0, 3.5))
            lpn, _ = bimodal_logp_grad(prop)
            if math.log(rng.random()) < lpn - lp:
                q, lp = prop, lpn
            if q > 0:
                pos_cnt += 1
        rwmh_imbal.append(abs((pos_cnt / 8000) - 0.5))
    return {
        "hmc_mode_imbalance_mean": round(float(np.mean(hmc_imbal)), 4),
        "rwmh_large_jump_imbalance_mean": round(float(np.mean(rwmh_imbal)), 4),
    }


def run_benchmark(seeds: int = 10, n_evals: int = 12000) -> Dict:
    rho = 0.98
    rwmh_ess_list, hmc_ess_list = [], []
    rwmh_acc_list, hmc_acc_list = [], []
    for s in range(seeds):
        s_rw, a_rw = run_rwmh_2d(n_evals, step_std=0.28, rho=rho, seed=100 + s)
        s_hmc, a_hmc = run_hmc_2d(n_evals, eps=0.14, L=12, rho=rho, seed=200 + s)
        # Measure ESS along slow principal axis (x + y) / sqrt(2)
        ess_rw = compute_ess((s_rw[1000:, 0] + s_rw[1000:, 1]) / math.sqrt(2.0))
        ess_hmc = compute_ess((s_hmc[80:, 0] + s_hmc[80:, 1]) / math.sqrt(2.0))
        rwmh_ess_list.append(ess_rw / (n_evals / 1000.0))
        hmc_ess_list.append(ess_hmc / (n_evals / 1000.0))
        rwmh_acc_list.append(a_rw)
        hmc_acc_list.append(a_hmc)

    bimodal = run_bimodal_experiment(seeds)
    summary = {
        "rho": rho,
        "n_evals": n_evals,
        "seeds": seeds,
        "rwmh_ess_per_1k": {"mean": round(float(np.mean(rwmh_ess_list)), 3), "std": round(float(np.std(rwmh_ess_list)), 3)},
        "hmc_ess_per_1k": {"mean": round(float(np.mean(hmc_ess_list)), 3), "std": round(float(np.std(hmc_ess_list)), 3)},
        "hmc_over_rwmh_ratio": round(float(np.mean(hmc_ess_list) / max(1e-9, np.mean(rwmh_ess_list))), 2),
        "rwmh_accept_rate": round(float(np.mean(rwmh_acc_list)), 3),
        "hmc_accept_rate": round(float(np.mean(hmc_acc_list)), 3),
        "bimodal_barrier": bimodal,
    }

    out_dir = Path("results")
    out_dir.mkdir(exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 4.2), dpi=130)
    ax1.bar(["RWMH (std=0.28)", "HMC (eps=0.14, L=12)"],
            [summary["rwmh_ess_per_1k"]["mean"], summary["hmc_ess_per_1k"]["mean"]],
            yerr=[summary["rwmh_ess_per_1k"]["std"], summary["hmc_ess_per_1k"]["std"]],
            color=["#dc2626", "#2563eb"], capsize=4)
    ax1.set_ylabel("ESS per 1,000 Evaluations")
    ax1.set_title(f"Correlated Gaussian (rho={rho}, {seeds} Seeds)")
    ax1.grid(True, axis="y", alpha=0.3)

    ax2.bar(["HMC (trapped)", "Large-Jump RWMH"],
            [bimodal["hmc_mode_imbalance_mean"], bimodal["rwmh_large_jump_imbalance_mean"]],
            color=["#d97706", "#059669"])
    ax2.axhline(0.35, color="#dc2626", ls="--", lw=1.2, label="Failure threshold (0.35)")
    ax2.set_ylabel("Mode-Visit Imbalance |p(+mode) - 0.5|")
    ax2.set_title("Bimodal Double-Well Barrier (mu=±4, s=0.5)")
    ax2.set_ylim(0, 0.58)
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_dir / "mcmc_benchmark.png")
    plt.close(fig)
    return summary


if __name__ == "__main__":
    print(json.dumps(run_benchmark(10, 12000), indent=2))
