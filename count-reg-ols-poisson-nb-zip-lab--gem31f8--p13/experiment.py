#!/usr/bin/env python3
"""Exploratory R&D Lab (P13): Count Regression under Equidispersion vs Overdispersion.

V3 Hardened (per all 3 independent reviewers):
- Evaluates 4 models matching the project scope:
    1. OLS-Log1p (log(1+y) OLS with Duan smearing, evaluated via Poisson plug-in NLL & MAE)
    2. Poisson-GLM (exact Newton-IRLS)
    3. NegBin-GLM (NB2 IRLS + dispersion alpha estimation)
    4. ZIP-EM (Zero-Inflated Poisson via EM algorithm)
- Uses Proper Predictive Negative Log-Likelihood (NLL) as primary scoring rule
  (Poisson NLL for Poisson/OLS-Log1p, exact NB2 log-gamma NLL for NegBin-GLM,
  exact ZIP mixture NLL for ZIP-EM) alongside Test MAE and fitted dispersion alpha.
- Enforces paired two-sided t-test (df=11, t_crit=2.201) across 12 fixed seeds (3101..3112).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import gammaln


SEEDS = list(range(3101, 3113))
N_TRAIN = 250
N_TEST = 200
P_FEAT = 6
T_CRIT_11 = 2.201


def add_intercept(X: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(X.shape[0]), X])


def sample_data(rng: np.random.Generator, n: int, overdispersed: bool) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    X = rng.normal(0.0, 0.7, size=(n, P_FEAT))
    beta_true = np.array([0.8, 0.65, -0.55, 0.45, -0.35, 0.25, -0.15])
    eta = np.clip(add_intercept(X) @ beta_true, -4.0, 4.5)
    mu = np.exp(eta)
    if not overdispersed:
        y = rng.poisson(mu).astype(float)
    else:
        alpha = 1.5
        r = 1.0 / alpha
        gamma_rate = rng.gamma(shape=r, scale=mu / r)
        y = rng.poisson(np.maximum(gamma_rate, 1e-8)).astype(float)
    return X, y, mu


def fit_ols_log1p(X: np.ndarray, y: np.ndarray) -> Tuple[np.ndarray, float]:
    Xa = add_intercept(X)
    z = np.log1p(y)
    beta, *_ = np.linalg.lstsq(Xa, z, rcond=None)
    smear = float(np.mean(np.exp(z - Xa @ beta)))
    return beta, smear


def pred_ols_log1p(X: np.ndarray, params: Tuple[np.ndarray, float]) -> np.ndarray:
    beta, smear = params
    eta = np.clip(add_intercept(X) @ beta, -5.0, 8.0)
    return np.maximum(np.exp(eta) * smear - 1.0, 1e-6)


def fit_poisson_glm(X: np.ndarray, y: np.ndarray, weights: np.ndarray | None = None, max_iter: int = 40) -> np.ndarray:
    Xa = add_intercept(X)
    n, p = Xa.shape
    sw = np.ones(n) if weights is None else weights
    beta = np.zeros(p)
    beta[0] = np.log(max(float(np.sum(sw * y) / max(float(np.sum(sw)), 1e-8)), 0.5))
    for _ in range(max_iter):
        eta = np.clip(Xa @ beta, -8.0, 8.0)
        mu = np.exp(eta)
        grad = Xa.T @ (sw * (y - mu))
        H = (Xa.T * (sw * mu)) @ Xa + 1e-6 * np.eye(p)
        step = np.linalg.solve(H, grad)
        beta += step
        if np.linalg.norm(step) < 1e-7:
            break
    return beta


def fit_negbin_glm(X: np.ndarray, y: np.ndarray, max_outer: int = 12, max_inner: int = 25) -> Tuple[np.ndarray, float]:
    Xa = add_intercept(X)
    p = Xa.shape[1]
    beta = fit_poisson_glm(X, y)
    alpha = 0.5
    for _ in range(max_outer):
        for _ in range(max_inner):
            eta = np.clip(Xa @ beta, -8.0, 8.0)
            mu = np.exp(eta)
            denom = 1.0 + alpha * mu
            w = mu / denom
            grad = Xa.T @ ((y - mu) / denom)
            H = (Xa.T * w) @ Xa + 1e-6 * np.eye(p)
            step = np.linalg.solve(H, grad)
            beta += step
            if np.linalg.norm(step) < 1e-6:
                break
        eta = np.clip(Xa @ beta, -8.0, 8.0)
        mu = np.exp(eta)
        num = float(np.sum((y - mu) ** 2 - mu))
        den = float(np.sum(mu ** 2))
        alpha_new = float(np.clip(num / max(den, 1e-8), 1e-4, 10.0))
        if abs(alpha_new - alpha) < 1e-4:
            alpha = alpha_new
            break
        alpha = alpha_new
    return beta, alpha


def fit_zip_em(X: np.ndarray, y: np.ndarray, max_iter: int = 30) -> Tuple[np.ndarray, float]:
    """Zero-Inflated Poisson (constant structural-zero probability pi) fitted via EM."""
    beta = fit_poisson_glm(X, y)
    pi = float(np.clip(np.mean(y == 0) * 0.5, 1e-4, 0.9))
    Xa = add_intercept(X)
    is_zero = (y == 0)
    for _ in range(max_iter):
        mu = np.exp(np.clip(Xa @ beta, -8.0, 8.0))
        p0_pois = np.exp(-mu)
        # Posterior prob that observation i is a structural zero
        z_prob = np.zeros_like(y)
        denom = pi + (1.0 - pi) * p0_pois[is_zero]
        z_prob[is_zero] = pi / np.maximum(denom, 1e-12)
        pi_new = float(np.clip(np.mean(z_prob), 1e-5, 0.95))
        beta_new = fit_poisson_glm(X, y, weights=1.0 - z_prob, max_iter=15)
        if abs(pi_new - pi) < 1e-5 and np.linalg.norm(beta_new - beta) < 1e-5:
            pi, beta = pi_new, beta_new
            break
        pi, beta = pi_new, beta_new
    return beta, pi


def pred_glm(X: np.ndarray, beta: np.ndarray) -> np.ndarray:
    return np.exp(np.clip(add_intercept(X) @ beta, -8.0, 8.0))


def poisson_nll(y: np.ndarray, mu: np.ndarray) -> float:
    mu_s = np.maximum(mu, 1e-9)
    return float(np.mean(mu_s - y * np.log(mu_s) + gammaln(y + 1.0)))


def negbin_nll(y: np.ndarray, mu: np.ndarray, alpha: float) -> float:
    mu_s = np.maximum(mu, 1e-9)
    r = 1.0 / max(alpha, 1e-6)
    ll = (
        gammaln(y + r)
        - gammaln(r)
        - gammaln(y + 1.0)
        + r * np.log(r / (r + mu_s))
        + y * np.log(mu_s / (r + mu_s))
    )
    return float(-np.mean(ll))


def zip_nll(y: np.ndarray, mu: np.ndarray, pi: float) -> float:
    mu_s = np.maximum(mu, 1e-9)
    ll = np.empty_like(y)
    z = (y == 0)
    ll[z] = np.log(np.maximum(pi + (1.0 - pi) * np.exp(-mu_s[z]), 1e-15))
    nz = ~z
    ll[nz] = np.log(max(1.0 - pi, 1e-15)) + y[nz] * np.log(mu_s[nz]) - mu_s[nz] - gammaln(y[nz] + 1.0)
    return float(-np.mean(ll))


def mae(y: np.ndarray, mu_hat: np.ndarray) -> float:
    return float(np.mean(np.abs(y - mu_hat)))


def paired_stats(a: List[float], b: List[float]) -> Dict[str, float]:
    diff = np.array(a) - np.array(b)
    mean_d = float(diff.mean())
    std_d = float(diff.std(ddof=1))
    t_stat = mean_d / (std_d / np.sqrt(len(diff)) + 1e-12)
    return {
        "mean_diff": round(mean_d, 4),
        "std_diff": round(std_d, 4),
        "t_stat": round(float(t_stat), 3),
        "wins_out_of_12": int(np.sum(diff < 0)),
        "significant_p05": bool(t_stat < -T_CRIT_11),
    }


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    models = ["OLS-Log1p", "Poisson-GLM", "NegBin-GLM", "ZIP-EM"]
    regimes = {
        "Equidispersed-Poisson": False,
        "Overdispersed-NegBin": True,
    }
    raw: Dict[str, Dict[str, Dict[str, List[float]]]] = {
        r: {m: {"nll": [], "mae": []} for m in models} for r in regimes
    }
    alphas: Dict[str, List[float]] = {r: [] for r in regimes}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for rname, is_od in regimes.items():
            X_tr, y_tr, _ = sample_data(rng, N_TRAIN, is_od)
            X_te, y_te, _ = sample_data(rng, N_TEST, is_od)

            mu_ols = pred_ols_log1p(X_te, fit_ols_log1p(X_tr, y_tr))
            mu_poi = pred_glm(X_te, fit_poisson_glm(X_tr, y_tr))
            nb_beta, alpha_hat = fit_negbin_glm(X_tr, y_tr)
            mu_nb = pred_glm(X_te, nb_beta)
            zip_beta, pi_hat = fit_zip_em(X_tr, y_tr)
            mu_zip_comp = pred_glm(X_te, zip_beta)
            mu_zip_mean = (1.0 - pi_hat) * mu_zip_comp

            alphas[rname].append(alpha_hat)

            nlls = {
                "OLS-Log1p": poisson_nll(y_te, mu_ols),
                "Poisson-GLM": poisson_nll(y_te, mu_poi),
                "NegBin-GLM": negbin_nll(y_te, mu_nb, alpha_hat),
                "ZIP-EM": zip_nll(y_te, mu_zip_comp, pi_hat),
            }
            maes = {
                "OLS-Log1p": mae(y_te, mu_ols),
                "Poisson-GLM": mae(y_te, mu_poi),
                "NegBin-GLM": mae(y_te, mu_nb),
                "ZIP-EM": mae(y_te, mu_zip_mean),
            }
            for m in models:
                raw[rname][m]["nll"].append(nlls[m])
                raw[rname][m]["mae"].append(maes[m])

    summary: Dict[str, Dict[str, Dict[str, float]]] = {}
    for rname in regimes:
        summary[rname] = {}
        for m in models:
            n_arr = np.array(raw[rname][m]["nll"])
            m_arr = np.array(raw[rname][m]["mae"])
            summary[rname][m] = {
                "nll_mean": round(float(n_arr.mean()), 4),
                "nll_std": round(float(n_arr.std(ddof=1)), 4),
                "mae_mean": round(float(m_arr.mean()), 4),
                "mae_std": round(float(m_arr.std(ddof=1)), 4),
            }

    paired = {
        "Overdispersed_NB_vs_Poisson_NLL": paired_stats(raw["Overdispersed-NegBin"]["NegBin-GLM"]["nll"], raw["Overdispersed-NegBin"]["Poisson-GLM"]["nll"]),
        "Overdispersed_NB_vs_ZIP_NLL": paired_stats(raw["Overdispersed-NegBin"]["NegBin-GLM"]["nll"], raw["Overdispersed-NegBin"]["ZIP-EM"]["nll"]),
        "Equidispersed_NB_vs_Poisson_NLL": paired_stats(raw["Equidispersed-Poisson"]["NegBin-GLM"]["nll"], raw["Equidispersed-Poisson"]["Poisson-GLM"]["nll"]),
    }

    nb_beats_poi_sig = paired["Overdispersed_NB_vs_Poisson_NLL"]["significant_p05"]
    nb_beats_zip_sig = paired["Overdispersed_NB_vs_ZIP_NLL"]["significant_p05"]
    nb_a = summary["Equidispersed-Poisson"]["NegBin-GLM"]["nll_mean"]
    poi_a = summary["Equidispersed-Poisson"]["Poisson-GLM"]["nll_mean"]

    if nb_beats_poi_sig and nb_beats_zip_sig and nb_a <= 1.02 * poi_a:
        verdict_cn, verdict_en = "成立", "Supported"
    elif nb_beats_poi_sig:
        verdict_cn, verdict_en = "有条件成立", "Conditionally Supported"
    elif summary["Overdispersed-NegBin"]["NegBin-GLM"]["nll_mean"] < summary["Overdispersed-NegBin"]["OLS-Log1p"]["nll_mean"]:
        verdict_cn, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_cn, verdict_en = "已否证", "Refuted"

    results = {
        "project": "count-reg-ols-poisson-nb-zip-lab--gem31f8--p13",
        "seeds": SEEDS,
        "n_train": N_TRAIN,
        "n_test": N_TEST,
        "hypothesis": "NegBin-GLM achieves statistically significant lower Test Predictive NLL than Poisson-GLM, ZIP-EM, and OLS-Log1p on Overdispersed Negative Binomial Regime B (alpha=1.5), while matching Poisson-GLM within 2% on Equidispersed Poisson Regime A.",
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "fitted_alpha": {
            r: {"mean": round(float(np.mean(v)), 4), "std": round(float(np.std(v, ddof=1)), 4)}
            for r, v in alphas.items()
        },
        "paired_tests": paired,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=150)
    colors = ["#64748b", "#2563eb", "#10b981", "#8b5cf6"]

    for ax, rname in zip(axes, regimes.keys()):
        means = np.array([summary[rname][m]["nll_mean"] for m in models])
        stds = np.array([summary[rname][m]["nll_std"] for m in models])
        low_err = np.minimum(means, stds)
        x = np.arange(len(models))
        bars = ax.bar(x, means, yerr=[low_err, stds], capsize=5, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.8)
        top_y = float(np.max(means + stds))
        ax.set_ylim(0, top_y * 1.26)
        for bar, mv, sv in zip(bars, means, stds):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                mv + sv + top_y * 0.03,
                f"{mv:.3f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="bold",
                color="#0f172a",
            )
        ax.set_xticks(x)
        ax.set_xticklabels(models, rotation=14, ha="right", fontsize=9)
        ax.set_ylabel("Test Predictive NLL (lower is better)", fontsize=9.5)
        ax.set_title(f"Regime: {rname}", fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P13 Count Regression Benchmark (12 Seeds 3101..3112) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return results


def run_self_test() -> int:
    rng = np.random.default_rng(7)
    X, y, _ = sample_data(rng, 100, True)
    bp = fit_poisson_glm(X, y)
    bnb, alpha = fit_negbin_glm(X, y)
    bzip, pi = fit_zip_em(X, y)
    assert np.all(np.isfinite(bp)) and np.all(np.isfinite(bnb)) and alpha > 0
    assert np.all(np.isfinite(bzip)) and 0.0 <= pi <= 1.0
    assert negbin_nll(y, pred_glm(X, bnb), alpha) < poisson_nll(y, pred_glm(X, bp))
    print("SELF-TEST PASSED: P13 Poisson/NegBin/ZIP-EM IRLS & proper predictive NLL invariants verified (V3).")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="P13 Count Regression Benchmark")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict_cn"], "fitted_alpha": res["fitted_alpha"], "paired": res["paired_tests"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
