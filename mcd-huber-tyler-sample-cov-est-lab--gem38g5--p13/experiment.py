#!/usr/bin/env python3
"""Batch 38 P13: Contaminated Covariance Estimation (Sample vs Fast-MCD vs Huber-M vs Tyler-M)."""
import argparse, json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3801, 3813))
T_CRIT = 2.201

def cov_sample(X):
    Xc = X - np.mean(X, axis=0, keepdims=True)
    return (Xc.T @ Xc) / (len(X) - 1)

def cov_huber_m(X, iters=30, c=2.5):
    n, d = X.shape
    mu = np.median(X, axis=0)
    S = np.eye(d) * np.median(np.var(X, axis=0))
    for _ in range(iters):
        Xc = X - mu
        S_inv = np.linalg.inv(S + 1e-6 * np.eye(d))
        md2 = np.sum((Xc @ S_inv) * Xc, axis=1)
        w = np.where(md2 <= c*c, 1.0, (c*c) / np.maximum(md2, 1e-12))
        mu = (w[:, None] * X).sum(axis=0) / np.sum(w)
        Xc = X - mu
        S = (Xc.T * w) @ Xc / n
    # Consistency scaling factor via median Mahalanobis distance vs chi2_d median (~d*(1-2/(9d))^3)
    Xc = X - mu
    md2 = np.sum((Xc @ np.linalg.inv(S + 1e-6 * np.eye(d))) * Xc, axis=1)
    chi2_med = d * (1.0 - 2.0 / (9.0 * d)) ** 3
    return S * (float(np.median(md2)) / chi2_med)

def cov_tyler_m(X, iters=40):
    n, d = X.shape
    mu = np.median(X, axis=0)
    Xc = X - mu
    S = np.eye(d)
    for _ in range(iters):
        S_inv = np.linalg.inv(S + 1e-6 * np.eye(d))
        md2 = np.maximum(np.sum((Xc @ S_inv) * Xc, axis=1), 1e-12)
        S_new = (d / n) * ((Xc.T / md2) @ Xc)
        S = S_new / (np.trace(S_new) / d)
    # Rescale shape matrix to match median Mahalanobis distance
    md2 = np.sum((Xc @ np.linalg.inv(S + 1e-6 * np.eye(d))) * Xc, axis=1)
    chi2_med = d * (1.0 - 2.0 / (9.0 * d)) ** 3
    return S * (float(np.median(md2)) / chi2_med)

def cov_fast_mcd(X, h_frac=0.75, n_init=8, c_steps=8, rng=None):
    n, d = X.shape
    h = max(d + 2, int(n * h_frac))
    best_det = float("inf")
    best_S = None
    best_mu = None
    for _ in range(n_init):
        idx = rng.choice(n, size=d + 2, replace=False)
        sub = X[idx]
        mu = np.mean(sub, axis=0)
        S = np.cov(sub, rowvar=False) + 1e-4 * np.eye(d)
        for _ in range(c_steps):
            Xc = X - mu
            md2 = np.sum((Xc @ np.linalg.inv(S + 1e-6 * np.eye(d))) * Xc, axis=1)
            keep = np.argsort(md2)[:h]
            sub = X[keep]
            mu = np.mean(sub, axis=0)
            S = np.cov(sub, rowvar=False) + 1e-6 * np.eye(d)
        sign, logdet = np.linalg.slogdet(S)
        if sign > 0 and logdet < best_det:
            best_det = logdet; best_S = S; best_mu = mu
    Xc = X - best_mu
    md2 = np.sum((Xc @ np.linalg.inv(best_S + 1e-6 * np.eye(d))) * Xc, axis=1)
    chi2_med = d * (1.0 - 2.0 / (9.0 * d)) ** 3
    return best_S * (float(np.median(md2)) / chi2_med)

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return (0.0 if sd < 1e-12 else float(np.mean(d) / (sd / math.sqrt(len(d))))), float(np.mean(d))

def self_test():
    rng = np.random.default_rng(7)
    Sigma = np.eye(4)
    X = rng.multivariate_normal(np.zeros(4), Sigma, size=200)
    assert np.linalg.norm(cov_huber_m(X) - Sigma, "fro") < 1.0
    assert np.linalg.norm(cov_tyler_m(X) - Sigma, "fro") < 1.0
    print("[PASS] P13 Robust Covariance self-test")

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Sample-Cov", "Fast-MCD", "Huber-M", "Tyler-M"]
    frob_err = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        d, n = 8, 240
        idx = np.arange(d)
        Sigma_true = 0.65 ** np.abs(idx[:, None] - idx[None, :])
        n_out = int(0.15 * n)
        X_in = rng.multivariate_normal(np.zeros(d), Sigma_true, size=n - n_out)
        # Heavy-tailed adversarial leverage cluster
        shift = np.full(d, 5.0)
        X_out = rng.multivariate_normal(shift, 9.0 * np.eye(d), size=n_out)
        X = np.vstack([X_in, X_out])
        norm_true = np.linalg.norm(Sigma_true, "fro")

        ests = {
            "Sample-Cov": cov_sample(X),
            "Fast-MCD": cov_fast_mcd(X, rng=np.random.default_rng(seed + 50)),
            "Huber-M": cov_huber_m(X),
            "Tyler-M": cov_tyler_m(X),
        }
        for m in methods:
            frob_err[m].append(float(np.linalg.norm(ests[m] - Sigma_true, "fro") / norm_true))

    t_mcd_smp, d_mcd_smp = paired_t(frob_err["Fast-MCD"], frob_err["Sample-Cov"])
    t_mcd_hub, d_mcd_hub = paired_t(frob_err["Fast-MCD"], frob_err["Huber-M"])
    t_mcd_tyl, d_mcd_tyl = paired_t(frob_err["Fast-MCD"], frob_err["Tyler-M"])

    # H1: Fast-MCD achieves significantly lower relative Frobenius error than Sample-Cov, Huber-M, and Tyler-M under 15% clustered outliers
    if t_mcd_smp < -T_CRIT and t_mcd_hub < -T_CRIT and t_mcd_tyl < -T_CRIT:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif t_mcd_smp < -T_CRIT and (t_mcd_hub < -T_CRIT or t_mcd_tyl < -T_CRIT):
        verdict, verdict_en = "部分成立", "PARTIAL"
    elif t_mcd_smp < -T_CRIT:
        verdict, verdict_en = "有条件成立", "CONDITIONAL"
    else:
        verdict, verdict_en = "已否证", "FALSIFIED"

    summary = {
        "batch_id": "20261231-gem-38g5",
        "slot": "P13",
        "seeds": SEEDS,
        "mean_rel_frob_err": {m: round(float(np.mean(frob_err[m])), 4) for m in methods},
        "std_rel_frob_err": {m: round(float(np.std(frob_err[m], ddof=1)), 4) for m in methods},
        "paired_t_frob_err": {
            "FastMCD_vs_Sample": {"t": round(t_mcd_smp, 3), "mean_diff": round(d_mcd_smp, 4)},
            "FastMCD_vs_HuberM": {"t": round(t_mcd_hub, 3), "mean_diff": round(d_mcd_hub, 4)},
            "FastMCD_vs_TylerM": {"t": round(t_mcd_tyl, 3), "mean_diff": round(d_mcd_tyl, 4)},
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(8.2, 4.5), dpi=130)
    ms = [np.mean(frob_err[m]) for m in methods]
    ss = [np.std(frob_err[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#3fb950", "#58a6ff", "#ffa657"]
    bars = ax.bar(methods, ms, yerr=ss, capsize=5, color=colors)
    top = max(m + s for m, s in zip(ms, ss))
    ax.set_ylim(0, top * 1.25)
    for b_bar, val, err in zip(bars, ms, ss):
        ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top * 0.035, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Relative Frobenius Error ||S_hat - S||_F / ||S||_F")
    ax.set_title(f"P13 15% Leverage-Contaminated Covariance (Verdict: {verdict_en})", fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test: self_test()
    else: run_benchmark()
