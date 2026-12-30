#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Robust Covariance Estimation under High-Dim & Heavy-Tailed Regimes.

Compares 4 covariance estimators across 12 fixed seeds (3101..3112), p=25, n=40:
  1. Empirical-MLE
  2. Ledoit-Wolf Shrinkage
  3. Oracle Approximating Shrinkage (OAS)
  4. Regularized Tyler M-Estimator (trace-calibrated via sum((1.4826 * MAD)^2))

Regimes:
  - Regime A: Gaussian Toeplitz (Sigma_ij = 0.6^|i-j|)
  - Regime B: Heavy-Tailed Student-t (nu=3) + 10% Leverage Outliers (5x scale)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = list(range(3101, 3113))
P_DIM = 25
N_SAMPLES = 40
T_CRIT_11 = 2.201  # two-sided alpha=0.05, df=11


def make_toeplitz_cov(p: int, rho: float = 0.6) -> np.ndarray:
    idx = np.arange(p)
    return rho ** np.abs(idx[:, None] - idx[None, :])


def sample_regime_a(rng: np.random.Generator, n: int, sigma: np.ndarray) -> np.ndarray:
    return rng.multivariate_normal(np.zeros(sigma.shape[0]), sigma, size=n)


def sample_regime_b(rng: np.random.Generator, n: int, sigma: np.ndarray, nu: float = 3.0) -> np.ndarray:
    p = sigma.shape[0]
    L = np.linalg.cholesky(sigma)
    z = rng.standard_normal((n, p))
    chi2 = rng.chisquare(df=nu, size=(n, 1))
    x = (z @ L.T) * np.sqrt((nu - 2.0) / chi2)
    n_out = max(1, int(0.10 * n))
    out_idx = rng.choice(n, size=n_out, replace=False)
    x[out_idx] *= 5.0
    return x


def est_empirical(X: np.ndarray) -> np.ndarray:
    Xc = X - X.mean(axis=0, keepdims=True)
    return (Xc.T @ Xc) / X.shape[0]


def est_ledoit_wolf(X: np.ndarray) -> np.ndarray:
    n, p = X.shape
    Xc = X - X.mean(axis=0, keepdims=True)
    S = (Xc.T @ Xc) / n
    mu = np.trace(S) / p
    delta2 = np.sum((S - mu * np.eye(p)) ** 2) / p
    beta2_sum = 0.0
    for k in range(n):
        outer = np.outer(Xc[k], Xc[k])
        beta2_sum += np.sum((outer - S) ** 2)
    beta2 = min(beta2_sum / (n * n * p), delta2)
    alpha = float(np.clip(beta2 / delta2, 0.0, 1.0)) if delta2 > 1e-12 else 1.0
    return (1.0 - alpha) * S + alpha * mu * np.eye(p)


def est_oas(X: np.ndarray) -> np.ndarray:
    n, p = X.shape
    Xc = X - X.mean(axis=0, keepdims=True)
    S = (Xc.T @ Xc) / n
    tr_s = np.trace(S)
    tr_s2 = np.sum(S * S)
    mu = tr_s / p
    num = (1.0 - 2.0 / p) * tr_s2 + tr_s * tr_s
    den = (n + 1.0 - 2.0 / p) * (tr_s2 - (tr_s * tr_s) / p)
    rho = float(np.clip(num / den, 0.0, 1.0)) if den > 1e-12 else 1.0
    return (1.0 - rho) * S + rho * mu * np.eye(p)


def est_huber_tyler(X: np.ndarray, reg_alpha: float = 0.25, max_iter: int = 80, tol: float = 1e-5) -> np.ndarray:
    """Regularized Tyler's M-estimator with MAD trace calibration.

    Computes the regularized scatter shape matrix via fixed-point iteration
    (Chen, Wiesel & Hero 2011) and calibrates the trace to sum((1.4826 * MAD)^2)
    so the estimator targets the true marginal variance scale.
    """
    n, p = X.shape
    med = np.median(X, axis=0, keepdims=True)
    Xc = X - med
    mad = np.maximum(np.median(np.abs(Xc), axis=0) * 1.4826, 1e-6)
    target_trace = float(np.sum(mad ** 2))

    S = np.eye(p)
    for _ in range(max_iter):
        S_inv = np.linalg.inv(S)
        quad = np.maximum(np.einsum("ij,jk,ik->i", Xc, S_inv, Xc), 1e-8)
        weights = (p / quad)[:, None]
        S_tyler = (Xc.T @ (Xc * weights)) / n
        S_new = (1.0 - reg_alpha) * S_tyler + reg_alpha * (np.trace(S_tyler) / p) * np.eye(p)
        S_new *= p / np.trace(S_new)
        if np.linalg.norm(S_new - S, ord="fro") / (np.linalg.norm(S, ord="fro") + 1e-12) < tol:
            S = S_new
            break
        S = S_new
    return S * (target_trace / np.trace(S))


def rel_frob_error(S_hat: np.ndarray, S_true: np.ndarray) -> float:
    return float(np.linalg.norm(S_hat - S_true, ord="fro") / np.linalg.norm(S_true, ord="fro"))


def cond_number(S_hat: np.ndarray) -> float:
    eigs = np.linalg.eigvalsh(0.5 * (S_hat + S_hat.T))
    return float(eigs[-1] / max(float(eigs[0]), 1e-12))


def paired_stats(a: List[float], b: List[float]) -> Dict[str, float]:
    """Compute paired (a - b) mean, std, t-stat, and win rate (a < b)."""
    diff = np.array(a) - np.array(b)
    mean_d = float(diff.mean())
    std_d = float(diff.std(ddof=1))
    t_stat = mean_d / (std_d / np.sqrt(len(diff)) + 1e-12)
    wins = int(np.sum(diff < 0))
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(std_d, 4),
        "t_stat": round(float(t_stat), 3),
        "wins_out_of_12": wins,
        "significant_p05": bool(t_stat < -T_CRIT_11),
    }


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    sigma_true = make_toeplitz_cov(P_DIM, rho=0.6)
    estimators = {
        "Empirical-MLE": est_empirical,
        "Ledoit-Wolf": est_ledoit_wolf,
        "OAS-Shrinkage": est_oas,
        "Reg-Tyler-M": est_huber_tyler,
    }
    regimes = {
        "Gaussian-Toeplitz": sample_regime_a,
        "StudentT-Outliers": sample_regime_b,
    }

    raw: Dict[str, Dict[str, Dict[str, List[float]]]] = {
        r: {m: {"frob": [], "cond": []} for m in estimators} for r in regimes
    }

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for rname, sampler in regimes.items():
            X = sampler(rng, N_SAMPLES, sigma_true)
            for mname, fn in estimators.items():
                S_hat = fn(X)
                raw[rname][mname]["frob"].append(rel_frob_error(S_hat, sigma_true))
                raw[rname][mname]["cond"].append(cond_number(S_hat))

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for rname in regimes:
        summary[rname] = {}
        for mname in estimators:
            f_arr = np.array(raw[rname][mname]["frob"])
            c_arr = np.array(raw[rname][mname]["cond"])
            summary[rname][mname] = {
                "frob_mean": round(float(f_arr.mean()), 4),
                "frob_std": round(float(f_arr.std(ddof=1)), 4),
                "cond_mean": round(float(c_arr.mean()), 2),
                "cond_std": round(float(c_arr.std(ddof=1)), 2),
            }

    paired = {
        "StudentT_Tyler_vs_LW": paired_stats(raw["StudentT-Outliers"]["Reg-Tyler-M"]["frob"], raw["StudentT-Outliers"]["Ledoit-Wolf"]["frob"]),
        "StudentT_Tyler_vs_OAS": paired_stats(raw["StudentT-Outliers"]["Reg-Tyler-M"]["frob"], raw["StudentT-Outliers"]["OAS-Shrinkage"]["frob"]),
        "Gaussian_Tyler_vs_LW": paired_stats(raw["Gaussian-Toeplitz"]["Reg-Tyler-M"]["frob"], raw["Gaussian-Toeplitz"]["Ledoit-Wolf"]["frob"]),
    }

    ht_b = summary["StudentT-Outliers"]["Reg-Tyler-M"]["frob_mean"]
    lw_b = summary["StudentT-Outliers"]["Ledoit-Wolf"]["frob_mean"]
    oas_b = summary["StudentT-Outliers"]["OAS-Shrinkage"]["frob_mean"]
    emp_b = summary["StudentT-Outliers"]["Empirical-MLE"]["frob_mean"]
    ht_a = summary["Gaussian-Toeplitz"]["Reg-Tyler-M"]["frob_mean"]
    lw_a = summary["Gaussian-Toeplitz"]["Ledoit-Wolf"]["frob_mean"]
    oas_a = summary["Gaussian-Toeplitz"]["OAS-Shrinkage"]["frob_mean"]

    sig_b = paired["StudentT_Tyler_vs_LW"]["significant_p05"] and paired["StudentT_Tyler_vs_OAS"]["significant_p05"]

    if sig_b and ht_a <= min(lw_a, oas_a):
        verdict_cn, verdict_en = "成立", "Supported"
    elif sig_b and ht_b < 0.85 * min(lw_b, oas_b) and ht_a <= 1.25 * lw_a:
        verdict_cn, verdict_en = "有条件成立", "Conditionally Supported"
    elif ht_b < emp_b:
        verdict_cn, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_cn, verdict_en = "已否证", "Refuted"

    results = {
        "project": "robust-cov-emp-lw-oas-tyler-lab--gem31f8--p11",
        "seeds": SEEDS,
        "p_dim": P_DIM,
        "n_samples": N_SAMPLES,
        "hypothesis": "Regularized Tyler M-estimator achieves statistically significant (>=15%) lower Relative Frobenius Error than Ledoit-Wolf and OAS on heavy-tailed Student-t (nu=3) + 10% outlier Regime B while staying within 25% of Ledoit-Wolf on Gaussian Toeplitz Regime A.",
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "paired_tests": paired,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    methods = list(estimators.keys())
    colors = ["#64748b", "#2563eb", "#0891b2", "#dc2626"]

    for ax, rname in zip(axes, regimes.keys()):
        means = np.array([summary[rname][m]["frob_mean"] for m in methods])
        stds = np.array([summary[rname][m]["frob_std"] for m in methods])
        # Clip lower error bar at 0 so bars never dip below x-axis
        low_err = np.minimum(means, stds)
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=[low_err, stds], capsize=5, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        top_y = float(np.max(means + stds))
        ax.set_ylim(0, top_y * 1.26)
        for bar, m_val, s_val in zip(bars, means, stds):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m_val + s_val + top_y * 0.03,
                f"{m_val:.3f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
                color="#0f172a",
            )
        ax.set_xticks(x)
        ax.set_xticklabels(methods, rotation=14, ha="right", fontsize=9)
        ax.set_ylabel("Relative Frobenius Error (lower is better)", fontsize=9.5)
        ax.set_title(f"Regime: {rname} (p={P_DIM}, n={N_SAMPLES})", fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P11 Robust Covariance Estimation (12 Seeds 3101..3112) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return results


def run_self_test() -> int:
    sigma = make_toeplitz_cov(10, 0.5)
    rng = np.random.default_rng(42)
    X = sample_regime_a(rng, 30, sigma)
    for fn in (est_empirical, est_ledoit_wolf, est_oas, est_huber_tyler):
        S = fn(X)
        assert S.shape == (10, 10)
        assert np.allclose(S, S.T, atol=1e-8)
        assert np.linalg.eigvalsh(S)[0] >= -1e-10
    print("SELF-TEST PASSED: P11 covariance estimators PSD/symmetry invariants verified (V3).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="P11 Robust Covariance Estimation Benchmark")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict_cn"], "paired": res["paired_tests"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
