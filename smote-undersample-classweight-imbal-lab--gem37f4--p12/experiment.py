#!/usr/bin/env python3
"""P12 Exploratory R&D: Plain, ClassWeight, Undersample, and SMOTE logistic regression on 1:19 imbalance (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3701, 3713))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -20, 20)))

def make_imbalanced(rng, n_neg=950, n_pos=50, d=6):
    X0 = rng.normal(0.0, 1.0, size=(n_neg, d))
    mu1 = np.array([1.2, 0.9, -0.7, 0.4, 0.0, 0.0])
    X1 = rng.normal(mu1, 1.05, size=(n_pos, d))
    X = np.vstack([X0, X1])
    y = np.concatenate([np.zeros(n_neg), np.ones(n_pos)])
    perm = rng.permutation(len(y))
    return X[perm], y[perm]

def fit_logreg(X, y, sample_w=None, steps=180, lr=0.25, l2=1e-2):
    n, d = X.shape
    w = np.zeros(d); b = 0.0
    sw = np.ones(n) if sample_w is None else sample_w
    sw = sw / np.mean(sw)
    for _ in range(steps):
        p = sigmoid(X @ w + b)
        diff = (p - y) * sw
        w -= lr * ((X.T @ diff) / n + l2 * w)
        b -= lr * float(np.mean(diff))
    return w, b

def smote_oversample(X, y, rng, k=5, factor=8):
    pos = X[y == 1]
    n_pos = len(pos)
    synth = []
    # Pairwise distances among minority class
    dists = np.linalg.norm(pos[:, None, :] - pos[None, :, :], axis=2)
    np.fill_diagonal(dists, 1e9)
    nn_idx = np.argsort(dists, axis=1)[:, :min(k, n_pos - 1)]
    for _ in range(n_pos * factor):
        i = int(rng.integers(0, n_pos))
        j = int(nn_idx[i, rng.integers(0, nn_idx.shape[1])])
        lam = float(rng.random())
        synth.append(pos[i] + lam * (pos[j] - pos[i]))
    X_new = np.vstack([X, np.array(synth)])
    y_new = np.concatenate([y, np.ones(len(synth))])
    return X_new, y_new

def f1_score(probs, y, th=0.5):
    pred = (probs >= th).astype(int)
    tp = int(np.sum((pred == 1) & (y == 1)))
    fp = int(np.sum((pred == 1) & (y == 0)))
    fn = int(np.sum((pred == 0) & (y == 1)))
    return float(2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) > 0 else 0.0

def pr_auc(probs, y):
    order = np.argsort(-probs)
    y_s = y[order]
    tp = np.cumsum(y_s)
    fp = np.cumsum(1 - y_s)
    prec = tp / np.maximum(tp + fp, 1)
    rec = tp / max(np.sum(y_s), 1)
    rec = np.concatenate([[0.0], rec])
    prec = np.concatenate([[1.0], prec])
    return float(np.sum((rec[1:] - rec[:-1]) * prec[1:]))

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Plain-LR", "ClassWeight", "Undersample", "SMOTE"]
    f1s = {m: [] for m in methods}
    pra = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        Xtr, ytr = make_imbalanced(rng, 950, 50)
        Xte, yte = make_imbalanced(rng, 950, 50)

        w0, b0 = fit_logreg(Xtr, ytr)
        sw = np.where(ytr == 1, np.sum(ytr == 0) / np.sum(ytr == 1), 1.0)
        w1, b1 = fit_logreg(Xtr, ytr, sample_w=sw)
        neg_idx = rng.choice(np.where(ytr == 0)[0], size=int(np.sum(ytr == 1)) * 2, replace=False)
        pos_idx = np.where(ytr == 1)[0]
        u_idx = np.concatenate([neg_idx, pos_idx])
        w2, b2 = fit_logreg(Xtr[u_idx], ytr[u_idx])
        Xs, ys = smote_oversample(Xtr, ytr, rng)
        w3, b3 = fit_logreg(Xs, ys)

        for m, (w, b) in [("Plain-LR",(w0,b0)), ("ClassWeight",(w1,b1)), ("Undersample",(w2,b2)), ("SMOTE",(w3,b3))]:
            p = sigmoid(Xte @ w + b)
            f1s[m].append(f1_score(p, yte, 0.5))
            pra[m].append(pr_auc(p, yte))

    t_sm_pl_f1, d_sm_pl_f1 = paired_t(f1s["SMOTE"], f1s["Plain-LR"])
    t_sm_cw_f1, d_sm_cw_f1 = paired_t(f1s["SMOTE"], f1s["ClassWeight"])
    t_sm_cw_pr, d_sm_cw_pr = paired_t(pra["SMOTE"], pra["ClassWeight"])
    t_sm_pl_pr, d_sm_pl_pr = paired_t(pra["SMOTE"], pra["Plain-LR"])
    t_cw_pl_f1, d_cw_pl_f1 = paired_t(f1s["ClassWeight"], f1s["Plain-LR"])

    # H1: SMOTE beats Plain-LR AND ClassWeight on both F1 and PR-AUC
    if t_sm_pl_f1 > T_CRIT and t_sm_cw_f1 > T_CRIT and t_sm_cw_pr > T_CRIT and t_sm_pl_pr > T_CRIT:
        verdict = "成立"
    elif t_sm_pl_f1 > T_CRIT or t_cw_pl_f1 > T_CRIT:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-37f4",
        "slot": "P12",
        "seeds": SEEDS,
        "mean_f1": {m: round(float(np.mean(f1s[m])), 4) for m in methods},
        "mean_pr_auc": {m: round(float(np.mean(pra[m])), 4) for m in methods},
        "paired_t": {
            "SMOTE_vs_Plain_F1": {"t": round(t_sm_pl_f1, 3), "mean_diff": round(d_sm_pl_f1, 4)},
            "SMOTE_vs_ClassWeight_F1": {"t": round(t_sm_cw_f1, 3), "mean_diff": round(d_sm_cw_f1, 4)},
            "SMOTE_vs_ClassWeight_PRAUC": {"t": round(t_sm_cw_pr, 3), "mean_diff": round(d_sm_cw_pr, 4)},
            "SMOTE_vs_Plain_PRAUC": {"t": round(t_sm_pl_pr, 3), "mean_diff": round(d_sm_pl_pr, 4)},
            "ClassWeight_vs_Plain_F1": {"t": round(t_cw_pl_f1, 3), "mean_diff": round(d_cw_pl_f1, 4)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("PARTIAL" if verdict == "部分成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#58a6ff", "#ffa657", "#3fb950"]
    for ax, data, title in [
        (axes[0], f1s, "Test F1 @ th=0.5 (higher=better)"),
        (axes[1], pra, "Test PR-AUC (higher=better)"),
    ]:
        ms = [np.mean(data[m]) for m in methods]
        ss = [np.std(data[m], ddof=1) for m in methods]
        bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
        top = max(m + s for m, s in zip(ms, ss))
        ax.set_ylim(0, max(0.85, top * 1.26))
        for b_bar, val, err in zip(bars, ms, ss):
            ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.035, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle(f"P12 Imbalanced 1:19 Classification (Verdict: {summary['verdict_en']})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        rng = np.random.default_rng(1)
        X, y = make_imbalanced(rng, 190, 10)
        w, b = fit_logreg(X, y)
        p = sigmoid(X @ w + b)
        assert 0.0 <= pr_auc(p, y) <= 1.0 and 0.0 <= f1_score(p, y) <= 1.0
        print("[PASS] P12 imbalanced classification self-test")
        sys.exit(0)
    run_benchmark()
