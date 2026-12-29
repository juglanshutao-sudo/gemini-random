#!/usr/bin/env python3
"""
P13 Exploratory R&D (V3): 19:1 (5% positive) Imbalanced Classification —
Threshold Tuning vs Class Weighting vs SMOTE (both fixed t=0.5 and validation-tuned thresholds).
- Fixed V2 reviewer finding: added CW_Tuned and SMOTE_Tuned alongside t=0.5 so F1 comparison is 100% fair.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))


def make_imbalanced_data(rng: np.random.Generator, n: int, d: int = 12, pos_rate: float = 0.05):
    n_pos = int(round(n * pos_rate))
    n_neg = n - n_pos
    mu_pos = np.zeros(d)
    mu_pos[:4] = [1.15, 0.95, -0.85, 0.75]
    x_neg = rng.normal(0.0, 1.0, size=(n_neg, d))
    x_pos = rng.normal(0.0, 1.0, size=(n_pos, d)) + mu_pos
    x = np.vstack([x_neg, x_pos])
    y = np.concatenate([np.zeros(n_neg, dtype=int), np.ones(n_pos, dtype=int)])
    perm = rng.permutation(n)
    return x[perm], y[perm]


def fit_logreg(x: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None, lr: float = 0.25, steps: int = 300, l2: float = 1e-2):
    n, d = x.shape
    w = np.zeros(d, dtype=float)
    b = 0.0
    sw = np.ones(n, dtype=float) if sample_weight is None else sample_weight.astype(float)
    sw_sum = float(np.sum(sw))
    for _ in range(steps):
        p = sigmoid(x @ w + b)
        diff = (p - y) * sw
        grad_w = (x.T @ diff) / sw_sum + l2 * w
        grad_b = float(np.sum(diff)) / sw_sum
        w -= lr * grad_w
        b -= lr * grad_b
    return w, b


def smote_oversample(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, k_nn: int = 5):
    x_pos = x[y == 1]
    x_neg = x[y == 0]
    n_need = len(x_neg) - len(x_pos)
    if n_need <= 0 or len(x_pos) < 2:
        return x, y
    d2 = np.sum((x_pos[:, None, :] - x_pos[None, :, :]) ** 2, axis=2)
    np.fill_diagonal(d2, np.inf)
    nn_idx = np.argsort(d2, axis=1)[:, : min(k_nn, len(x_pos) - 1)]
    synth = np.empty((n_need, x.shape[1]), dtype=float)
    for i in range(n_need):
        base = int(rng.integers(0, len(x_pos)))
        nb = int(nn_idx[base, int(rng.integers(0, nn_idx.shape[1]))])
        alpha = float(rng.random())
        synth[i] = x_pos[base] + alpha * (x_pos[nb] - x_pos[base])
    x_out = np.vstack([x_neg, x_pos, synth])
    y_out = np.concatenate([np.zeros(len(x_neg), dtype=int), np.ones(len(x_pos) + n_need, dtype=int)])
    return x_out, y_out


def f1_score(y_true: np.ndarray, probs: np.ndarray, thresh: float) -> float:
    pred = (probs >= thresh).astype(int)
    tp = int(np.sum((pred == 1) & (y_true == 1)))
    fp = int(np.sum((pred == 1) & (y_true == 0)))
    fn = int(np.sum((pred == 0) & (y_true == 1)))
    denom = 2 * tp + fp + fn
    return float(2 * tp / denom) if denom > 0 else 0.0


def pr_auc(y_true: np.ndarray, probs: np.ndarray) -> float:
    order = np.argsort(-probs)
    y_s = y_true[order]
    n_pos = int(np.sum(y_s))
    if n_pos == 0:
        return 0.0
    tps = np.cumsum(y_s)
    prec = tps / np.arange(1, len(y_s) + 1)
    rec = tps / n_pos
    rec_prev = np.concatenate([[0.0], rec[:-1]])
    return float(np.sum((rec - rec_prev) * prec))


def tune_threshold(y_val: np.ndarray, p_val: np.ndarray) -> float:
    grid = np.linspace(0.05, 0.90, 86)
    return float(max(grid, key=lambda t: f1_score(y_val, p_val, float(t))))


def run_experiment(seeds: int = 12, out_dir: Path | None = None) -> dict:
    methods = ["Base_t05", "Threshold_Tuned", "CW_t05", "CW_Tuned", "SMOTE_t05", "SMOTE_Tuned"]
    store = {m: {"f1": [], "pr_auc": [], "brier": []} for m in methods}

    for s in range(seeds):
        rng = np.random.default_rng(1300 + s)
        x_tr, y_tr = make_imbalanced_data(rng, 2000)
        x_va, y_va = make_imbalanced_data(rng, 1000)
        x_te, y_te = make_imbalanced_data(rng, 3000)

        w0, b0 = fit_logreg(x_tr, y_tr)
        p_va0, p_te0 = sigmoid(x_va @ w0 + b0), sigmoid(x_te @ w0 + b0)
        t_opt0 = tune_threshold(y_va, p_va0)

        pos_w = float(np.sum(y_tr == 0) / max(1, np.sum(y_tr == 1)))
        sw = np.where(y_tr == 1, pos_w, 1.0)
        w_cw, b_cw = fit_logreg(x_tr, y_tr, sample_weight=sw)
        p_va_cw, p_te_cw = sigmoid(x_va @ w_cw + b_cw), sigmoid(x_te @ w_cw + b_cw)
        t_opt_cw = tune_threshold(y_va, p_va_cw)

        x_sm, y_sm = smote_oversample(x_tr, y_tr, rng)
        w_sm, b_sm = fit_logreg(x_sm, y_sm)
        p_va_sm, p_te_sm = sigmoid(x_va @ w_sm + b_sm), sigmoid(x_te @ w_sm + b_sm)
        t_opt_sm = tune_threshold(y_va, p_va_sm)

        evals = [
            ("Base_t05", p_te0, 0.5),
            ("Threshold_Tuned", p_te0, t_opt0),
            ("CW_t05", p_te_cw, 0.5),
            ("CW_Tuned", p_te_cw, t_opt_cw),
            ("SMOTE_t05", p_te_sm, 0.5),
            ("SMOTE_Tuned", p_te_sm, t_opt_sm),
        ]
        for name, probs, thr in evals:
            store[name]["f1"].append(f1_score(y_te, probs, thr))
            store[name]["pr_auc"].append(pr_auc(y_te, probs))
            store[name]["brier"].append(float(np.mean((probs - y_te) ** 2)))

    summary = {}
    for m in methods:
        summary[m] = {
            "mean_f1": round(float(np.mean(store[m]["f1"])), 4),
            "std_f1": round(float(np.std(store[m]["f1"], ddof=1)), 4),
            "mean_pr_auc": round(float(np.mean(store[m]["pr_auc"])), 4),
            "mean_brier": round(float(np.mean(store[m]["brier"])), 4),
            "std_brier": round(float(np.std(store[m]["brier"], ddof=1)), 4),
        }

    base_brier = summary["Base_t05"]["mean_brier"]
    res = {
        "seeds": seeds,
        "imbalance_ratio": "19:1 (5% positive)",
        "summary": summary,
        "derived_metrics": {
            "h1_tt_f1_gain": round(summary["Threshold_Tuned"]["mean_f1"] - summary["Base_t05"]["mean_f1"], 4),
            "h1_cw_tuned_f1_gain": round(summary["CW_Tuned"]["mean_f1"] - summary["Base_t05"]["mean_f1"], 4),
            "h1_smote_tuned_f1_gain": round(summary["SMOTE_Tuned"]["mean_f1"] - summary["Base_t05"]["mean_f1"], 4),
            "h2_smote_brier_ratio_vs_base": round(summary["SMOTE_Tuned"]["mean_brier"] / max(base_brier, 1e-9), 2),
            "h2_cw_brier_ratio_vs_base": round(summary["CW_Tuned"]["mean_brier"] / max(base_brier, 1e-9), 2),
            "h2_smote_minus_base_prauc": round(summary["SMOTE_Tuned"]["mean_pr_auc"] - summary["Base_t05"]["mean_pr_auc"], 4),
        },
    }

    if out_dir is not None:
        (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6), dpi=150)
        plot_m = ["Base_t05", "Threshold_Tuned", "CW_t05", "CW_Tuned", "SMOTE_t05", "SMOTE_Tuned"]
        labels = ["Base\n(t=0.5)", "Thresh\nTuned", "CW\n(t=0.5)", "CW\nTuned", "SMOTE\n(t=0.5)", "SMOTE\nTuned"]
        colors = ["#7f8c8d", "#28b463", "#5dade2", "#2471a3", "#ec7063", "#cb4335"]
        for ax, key, std_k, title, ylab in [
            (axes[0], "mean_f1", "std_f1", "Minority F1 Score (Fixed t=0.5 vs Tuned)", "Minority-Class F1 (mean ± SD)"),
            (axes[1], "mean_brier", "std_brier", "Probability Calibration Distortion (Brier)", "Brier Score (Lower = Better)"),
        ]:
            means = [summary[m][key] for m in plot_m]
            stds = [summary[m][std_k] for m in plot_m]
            bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, width=0.58)
            ax.set_title(title, fontsize=11)
            ax.set_ylabel(ylab)
            ax.set_ylim(0, max(means) * 1.32)
            ax.grid(axis="y", alpha=0.25)
            for bar, mv, sv in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2, mv + sv + max(means) * 0.03, f"{mv:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        fig.suptitle(f"P13 Imbalanced Classification (5% Pos): Fair Threshold Comparison & Brier Distortion ({seeds} Seeds, V3)", fontsize=12, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
        plt.close(fig)
    return res


def run_self_tests() -> int:
    rng = np.random.default_rng(42)
    x, y = make_imbalanced_data(rng, 500)
    xs, ys = smote_oversample(x, y, rng)
    assert int(np.sum(ys == 1)) == int(np.sum(ys == 0))
    print("imbalance_lab self-test: PASS")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    res = run_experiment(args.seeds, Path(__file__).resolve().parent)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
