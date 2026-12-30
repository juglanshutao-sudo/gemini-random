#!/usr/bin/env python3
"""
P11 Exploratory R&D Lab: Quantile & Robust Regression under Heteroscedastic & Asymmetric Skewed Noise
Compares OLS, Huber-IRLS, LAD-Median-QR50, and Pinball-QR90 across 12 reproducible seeds (3201..3212).
"""
import argparse
import json
import math
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3201, 3213))
T_CRIT_11 = 2.201  # two-sided alpha=0.05, df=11


def add_intercept(X: np.ndarray) -> np.ndarray:
    return np.hstack([np.ones((X.shape[0], 1)), X])


def pinball_loss(y_true: np.ndarray, y_pred: np.ndarray, tau: float) -> float:
    diff = y_true - y_pred
    return float(np.mean(np.maximum(tau * diff, (tau - 1.0) * diff)))


def fit_ols(X: np.ndarray, y: np.ndarray, reg: float = 1e-6) -> np.ndarray:
    Xb = add_intercept(X)
    A = Xb.T @ Xb + reg * np.eye(Xb.shape[1])
    return np.linalg.solve(A, Xb.T @ y)


def fit_huber_irls(X: np.ndarray, y: np.ndarray, delta: float = 1.35, max_iter: int = 60, tol: float = 1e-6) -> np.ndarray:
    Xb = add_intercept(X)
    beta = fit_ols(X, y)
    reg = 1e-6 * np.eye(Xb.shape[1])
    for _ in range(max_iter):
        r = y - Xb @ beta
        abs_r = np.abs(r)
        # Scale-adaptive MAD estimate
        mad = float(np.median(abs_r)) / 0.6745
        scale = max(mad, 1e-3)
        u = abs_r / scale
        w = np.where(u <= delta, 1.0, delta / np.maximum(u, 1e-12))
        Xw = Xb * w[:, None]
        beta_new = np.linalg.solve(Xw.T @ Xb + reg, Xw.T @ y)
        if np.linalg.norm(beta_new - beta) < tol:
            beta = beta_new
            break
        beta = beta_new
    return beta


def fit_quantile_irls(X: np.ndarray, y: np.ndarray, tau: float, eps: float = 1e-4, max_iter: int = 120, tol: float = 1e-6) -> np.ndarray:
    """Majorize-Minimize / IRLS for smoothed Pinball loss at quantile tau."""
    Xb = add_intercept(X)
    beta = fit_ols(X, y)
    # Shift intercept toward empirical residual quantile for fast warm start
    res0 = y - Xb @ beta
    beta[0] += float(np.quantile(res0, tau))
    reg = 1e-6 * np.eye(Xb.shape[1])
    for _ in range(max_iter):
        r = y - Xb @ beta
        abs_r = np.maximum(np.abs(r), eps)
        # Weighted least squares surrogate: grad of pinball is -(tau - I(r<0))
        # Using quadratic majorizer: w_i = 1 / (2 * |r_i|), target shift = (tau - 0.5) / w_i
        w = 0.5 / abs_r
        z = y + (tau - 0.5) / w
        Xw = Xb * w[:, None]
        beta_new = np.linalg.solve(Xw.T @ Xb + reg, Xw.T @ z)
        if np.linalg.norm(beta_new - beta) < tol:
            beta = beta_new
            break
        beta = beta_new
    return beta


def generate_dataset(seed: int, regime: str, n_train: int = 320, n_test: int = 400):
    rng = np.random.default_rng(seed)
    n = n_train + n_test
    X = rng.normal(0.0, 1.0, size=(n, 3))
    true_beta = np.array([1.5, 2.0, -1.2, 0.8])
    signal = add_intercept(X) @ true_beta
    if regime == "homoscedastic_gaussian":
        noise = rng.normal(0.0, 1.0, size=n)
    elif regime == "heteroscedastic_skewed":
        scale = 0.4 + 0.9 * np.abs(X[:, 0])
        raw = rng.lognormal(mean=0.0, sigma=0.85, size=n) - 1.0
        noise = scale * raw
    else:
        raise ValueError(f"Unknown regime: {regime}")
    y = signal + noise
    return X[:n_train], y[:n_train], X[n_train:], y[n_train:]


def paired_t_test(a: list, b: list) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff)) if len(diff) > 1 else 0.0
    t_stat = mean_d / se if se > 1e-12 else 0.0
    wins = int(np.sum(diff < 0.0))  # lower loss is better
    return {
        "mean_diff": round(mean_d, 6),
        "sd_diff": round(sd_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins_lower": wins,
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["homoscedastic_gaussian", "heteroscedastic_skewed"]
    methods = ["OLS", "Huber-IRLS", "LAD-Median-QR50", "Pinball-QR90"]
    raw_results = {r: {m: {"pinball_50": [], "pinball_90": [], "cov_90": []} for m in methods} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            X_tr, y_tr, X_te, y_te = generate_dataset(seed, regime)
            Xb_te = add_intercept(X_te)
            models = {
                "OLS": fit_ols(X_tr, y_tr),
                "Huber-IRLS": fit_huber_irls(X_tr, y_tr),
                "LAD-Median-QR50": fit_quantile_irls(X_tr, y_tr, tau=0.5),
                "Pinball-QR90": fit_quantile_irls(X_tr, y_tr, tau=0.9),
            }
            for m, beta in models.items():
                pred = Xb_te @ beta
                raw_results[regime][m]["pinball_50"].append(pinball_loss(y_te, pred, 0.5))
                raw_results[regime][m]["pinball_90"].append(pinball_loss(y_te, pred, 0.9))
                raw_results[regime][m]["cov_90"].append(float(np.mean(y_te <= pred)))

    summary = {}
    for regime in regimes:
        summary[regime] = {}
        for m in methods:
            p50 = raw_results[regime][m]["pinball_50"]
            p90 = raw_results[regime][m]["pinball_90"]
            c90 = raw_results[regime][m]["cov_90"]
            summary[regime][m] = {
                "pinball_50_mean": round(float(np.mean(p50)), 5),
                "pinball_50_sd": round(float(np.std(p50, ddof=1)), 5),
                "pinball_90_mean": round(float(np.mean(p90)), 5),
                "pinball_90_sd": round(float(np.std(p90, ddof=1)), 5),
                "cov_90_mean": round(float(np.mean(c90)), 4),
            }

    tests = {
        "skewed_qr50_vs_ols_p50": paired_t_test(
            raw_results["heteroscedastic_skewed"]["LAD-Median-QR50"]["pinball_50"],
            raw_results["heteroscedastic_skewed"]["OLS"]["pinball_50"],
        ),
        "skewed_huber_vs_ols_p50": paired_t_test(
            raw_results["heteroscedastic_skewed"]["Huber-IRLS"]["pinball_50"],
            raw_results["heteroscedastic_skewed"]["OLS"]["pinball_50"],
        ),
        "skewed_qr90_vs_ols_p90": paired_t_test(
            raw_results["heteroscedastic_skewed"]["Pinball-QR90"]["pinball_90"],
            raw_results["heteroscedastic_skewed"]["OLS"]["pinball_90"],
        ),
        "gaussian_qr50_vs_ols_p50": paired_t_test(
            raw_results["homoscedastic_gaussian"]["LAD-Median-QR50"]["pinball_50"],
            raw_results["homoscedastic_gaussian"]["OLS"]["pinball_50"],
        ),
        "gaussian_qr90_vs_ols_p90": paired_t_test(
            raw_results["homoscedastic_gaussian"]["Pinball-QR90"]["pinball_90"],
            raw_results["homoscedastic_gaussian"]["OLS"]["pinball_90"],
        ),
    }

    # Evaluate falsifiable hypothesis H1 strictly
    c1 = tests["skewed_qr50_vs_ols_p50"]["significant"] and tests["skewed_qr50_vs_ols_p50"]["mean_diff"] < 0
    c2 = tests["skewed_qr90_vs_ols_p90"]["significant"] and tests["skewed_qr90_vs_ols_p90"]["mean_diff"] < 0
    gauss_ols = summary["homoscedastic_gaussian"]["OLS"]["pinball_50_mean"]
    gauss_qr50 = summary["homoscedastic_gaussian"]["LAD-Median-QR50"]["pinball_50_mean"]
    gauss_degrad = (gauss_qr50 - gauss_ols) / gauss_ols
    c3 = gauss_degrad <= 0.10

    if c1 and c2 and c3:
        verdict = "成立"
        verdict_en = "Supported"
    elif (c1 or c2) and c3:
        verdict = "部分成立"
        verdict_en = "Partially Supported"
    elif c1 and c2 and not c3:
        verdict = "有条件成立"
        verdict_en = "Conditionally Supported"
    else:
        verdict = "已否证"
        verdict_en = "Refuted"

    return {
        "project_id": "quant-reg-ols-huber-pinball-lab--gem32a9--p11",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_skewed_qr50_beats_ols": c1,
            "c2_skewed_qr90_beats_ols": c2,
            "c3_gaussian_qr50_degradation_le_10pct": c3,
            "gaussian_qr50_degradation_pct": round(gauss_degrad * 100.0, 2),
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["OLS", "Huber-IRLS", "LAD-Median-QR50", "Pinball-QR90"]
    short_labels = ["OLS", "Huber", "QR50\n(LAD)", "QR90"]
    colors = ["#475569", "#2563eb", "#0d9488", "#d97706"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=150)
    panels = [
        ("homoscedastic_gaussian", "pinball_50", "Gaussian Noise: Pinball Loss (tau=0.5)"),
        ("heteroscedastic_skewed", "pinball_50", "Heteroscedastic Skewed: Pinball (tau=0.5)"),
        ("heteroscedastic_skewed", "pinball_90", "Heteroscedastic Skewed: Tail Pinball (tau=0.9)"),
    ]

    for ax, (regime, metric, title) in zip(axes, panels):
        means = np.array([res["summary"][regime][m][f"{metric}_mean"] for m in methods])
        sds = np.array([res["summary"][regime][m][f"{metric}_sd"] for m in methods])
        lower = np.minimum(means, sds)
        x = np.arange(len(methods))
        bars = ax.bar(x, means, yerr=[lower, sds], capsize=4, color=colors, edgecolor="#0f172a", linewidth=0.8)
        top_y = float(np.max(means + sds))
        ax.set_ylim(0, top_y * 1.26)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9)
        ax.set_title(title, fontsize=10, fontweight="bold", pad=8)
        ax.set_ylabel("Mean Test Pinball Loss (lower=better)", fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val = means[idx]
            sd = sds[idx]
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + sd + top_y * 0.03,
                f"{val:.3f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    fig.suptitle(
        f"P11 Quantile & Robust Regression (12 Seeds, 3201-3212) | Verdict: {res['verdict_en']}",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    # 1. Pinball loss sanity
    y = np.array([0.0, 1.0, 2.0])
    assert abs(pinball_loss(y, y, 0.5)) < 1e-12
    assert abs(pinball_loss(np.array([2.0]), np.array([1.0]), 0.9) - 0.9) < 1e-12
    assert abs(pinball_loss(np.array([1.0]), np.array([2.0]), 0.9) - 0.1) < 1e-12
    # 2. Exact recovery on noiseless linear data
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(100, 3))
    true_b = np.array([1.0, -2.0, 0.5, 3.0])
    y_clean = add_intercept(X) @ true_b
    for b_hat in [fit_ols(X, y_clean), fit_huber_irls(X, y_clean), fit_quantile_irls(X, y_clean, 0.5), fit_quantile_irls(X, y_clean, 0.9)]:
        assert np.max(np.abs(b_hat - true_b)) < 1e-3, f"Recovery failed: {b_hat}"
    # 3. Quantile ordering check on skewed data
    X_tr, y_tr, X_te, _ = generate_dataset(3201, "heteroscedastic_skewed")
    p50 = add_intercept(X_te) @ fit_quantile_irls(X_tr, y_tr, 0.5)
    p90 = add_intercept(X_te) @ fit_quantile_irls(X_tr, y_tr, 0.9)
    assert float(np.mean(p90 > p50)) > 0.95, "QR90 should exceed QR50 on >95% of test points"
    print("P11 self-test: 3/3 PASSED")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    out_dir = os.path.dirname(os.path.abspath(__file__))
    res = run_benchmark()
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    make_plot(res, os.path.join(out_dir, "benchmark_plot.png"))
    print(json.dumps({"verdict": res["verdict"], "criteria": res["criteria"], "paired_t_tests": res["paired_t_tests"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
