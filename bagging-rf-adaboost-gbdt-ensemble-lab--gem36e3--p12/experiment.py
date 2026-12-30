#!/usr/bin/env python3
"""P12 Exploratory R&D: Bagging, RF-Stump, AdaBoost, and GBDT on noisy binary classification (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3601, 3613))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def make_data(rng, n_train=240, n_test=240, noise=0.20):
    def gen(n):
        X = rng.uniform(-2.0, 2.0, size=(n, 6))
        # Non-linear target depending on features 0, 1, 2
        score = (X[:, 0]**2 + X[:, 1]**2 - 1.8) + 0.6 * np.sin(1.5 * X[:, 2])
        y = np.where(score >= 0, 1, -1)
        flip = rng.random(n) < noise
        y = np.where(flip, -y, y)
        return X, y
    return gen(n_train), gen(n_test)

def fit_stump(X, y, w, feat_idx=None):
    n, d = X.shape
    feats = range(d) if feat_idx is None else feat_idx
    best = (1e9, 0, 0.0, 1)
    for j in feats:
        col = X[:, j]
        ths = np.quantile(col, [0.15, 0.3, 0.45, 0.55, 0.7, 0.85])
        for th in ths:
            for pol in (1, -1):
                pred = np.where(col >= th, pol, -pol)
                err = float(np.sum(w[pred != y]))
                if err < best[0]:
                    best = (err, j, float(th), pol)
    return best

def pred_stump(st, X):
    _, j, th, pol = st
    return np.where(X[:, j] >= th, pol, -pol)

def run_bagging(Xtr, ytr, Xte, rng, T=25, rf=False):
    n, d = Xtr.shape
    preds = np.zeros(len(Xte))
    for _ in range(T):
        idx = rng.integers(0, n, size=n)
        fi = rng.choice(d, size=max(2, d // 2), replace=False) if rf else None
        st = fit_stump(Xtr[idx], ytr[idx], np.full(n, 1.0 / n), feat_idx=fi)
        preds += pred_stump(st, Xte)
    return np.where(preds >= 0, 1, -1)

def run_adaboost(Xtr, ytr, Xte, T=25):
    n = len(ytr)
    w = np.full(n, 1.0 / n)
    preds = np.zeros(len(Xte))
    for _ in range(T):
        err, j, th, pol = fit_stump(Xtr, ytr, w)
        err = min(max(err, 1e-4), 0.4999)
        alpha = 0.5 * math.log((1.0 - err) / err)
        p_tr = pred_stump((err, j, th, pol), Xtr)
        w *= np.exp(-alpha * ytr * p_tr)
        w /= np.sum(w)
        preds += alpha * pred_stump((err, j, th, pol), Xte)
    return np.where(preds >= 0, 1, -1)

def run_gbdt(Xtr, ytr, Xte, T=25, lr=0.25):
    # Logistic loss gradient boosting with 1-level regression stumps
    F_tr = np.zeros(len(ytr))
    F_te = np.zeros(len(Xte))
    y01 = (ytr == 1).astype(float)
    for _ in range(T):
        p = 1.0 / (1.0 + np.exp(-np.clip(F_tr, -10, 10)))
        grad = y01 - p
        # Find best regression stump minimizing SSE on grad
        best = (1e18, 0, 0.0, 0.0, 0.0)
        for j in range(Xtr.shape[1]):
            col = Xtr[:, j]
            for th in np.quantile(col, [0.15, 0.3, 0.45, 0.55, 0.7, 0.85]):
                left = col < th
                right = ~left
                if left.sum() < 3 or right.sum() < 3:
                    continue
                vl, vr = float(grad[left].mean()), float(grad[right].mean())
                sse = float(np.sum((grad[left] - vl)**2) + np.sum((grad[right] - vr)**2))
                if sse < best[0]:
                    best = (sse, j, float(th), vl, vr)
        _, j, th, vl, vr = best
        F_tr += lr * np.where(Xtr[:, j] < th, vl, vr)
        F_te += lr * np.where(Xte[:, j] < th, vl, vr)
    return np.where(F_te >= 0, 1, -1)

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Bagging", "RF-Stump", "AdaBoost", "GBDT"]
    acc = {m: [] for m in methods}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        (Xtr, ytr), (Xte, yte) = make_data(rng, noise=0.20)
        acc["Bagging"].append(float(np.mean(run_bagging(Xtr, ytr, Xte, rng, rf=False) == yte)))
        acc["RF-Stump"].append(float(np.mean(run_bagging(Xtr, ytr, Xte, rng, rf=True) == yte)))
        acc["AdaBoost"].append(float(np.mean(run_adaboost(Xtr, ytr, Xte) == yte)))
        acc["GBDT"].append(float(np.mean(run_gbdt(Xtr, ytr, Xte) == yte)))

    t_gb_bag, d_gb_bag = paired_t(acc["GBDT"], acc["Bagging"])
    t_ada_bag, d_ada_bag = paired_t(acc["AdaBoost"], acc["Bagging"])
    t_gb_ada, d_gb_ada = paired_t(acc["GBDT"], acc["AdaBoost"])
    t_rf_bag, d_rf_bag = paired_t(acc["RF-Stump"], acc["Bagging"])

    # Under 20% label noise, check honestly whether GBDT beats BOTH Bagging and AdaBoost
    if t_gb_bag > T_CRIT and t_gb_ada > T_CRIT:
        verdict = "成立"
    elif t_gb_bag > T_CRIT or t_ada_bag > T_CRIT:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-36e3",
        "slot": "P12",
        "seeds": SEEDS,
        "noise_rate": 0.20,
        "mean_accuracy": {m: round(float(np.mean(acc[m])), 4) for m in methods},
        "std_accuracy": {m: round(float(np.std(acc[m], ddof=1)), 4) for m in methods},
        "paired_t": {
            "GBDT_vs_Bagging": {"t": round(t_gb_bag, 3), "mean_diff": round(d_gb_bag, 4)},
            "AdaBoost_vs_Bagging": {"t": round(t_ada_bag, 3), "mean_diff": round(d_ada_bag, 4)},
            "GBDT_vs_AdaBoost": {"t": round(t_gb_ada, 3), "mean_diff": round(d_gb_ada, 4)},
            "RF_vs_Bagging": {"t": round(t_rf_bag, 3), "mean_diff": round(d_rf_bag, 4)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("CONDITIONAL" if verdict == "有条件成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7.6, 4.4), dpi=130)
    means = [np.mean(acc[m]) for m in methods]
    stds = [np.std(acc[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#58a6ff", "#ffa657", "#3fb950"]
    bars = ax.bar(methods, means, yerr=stds, capsize=4, color=colors)
    top = max(m + s for m, s in zip(means, stds))
    ax.set_ylim(0.45, max(0.75, top + 0.06))
    for b_bar, val, err in zip(bars, means, stds):
        ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + 0.012, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Test Accuracy")
    ax.set_title(f"P12 Ensemble Comparison at 20% Label Noise (Verdict: {summary['verdict_en']})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        rng = np.random.default_rng(7)
        (Xtr, ytr), (Xte, yte) = make_data(rng, n_train=80, n_test=80, noise=0.05)
        for p in (run_bagging(Xtr, ytr, Xte, rng), run_adaboost(Xtr, ytr, Xte), run_gbdt(Xtr, ytr, Xte)):
            assert set(np.unique(p)).issubset({-1, 1})
        print("[PASS] P12 ensemble self-test")
        sys.exit(0)
    run_benchmark()
