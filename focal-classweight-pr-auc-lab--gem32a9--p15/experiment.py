#!/usr/bin/env python3
"""
P15 Exploratory R&D Lab: Imbalanced Binary Classification (1:20 Minority Ratio)
Compares Standard-LogReg, ClassWeighted-LogReg, Focal-Loss-LogReg, and Platt-Calibrated-Focal
on Clean-Separable vs Overlapping-Boundary regimes across 12 seeds (3201..3212), measuring PR-AUC & Brier Score.
"""
import argparse
import json
import math
import os
import numpy as np
from scipy.optimize import minimize
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3201, 3213))
T_CRIT_11 = 2.201


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -35.0, 35.0)
    return 1.0 / (1.0 + np.exp(-z))


def add_intercept(X: np.ndarray) -> np.ndarray:
    return np.hstack([np.ones((X.shape[0], 1)), X])


def average_precision(y_true: np.ndarray, scores: np.ndarray) -> float:
    order = np.argsort(-scores)
    y_sorted = y_true[order]
    n_pos = int(np.sum(y_sorted))
    if n_pos == 0:
        return 0.0
    tp = np.cumsum(y_sorted)
    ranks = np.arange(1, len(y_sorted) + 1)
    prec = tp / ranks
    return float(np.sum(prec * y_sorted) / n_pos)


def brier_score(y_true: np.ndarray, probs: np.ndarray) -> float:
    return float(np.mean((probs - y_true) ** 2))


def fit_logreg(X: np.ndarray, y: np.ndarray, pos_weight: float = 1.0, l2: float = 1e-2) -> np.ndarray:
    Xb = add_intercept(X)
    w = np.where(y == 1, pos_weight, 1.0)

    def obj(theta):
        z = Xb @ theta
        p = sigmoid(z)
        eps = 1e-12
        loss = -np.mean(w * (y * np.log(p + eps) + (1.0 - y) * np.log(1.0 - p + eps))) + 0.5 * l2 * np.sum(theta[1:] ** 2)
        grad = (Xb.T @ (w * (p - y))) / len(y)
        grad[1:] += l2 * theta[1:]
        return float(loss), grad

    res = minimize(obj, np.zeros(Xb.shape[1]), jac=True, method="L-BFGS-B", options={"maxiter": 200})
    return res.x


def fit_focal_logreg(X: np.ndarray, y: np.ndarray, alpha: float = 0.75, gamma: float = 2.0, l2: float = 1e-2) -> np.ndarray:
    Xb = add_intercept(X)
    alpha_t = np.where(y == 1, alpha, 1.0 - alpha)

    def obj(theta):
        z = Xb @ theta
        p = sigmoid(z)
        eps = 1e-12
        pt = np.where(y == 1, p, 1.0 - p)
        pt = np.clip(pt, eps, 1.0 - eps)
        loss = -np.mean(alpha_t * ((1.0 - pt) ** gamma) * np.log(pt)) + 0.5 * l2 * np.sum(theta[1:] ** 2)
        # Exact analytical derivative of focal loss wrt logit z
        # dL/dz = alpha_t * (1-pt)^(gamma-1) * [ gamma * pt * log(pt) - (1-pt) ] * (d(pt)/dz)
        # where d(pt)/dz = (2y - 1) * pt * (1 - pt)
        # Simplifies cleanly:
        sign = 2.0 * y - 1.0
        dl_dpt = -alpha_t * (((1.0 - pt) ** gamma) / pt - gamma * ((1.0 - pt) ** (gamma - 1.0)) * np.log(pt))
        dpt_dz = sign * pt * (1.0 - pt)
        dl_dz = dl_dpt * dpt_dz
        grad = (Xb.T @ dl_dz) / len(y)
        grad[1:] += l2 * theta[1:]
        return float(loss), grad

    res = minimize(obj, np.zeros(Xb.shape[1]), jac=True, method="L-BFGS-B", options={"maxiter": 200})
    return res.x


def fit_platt_scaling(logits_val: np.ndarray, y_val: np.ndarray) -> np.ndarray:
    def obj(ab):
        z = ab[0] * logits_val + ab[1]
        p = sigmoid(z)
        eps = 1e-12
        loss = -np.mean(y_val * np.log(p + eps) + (1.0 - y_val) * np.log(1.0 - p + eps)) + 1e-4 * (ab[0] - 1.0) ** 2
        diff = p - y_val
        g0 = float(np.mean(diff * logits_val)) + 2e-4 * (ab[0] - 1.0)
        g1 = float(np.mean(diff))
        return float(loss), np.array([g0, g1])

    res = minimize(obj, np.array([1.0, 0.0]), jac=True, method="L-BFGS-B", options={"maxiter": 100})
    return res.x


def generate_imbalanced(seed: int, regime: str, n_total: int = 2100):
    rng = np.random.default_rng(seed)
    n_pos = n_total // 21  # ~1:20 minority ratio (100 pos, 2000 neg)
    n_neg = n_total - n_pos
    d = 6
    if regime == "clean_separable":
        X_neg = rng.normal(0.0, 1.0, size=(n_neg, d))
        mu_pos = np.array([1.3, -1.1, 0.9, -0.7, 0.5, -0.4])
        X_pos = rng.normal(mu_pos, 1.0, size=(n_pos, d))
    elif regime == "overlapping_boundary":
        # Mixture with hard negatives close to positive cluster
        n_hard = n_neg // 6
        X_neg_easy = rng.normal(0.0, 1.0, size=(n_neg - n_hard, d))
        X_neg_hard = rng.normal(np.array([0.8, -0.6, 0.5, -0.3, 0.2, -0.2]), 0.9, size=(n_hard, d))
        X_neg = np.vstack([X_neg_easy, X_neg_hard])
        mu_pos = np.array([1.0, -0.8, 0.7, -0.5, 0.35, -0.3])
        X_pos = rng.normal(mu_pos, 1.15, size=(n_pos, d))
    else:
        raise ValueError(regime)

    # Stratified 50% / 20% / 30% split (exact 1:20 minority ratio in train=1050, val=420, test=630)
    X_neg = X_neg[rng.permutation(n_neg)]
    X_pos = X_pos[rng.permutation(n_pos)]
    def _mk(n0_sl, n1_sl):
        Xk = np.vstack([X_neg[n0_sl], X_pos[n1_sl]])
        yk = np.concatenate([np.zeros(Xk.shape[0] - len(X_pos[n1_sl]), dtype=float), np.ones(len(X_pos[n1_sl]), dtype=float)])
        p = rng.permutation(len(yk))
        return Xk[p], yk[p]
    X_tr, y_tr = _mk(slice(0, 1000), slice(0, 50))
    X_val, y_val = _mk(slice(1000, 1400), slice(50, 70))
    X_te, y_te = _mk(slice(1400, 2000), slice(70, 100))
    return X_tr, y_tr, X_val, y_val, X_te, y_te


def paired_t_test(a: list, b: list, lower_is_better: bool) -> dict:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    se = sd_d / math.sqrt(len(diff))
    t_stat = mean_d / se if se > 1e-12 else 0.0
    wins = int(np.sum(diff < 0.0)) if lower_is_better else int(np.sum(diff > 0.0))
    return {
        "mean_diff": round(mean_d, 6),
        "sd_diff": round(sd_d, 6),
        "t_stat": round(t_stat, 4),
        "significant": bool(abs(t_stat) > T_CRIT_11),
        "seed_wins": wins,
        "total_seeds": len(diff),
    }


def run_benchmark() -> dict:
    regimes = ["clean_separable", "overlapping_boundary"]
    methods = ["Standard-LogReg", "ClassWeighted-LogReg", "Focal-Loss-LogReg", "Platt-Calibrated-CW", "Platt-Calibrated-Focal"]
    raw = {r: {m: {"pr_auc": [], "brier": []} for m in methods} for r in regimes}

    for regime in regimes:
        for seed in SEEDS:
            X_tr, y_tr, X_val, y_val, X_te, y_te = generate_imbalanced(seed, regime)
            Xb_val = add_intercept(X_val)
            Xb_te = add_intercept(X_te)

            # Fair split: train all base models on X_tr; fit Platt calibration on X_val for both CW and Focal
            pos_ratio = float(np.sum(y_tr == 0) / max(1.0, np.sum(y_tr == 1)))
            th_std = fit_logreg(X_tr, y_tr, pos_weight=1.0)
            th_cw = fit_logreg(X_tr, y_tr, pos_weight=pos_ratio)
            th_foc = fit_focal_logreg(X_tr, y_tr, alpha=0.75, gamma=2.0)
            ab_platt_cw = fit_platt_scaling(Xb_val @ th_cw, y_val)
            ab_platt_foc = fit_platt_scaling(Xb_val @ th_foc, y_val)

            preds = {
                "Standard-LogReg": sigmoid(Xb_te @ th_std),
                "ClassWeighted-LogReg": sigmoid(Xb_te @ th_cw),
                "Focal-Loss-LogReg": sigmoid(Xb_te @ th_foc),
                "Platt-Calibrated-CW": sigmoid(ab_platt_cw[0] * (Xb_te @ th_cw) + ab_platt_cw[1]),
                "Platt-Calibrated-Focal": sigmoid(ab_platt_foc[0] * (Xb_te @ th_foc) + ab_platt_foc[1]),
            }
            for m, p in preds.items():
                raw[regime][m]["pr_auc"].append(average_precision(y_te, p))
                raw[regime][m]["brier"].append(brier_score(y_te, p))

    summary = {}
    for r in regimes:
        summary[r] = {}
        for m in methods:
            ap = raw[r][m]["pr_auc"]
            br = raw[r][m]["brier"]
            summary[r][m] = {
                "pr_auc_mean": round(float(np.mean(ap)), 4),
                "pr_auc_sd": round(float(np.std(ap, ddof=1)), 4),
                "brier_mean": round(float(np.mean(br)), 5),
                "brier_sd": round(float(np.std(br, ddof=1)), 5),
            }

    tests = {
        "clean_platt_vs_cw_brier": paired_t_test(raw["clean_separable"]["Platt-Calibrated-Focal"]["brier"], raw["clean_separable"]["ClassWeighted-LogReg"]["brier"], True),
        "clean_platt_vs_focal_brier": paired_t_test(raw["clean_separable"]["Platt-Calibrated-Focal"]["brier"], raw["clean_separable"]["Focal-Loss-LogReg"]["brier"], True),
        "overlap_platt_vs_cw_brier": paired_t_test(raw["overlapping_boundary"]["Platt-Calibrated-Focal"]["brier"], raw["overlapping_boundary"]["ClassWeighted-LogReg"]["brier"], True),
        "overlap_platt_vs_focal_brier": paired_t_test(raw["overlapping_boundary"]["Platt-Calibrated-Focal"]["brier"], raw["overlapping_boundary"]["Focal-Loss-LogReg"]["brier"], True),
        "clean_platt_vs_std_prauc": paired_t_test(raw["clean_separable"]["Platt-Calibrated-Focal"]["pr_auc"], raw["clean_separable"]["Standard-LogReg"]["pr_auc"], False),
        "overlap_platt_vs_std_prauc": paired_t_test(raw["overlapping_boundary"]["Platt-Calibrated-Focal"]["pr_auc"], raw["overlapping_boundary"]["Standard-LogReg"]["pr_auc"], False),
        "clean_platt_vs_std_brier": paired_t_test(raw["clean_separable"]["Platt-Calibrated-Focal"]["brier"], raw["clean_separable"]["Standard-LogReg"]["brier"], True),
        "overlap_platt_vs_std_brier": paired_t_test(raw["overlapping_boundary"]["Platt-Calibrated-Focal"]["brier"], raw["overlapping_boundary"]["Standard-LogReg"]["brier"], True),
    }

    c1_brier = all(
        tests[k]["significant"] and tests[k]["mean_diff"] < 0
        for k in ["clean_platt_vs_cw_brier", "clean_platt_vs_focal_brier", "overlap_platt_vs_cw_brier", "overlap_platt_vs_focal_brier"]
    )
    # Matching or exceeding Standard-LogReg on PR-AUC (i.e. not significantly worse than Standard-LogReg)
    c2_prauc_clean = not (tests["clean_platt_vs_std_prauc"]["significant"] and tests["clean_platt_vs_std_prauc"]["mean_diff"] < 0)
    c3_prauc_overlap = not (tests["overlap_platt_vs_std_prauc"]["significant"] and tests["overlap_platt_vs_std_prauc"]["mean_diff"] < 0)

    if c1_brier and c2_prauc_clean and c3_prauc_overlap:
        verdict, verdict_en = "成立", "Supported"
    elif c1_brier and (c2_prauc_clean or c3_prauc_overlap):
        verdict, verdict_en = "有条件成立", "Conditionally Supported"
    elif c1_brier:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    return {
        "project_id": "focal-classweight-pr-auc-lab--gem32a9--p15",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT_11,
        "summary": summary,
        "paired_t_tests": tests,
        "criteria": {
            "c1_platt_improves_brier_vs_cw_and_focal_both_regimes": c1_brier,
            "c2_clean_prauc_not_worse_than_std": c2_prauc_clean,
            "c3_overlap_prauc_not_worse_than_std": c3_prauc_overlap,
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }


def make_plot(res: dict, out_path: str) -> None:
    methods = ["Standard-LogReg", "ClassWeighted-LogReg", "Focal-Loss-LogReg", "Platt-Calibrated-CW", "Platt-Calibrated-Focal"]
    short_labels = ["Std\nLogReg", "Class-\nWtd", "Focal\nLoss", "Platt-\nCW", "Platt-\nFocal"]
    colors = ["#475569", "#2563eb", "#0d9488", "#7c3aed", "#d97706"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=150)
    panels = [
        ("overlapping_boundary", "pr_auc", "Overlapping (1:20): PR-AUC", "PR-AUC (higher=better)"),
        ("clean_separable", "brier", "Clean (1:20): Brier Score", "Brier Score (lower=better)"),
        ("overlapping_boundary", "brier", "Overlapping (1:20): Brier Score", "Brier Score (lower=better)"),
    ]

    for ax, (regime, metric, title, ylabel) in zip(axes, panels):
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
        ax.set_ylabel(ylabel, fontsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for idx, bar in enumerate(bars):
            val = means[idx]
            sd = sds[idx]
            lbl = f"{val:.3f}"
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + sd + top_y * 0.03,
                lbl,
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
            )

    fig.suptitle(
        f"P15 Imbalanced Classification (1:20 Ratio, 12 Seeds) | Verdict: {res['verdict_en']}",
        fontsize=12,
        fontweight="bold",
        y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_path)
    plt.close(fig)


def self_test() -> None:
    # 1. AP and Brier sanity
    y = np.array([1, 0, 1, 0], dtype=float)
    s = np.array([0.9, 0.2, 0.8, 0.1], dtype=float)
    assert abs(average_precision(y, s) - 1.0) < 1e-12
    assert brier_score(y, s) < 0.03
    # 2. Numerical gradient check for focal loss
    rng = np.random.default_rng(99)
    X = rng.normal(0, 1, size=(40, 3))
    y_bin = (rng.random(40) < 0.2).astype(float)
    Xb = add_intercept(X)
    alpha_t = np.where(y_bin == 1, 0.75, 0.25)
    gamma = 2.0

    def focal_loss_only(th):
        p = sigmoid(Xb @ th)
        pt = np.clip(np.where(y_bin == 1, p, 1.0 - p), 1e-12, 1.0 - 1e-12)
        return float(-np.mean(alpha_t * ((1.0 - pt) ** gamma) * np.log(pt)))

    th0 = rng.normal(0, 0.3, size=4)
    p = sigmoid(Xb @ th0)
    pt = np.clip(np.where(y_bin == 1, p, 1.0 - p), 1e-12, 1.0 - 1e-12)
    sign = 2.0 * y_bin - 1.0
    dl_dpt = -alpha_t * (((1.0 - pt) ** gamma) / pt - gamma * ((1.0 - pt) ** (gamma - 1.0)) * np.log(pt))
    ana_grad = (Xb.T @ (dl_dpt * sign * pt * (1.0 - pt))) / len(y_bin)
    eps = 1e-6
    num_grad = np.zeros_like(th0)
    for i in range(len(th0)):
        e = np.zeros_like(th0)
        e[i] = eps
        num_grad[i] = (focal_loss_only(th0 + e) - focal_loss_only(th0 - e)) / (2 * eps)
    assert np.max(np.abs(ana_grad - num_grad)) < 1e-5, f"Focal grad mismatch: {ana_grad} vs {num_grad}"
    print("P15 self-test: 2/2 PASSED (incl. analytical vs finite-diff focal gradient)")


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
