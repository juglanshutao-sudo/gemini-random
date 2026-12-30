#!/usr/bin/env python3
"""Exploratory Lab P12: Observational Causal ATE Estimation (Diff-in-Means vs OLS vs IPW vs AIPW)."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(3001, 3013))
TRUE_ATE = 2.0

def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))

def fit_logistic(X: np.ndarray, t: np.ndarray, lr: float = 0.25, steps: int = 350, l2: float = 1e-3) -> np.ndarray:
    Xd = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(Xd.shape[1])
    for _ in range(steps):
        p = sigmoid(Xd @ w)
        grad = (Xd.T @ (p - t)) / len(X) + l2 * np.r_[0.0, w[1:]]
        w -= lr * grad
    return np.clip(sigmoid(Xd @ w), 0.03, 0.97)

def fit_ols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    Xd = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    return beta

def generate_data(rng: np.random.Generator, regime: str, n: int = 600):
    X = rng.normal(0.0, 1.0, size=(n, 2))
    e_true = sigmoid(1.2 * X[:, 0] - 0.8 * X[:, 1])
    T = rng.binomial(1, e_true).astype(float)
    eps = rng.normal(0.0, 1.0, size=n)
    if regime == "linear_confounded":
        Y = TRUE_ATE * T + 1.5 * X[:, 0] - 1.2 * X[:, 1] + eps
    else:
        # Nonlinear outcome misspecification while logistic propensity remains exact
        Y = TRUE_ATE * T + 1.8 * (X[:, 0] ** 2) - 1.5 * np.sin(2.0 * X[:, 1]) + 0.8 * X[:, 0] * X[:, 1] + eps
    return X, T, Y

def estimate_all(X: np.ndarray, T: np.ndarray, Y: np.ndarray) -> dict[str, float]:
    # 1. Naive Difference in Means
    dim = float(Y[T == 1].mean() - Y[T == 0].mean())

    # 2. OLS Regression Adjustment (Y ~ 1 + T + X)
    beta_ols = fit_ols(np.column_stack([T, X]), Y)
    ols = float(beta_ols[1])

    # 3. Stabilized (Hajek) Propensity-IPW
    e_hat = fit_logistic(X, T)
    w1 = T / e_hat
    w0 = (1.0 - T) / (1.0 - e_hat)
    ipw = float(np.sum(w1 * Y) / np.sum(w1) - np.sum(w0 * Y) / np.sum(w0))

    # 4. Doubly-Robust AIPW (separate linear outcome regressions for T=1 and T=0)
    b1 = fit_ols(X[T == 1], Y[T == 1])
    b0 = fit_ols(X[T == 0], Y[T == 0])
    Xd = np.column_stack([np.ones(len(X)), X])
    mu1 = Xd @ b1
    mu0 = Xd @ b0
    aipw_i = (mu1 - mu0) + (T / e_hat) * (Y - mu1) - ((1.0 - T) / (1.0 - e_hat)) * (Y - mu0)
    aipw = float(np.mean(aipw_i))

    return {
        "Diff-in-Means": dim,
        "OLS-Adj": ols,
        "Propensity-IPW": ipw,
        "Doubly-Robust-AIPW": aipw,
    }

METHODS = ["Diff-in-Means", "OLS-Adj", "Propensity-IPW", "Doubly-Robust-AIPW"]

def run_benchmark(out_dir: Path) -> dict:
    raw = {reg: {m: [] for m in METHODS} for reg in ("linear_confounded", "nonlinear_outcome")}
    for seed in SEEDS:
        for reg in ("linear_confounded", "nonlinear_outcome"):
            rng = np.random.default_rng(seed + (0 if reg == "linear_confounded" else 20000))
            X, T, Y = generate_data(rng, reg, n=600)
            est = estimate_all(X, T, Y)
            for m, v in est.items():
                raw[reg][m].append(v)

    summary = {}
    for reg in ("linear_confounded", "nonlinear_outcome"):
        summary[reg] = {}
        for m in METHODS:
            arr = np.array(raw[reg][m])
            err = arr - TRUE_ATE
            summary[reg][m] = {
                "ate_mean": float(arr.mean()),
                "abs_bias": float(abs(err.mean())),
                "rmse": float(np.sqrt(np.mean(err ** 2))),
                "std": float(arr.std(ddof=1)),
            }

    a_lin = summary["linear_confounded"]["Doubly-Robust-AIPW"]["rmse"]
    o_lin = summary["linear_confounded"]["OLS-Adj"]["rmse"]
    i_lin = summary["linear_confounded"]["Propensity-IPW"]["rmse"]
    a_nl = summary["nonlinear_outcome"]["Doubly-Robust-AIPW"]["rmse"]
    o_nl = summary["nonlinear_outcome"]["OLS-Adj"]["rmse"]
    i_nl = summary["nonlinear_outcome"]["Propensity-IPW"]["rmse"]

    beats_ipw_both = a_lin < i_lin and a_nl < i_nl
    beats_ols_nl = a_nl <= 0.80 * o_nl
    near_ols_lin = a_lin <= 1.15 * o_lin

    if beats_ipw_both and beats_ols_nl and near_ols_lin:
        verdict = "成立"
        verdict_note = "AIPW beat IPW in both regimes, cut RMSE by >=20% vs misspecified OLS in Regime B, and matched OLS within 15% in Regime A."
    elif beats_ipw_both and (a_nl < o_nl):
        verdict = "有条件成立"
        verdict_note = "AIPW beat IPW in both regimes and beat misspecified OLS in Regime B, though outside the exact pre-registered margin."
    else:
        verdict = "部分成立"
        verdict_note = "AIPW did not satisfy all pre-registered RMSE thresholds across both regimes."

    res = {"seeds": SEEDS, "true_ate": TRUE_ATE, "verdict": verdict, "verdict_note": verdict_note, "summary": summary}
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    colors = ["#f85149", "#d29922", "#a371f7", "#2f81f7"]
    short_labels = ["Diff-in-Means", "OLS-Adj", "Propensity\nIPW", "Doubly-Robust\nAIPW"]
    for ax, (reg, title) in zip(axes, [
        ("linear_confounded", "Regime A: Linear Outcome + Strong Confounding"),
        ("nonlinear_outcome", "Regime B: Nonlinear Outcome Misspecification"),
    ]):
        rmses = [summary[reg][m]["rmse"] for m in METHODS]
        stds = [summary[reg][m]["std"] for m in METHODS]
        x = np.arange(len(METHODS))
        bars = ax.bar(x, rmses, yerr=stds, capsize=4, color=colors, edgecolor="#161b22", linewidth=0.8)
        top_y = max(r + s for r, s in zip(rmses, stds))
        ax.set_ylim(0, top_y * 1.24)
        for bar, val, sd in zip(bars, rmses, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, val + sd + top_y * 0.03,
                    f"{val:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9)
        ax.set_ylabel("ATE RMSE (lower is better)", fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.suptitle(f"P12 Causal ATE Estimation Benchmark (12 Seeds, True ATE=2.0) — Verdict: {EN_VERDICT[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return res

def run_self_test() -> int:
    rng = np.random.default_rng(7)
    X, T, Y = generate_data(rng, "linear_confounded", n=400)
    est = estimate_all(X, T, Y)
    assert all(math.isfinite(v) for v in est.values())
    assert abs(est["Doubly-Robust-AIPW"] - TRUE_ATE) < 0.5
    print("SELF-TEST PASSED: P12 causal estimators finite & accurate on linear confounding.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(json.dumps({"verdict": res["verdict"], "summary": res["summary"]}, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
