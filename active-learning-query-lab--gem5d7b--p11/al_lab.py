#!/usr/bin/env python3
"""
P11 Exploratory R&D: Active Learning Query Strategies under Label Budget & Class Imbalance.

Refutable Hypotheses:
- H1 (Sample Efficiency on Balanced Data): On a nonlinear 2D two-moons + clusters task with RBF features,
  Margin Sampling and Query-by-Committee (QBC) achieve >= 25% label reduction to reach 90% test accuracy
  compared to Random Sampling (10 seeds).
  Failure criterion: Both Margin and QBC require > 75% of Random's label budget to reach 90% accuracy.
- H2 (Imbalance Robustness): Under 10:1 class imbalance, Margin/QBC outperform Random by >= +0.06 macro-F1
  at mid-budget (N=60 labels), whereas Core-Set (k-center diversity) lags Margin by >= 0.03 macro-F1.
  Failure criterion: Neither Margin nor QBC exceeds Random by >= 0.06 macro-F1, or Core-Set matches/beats Margin.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def make_dataset(seed: int, n_samples: int = 800, minority_ratio: float = 0.5):
    rng = np.random.default_rng(seed)
    n1 = int(n_samples * minority_ratio)
    n0 = n_samples - n1
    # Nonlinear concentric crescent + offset cluster
    t0 = rng.uniform(0, np.pi, n0)
    x0 = np.column_stack([np.cos(t0) + rng.normal(0, 0.22, n0), np.sin(t0) + rng.normal(0, 0.22, n0)])
    t1 = rng.uniform(0, np.pi, n1)
    x1 = np.column_stack([1.0 - np.cos(t1) + rng.normal(0, 0.22, n1), 0.35 - np.sin(t1) + rng.normal(0, 0.22, n1)])
    X = np.vstack([x0, x1])
    y = np.concatenate([np.zeros(n0, dtype=int), np.ones(n1, dtype=int)])
    perm = rng.permutation(len(y))
    X, y = X[perm], y[perm]
    # Fixed RBF random Fourier features (D=32) for fast, convex logistic regression
    rf_rng = np.random.default_rng(1000 + seed)
    W = rf_rng.normal(0, 1.4, size=(2, 32))
    b = rf_rng.uniform(0, 2 * np.pi, size=(1, 32))
    Phi = np.sqrt(2.0 / 32.0) * np.cos(X @ W + b)
    return X, Phi, y


def fit_logreg(Phi: np.ndarray, y: np.ndarray, l2: float = 1e-2, steps: int = 120, lr: float = 0.8):
    n, d = Phi.shape
    w = np.zeros(d)
    bias = 0.0
    # Class-balanced weighting for fair macro-F1 under imbalance
    n_pos = max(1, int(np.sum(y == 1)))
    n_neg = max(1, int(np.sum(y == 0)))
    sw = np.where(y == 1, n / (2.0 * n_pos), n / (2.0 * n_neg))
    for _ in range(steps):
        z = np.clip(Phi @ w + bias, -20, 20)
        p = 1.0 / (1.0 + np.exp(-z))
        err = (p - y) * sw
        grad_w = (Phi.T @ err) / n + l2 * w
        grad_b = float(np.mean(err))
        w -= lr * grad_w
        bias -= lr * grad_b
    return w, bias


def predict_proba(Phi: np.ndarray, w: np.ndarray, bias: float) -> np.ndarray:
    z = np.clip(Phi @ w + bias, -20, 20)
    return 1.0 / (1.0 + np.exp(-z))


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    f1s = []
    for cls in (0, 1):
        tp = int(np.sum((y_true == cls) & (y_pred == cls)))
        fp = int(np.sum((y_true != cls) & (y_pred == cls)))
        fn = int(np.sum((y_true == cls) & (y_pred != cls)))
        denom = 2 * tp + fp + fn
        f1s.append(0.0 if denom == 0 else (2.0 * tp) / denom)
    return float(np.mean(f1s))


def select_batch(strategy: str, X_pool, Phi_pool, labeled_idx, unlabeled_idx, y_pool, batch_size: int, rng):
    if strategy == "Random":
        return rng.choice(unlabeled_idx, size=batch_size, replace=False).tolist()

    if strategy == "CoreSet":
        # Greedy k-center diversity in raw 2D feature space
        chosen = []
        ref = list(labeled_idx)
        rem = list(unlabeled_idx)
        for _ in range(batch_size):
            X_ref = X_pool[ref]
            X_rem = X_pool[rem]
            dists = np.min(np.sum((X_rem[:, None, :] - X_ref[None, :, :]) ** 2, axis=2), axis=1)
            pick = rem[int(np.argmax(dists))]
            chosen.append(pick)
            ref.append(pick)
            rem.remove(pick)
        return chosen

    w, b = fit_logreg(Phi_pool[labeled_idx], y_pool[labeled_idx])
    p = predict_proba(Phi_pool[unlabeled_idx], w, b)

    if strategy == "Entropy":
        eps = 1e-9
        ent = -(p * np.log(p + eps) + (1 - p) * np.log(1 - p + eps))
        top = np.argsort(ent)[-batch_size:]
        return [int(unlabeled_idx[i]) for i in top]

    if strategy == "Margin":
        margin = np.abs(p - 0.5)
        top = np.argsort(margin)[:batch_size]
        return [int(unlabeled_idx[i]) for i in top]

    if strategy == "QBC":
        # 5 bootstrap committee members; rank by vote/probability disagreement variance
        preds = []
        for _ in range(5):
            boot = rng.choice(labeled_idx, size=len(labeled_idx), replace=True)
            if len(np.unique(y_pool[boot])) < 2:
                boot = labeled_idx
            wb, bb = fit_logreg(Phi_pool[boot], y_pool[boot], steps=80)
            preds.append(predict_proba(Phi_pool[unlabeled_idx], wb, bb))
        var = np.var(np.vstack(preds), axis=0)
        top = np.argsort(var)[-batch_size:]
        return [int(unlabeled_idx[i]) for i in top]

    raise ValueError(strategy)


def run_experiment(minority_ratio: float, seeds: int = 10, init_n: int = 12, batch_size: int = 6, rounds: int = 18):
    strategies = ["Random", "Entropy", "Margin", "QBC", "CoreSet"]
    budgets = [init_n + r * batch_size for r in range(rounds + 1)]
    acc_curves = {s: np.zeros((seeds, len(budgets))) for s in strategies}
    f1_curves = {s: np.zeros((seeds, len(budgets))) for s in strategies}

    for s_idx in range(seeds):
        X, Phi, y = make_dataset(seed=200 + s_idx, n_samples=800, minority_ratio=minority_ratio)
        X_pool, Phi_pool, y_pool = X[:500], Phi[:500], y[:500]
        Phi_test, y_test = Phi[500:], y[500:]

        # Stratified initial seed set ensuring both classes present
        rng0 = np.random.default_rng(500 + s_idx)
        pos_idx = np.where(y_pool == 1)[0]
        neg_idx = np.where(y_pool == 0)[0]
        n_init_pos = max(2, min(init_n // 2, len(pos_idx) // 4))
        init_lab = np.concatenate([
            rng0.choice(pos_idx, size=n_init_pos, replace=False),
            rng0.choice(neg_idx, size=init_n - n_init_pos, replace=False),
        ]).tolist()

        for strat in strategies:
            rng = np.random.default_rng(900 + s_idx)
            labeled = list(init_lab)
            unlabeled = [i for i in range(len(y_pool)) if i not in set(labeled)]
            for r in range(rounds + 1):
                w, b = fit_logreg(Phi_pool[labeled], y_pool[labeled])
                probs = predict_proba(Phi_test, w, b)
                preds = (probs >= 0.5).astype(int)
                acc_curves[strat][s_idx, r] = float(np.mean(preds == y_test))
                f1_curves[strat][s_idx, r] = macro_f1(y_test, preds)
                if r < rounds:
                    picks = select_batch(strat, X_pool, Phi_pool, labeled, unlabeled, y_pool, batch_size, rng)
                    labeled.extend(picks)
                    pick_set = set(picks)
                    unlabeled = [i for i in unlabeled if i not in pick_set]

    return budgets, acc_curves, f1_curves


def labels_to_target(budgets, mean_curve, target: float):
    for b, v in zip(budgets, mean_curve):
        if v >= target:
            return int(b)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=10)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        b, acc, f1 = run_experiment(0.5, seeds=2, rounds=3)
        assert len(b) == 4 and acc["Margin"].shape == (2, 4)
        print("al_lab self-test: PASS")
        return 0

    b_bal, acc_bal, f1_bal = run_experiment(0.5, seeds=args.seeds)
    b_imb, acc_imb, f1_imb = run_experiment(0.10, seeds=args.seeds)

    bal_summary = {}
    for s in acc_bal:
        m = acc_bal[s].mean(axis=0)
        bal_summary[s] = {
            "acc_at_60": round(float(m[b_bal.index(60)]), 4),
            "acc_final": round(float(m[-1]), 4),
            "labels_to_90pct_acc": labels_to_target(b_bal, m, 0.90),
        }

    imb_summary = {}
    for s in f1_imb:
        m = f1_imb[s].mean(axis=0)
        imb_summary[s] = {
            "macro_f1_at_60": round(float(m[b_imb.index(60)]), 4),
            "macro_f1_final": round(float(m[-1]), 4),
        }

    results = {
        "seeds": args.seeds,
        "budgets": b_bal,
        "balanced_50_50": bal_summary,
        "imbalanced_10_to_1": imb_summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)
    colors = {"Random": "#7f8c8d", "Entropy": "#e67e22", "Margin": "#2980b9", "QBC": "#27ae60", "CoreSet": "#8e44ad"}
    for s in colors:
        mb = acc_bal[s].mean(axis=0)
        sb = acc_bal[s].std(axis=0) / np.sqrt(args.seeds)
        ls = "--" if s == "Entropy" else "-"
        axes[0].plot(b_bal, mb, label=(s + " (=Margin)" if s == "Entropy" else s), color=colors[s], linewidth=2, linestyle=ls, zorder=(5 if s == "Entropy" else 3))
        axes[0].fill_between(b_bal, mb - sb, mb + sb, color=colors[s], alpha=0.12)

        mi = f1_imb[s].mean(axis=0)
        si = f1_imb[s].std(axis=0) / np.sqrt(args.seeds)
        axes[1].plot(b_imb, mi, label=(s + " (=Margin)" if s == "Entropy" else s), color=colors[s], linewidth=2, linestyle=ls, zorder=(5 if s == "Entropy" else 3))
        axes[1].fill_between(b_imb, mi - si, mi + si, color=colors[s], alpha=0.12)

    axes[0].axhline(0.90, color="#c0392b", linestyle="--", linewidth=1, label="90% Target")
    axes[0].set_title("Balanced (50:50) — Test Accuracy vs Labels")
    axes[0].set_xlabel("Labeled Pool Size")
    axes[0].set_ylabel("Test Accuracy (mean ± SE)")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)

    axes[1].set_title("Imbalanced (10:1) — Macro-F1 vs Labels")
    axes[1].set_xlabel("Labeled Pool Size")
    axes[1].set_ylabel("Test Macro-F1 (mean ± SE)")
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=8)

    fig.suptitle(f"P11 Active Learning Query Strategies ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
