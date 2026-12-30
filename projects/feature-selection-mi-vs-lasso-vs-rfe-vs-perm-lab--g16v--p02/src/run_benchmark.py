"""V2 Benchmark for Feature Selection: Multi-Family Evaluators (Ridge + KRR), CV-Lasso, Step-1 RFE, Full Y-Axis."""
from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from feature_selectors import (
    select_mutual_info,
    select_lasso_cd,
    select_rfe_ridge,
    select_permutation_krr,
    generate_regime_data,
    _fit_krr_rbf,
    _pred_krr_rbf,
    _fit_ridge,
)


def support_f1(selected: np.ndarray, true_idx: np.ndarray) -> float:
    s, t = set(map(int, selected)), set(map(int, true_idx))
    tp = len(s & t)
    return 0.0 if tp == 0 else (2.0 * tp) / (len(s) + len(t))


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2)) + 1e-12
    return 1.0 - ss_res / ss_tot


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["linear_sparse", "collinear_groups", "nonlinear_interaction", "noisy_redundant"]
    methods = ["Mutual Info", "L1 Lasso (CV)", "Ridge RFE (step=1)", "Perm Imp (KRR)"]
    seeds = list(range(301, 313))
    k_sel = 5

    metrics = {
        "metadata": {
            "n": 260, "d": 40, "k_true": 5, "seeds": seeds,
            "evaluators": ["RBF KRR (nonlinear)", "Linear Ridge (linear)"],
            "lasso_tuning": "internal 3-fold CV",
            "rfe_step": 1,
        },
        "regimes": {},
    }

    for reg in regimes:
        metrics["regimes"][reg] = {}
        for m in methods:
            f1s, r2_krrs, r2_ridges, ms_list = [], [], [], []
            for sd in seeds:
                X, y, true_idx = generate_regime_data(reg, n=260, d=40, seed=sd)
                X_tr, y_tr = X[:180], y[:180]
                X_te, y_te = X[180:], y[180:]
                t0 = time.perf_counter()
                if m == "Mutual Info":
                    sel, _ = select_mutual_info(X_tr, y_tr, k=k_sel)
                elif m == "L1 Lasso (CV)":
                    sel, _ = select_lasso_cd(X_tr, y_tr, k=k_sel, lam=None)
                elif m == "Ridge RFE (step=1)":
                    sel, _ = select_rfe_ridge(X_tr, y_tr, k=k_sel, alpha=1.0, step=1)
                else:
                    sel, _ = select_permutation_krr(X_tr, y_tr, k=k_sel, seed=sd)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                f1s.append(support_f1(sel, true_idx))
                # Dual downstream evaluators: RBF KRR + Linear Ridge
                gamma = 1.0 / k_sel
                coef = _fit_krr_rbf(X_tr[:, sel], y_tr, gamma=gamma, alpha=0.1)
                r2_krrs.append(r2_score(y_te, _pred_krr_rbf(X_te[:, sel], X_tr[:, sel], coef, gamma)))
                w_lin = _fit_ridge(X_tr[:, sel], y_tr, alpha=0.5)
                r2_ridges.append(r2_score(y_te, X_te[:, sel] @ w_lin))
                ms_list.append(dt_ms)
            metrics["regimes"][reg][m] = {
                "f1_median": round(float(np.median(f1s)), 4),
                "f1_p25": round(float(np.percentile(f1s, 25)), 4),
                "f1_p75": round(float(np.percentile(f1s, 75)), 4),
                "r2_krr_median": round(float(np.median(r2_krrs)), 4),
                "r2_krr_p25": round(float(np.percentile(r2_krrs, 25)), 4),
                "r2_krr_p75": round(float(np.percentile(r2_krrs, 75)), 4),
                "r2_ridge_median": round(float(np.median(r2_ridges)), 4),
                "runtime_median_ms": round(float(np.median(ms_list)), 4),
                "runtime_p25_ms": round(float(np.percentile(ms_list, 25)), 4),
                "runtime_p75_ms": round(float(np.percentile(ms_list, 75)), 4),
            }

    (out_dir / "fs_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.1), dpi=160)
    colors = {"Mutual Info": "#059669", "L1 Lasso (CV)": "#2563eb", "Ridge RFE (step=1)": "#d97706", "Perm Imp (KRR)": "#dc2626"}
    reg_labels = ["Linear\nSparse", "Collinear\n(ρ=0.94)", "Nonlinear\n(XOR/sin)", "Low-SNR\nNoisy"]
    xpos = np.arange(len(regimes))

    # Panel A: Support Recovery F1
    ax = axes[0]
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["f1_median"] for r in regimes]
        lo = [med[j] - metrics["regimes"][regimes[j]][m]["f1_p25"] for j in range(len(regimes))]
        hi = [metrics["regimes"][regimes[j]][m]["f1_p75"] - med[j] for j in range(len(regimes))]
        ax.errorbar(xpos + (i - 1.5) * 0.16, med, yerr=[lo, hi], fmt="o-", color=colors[m], capsize=3.5, lw=1.7, label=m)
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("A. Support Recovery F1 (Median & IQR)")
    ax.set_ylabel("F1 Score (k = 5)")
    ax.legend(fontsize=7.8, loc="lower left")

    # Panel B: Test R² (KRR) with UNCLIPPED negative y-axis!
    ax = axes[1]
    min_r2 = 0.0
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["r2_krr_median"] for r in regimes]
        p25s = [metrics["regimes"][r][m]["r2_krr_p25"] for r in regimes]
        min_r2 = min(min_r2, min(p25s))
        lo = [med[j] - p25s[j] for j in range(len(regimes))]
        hi = [metrics["regimes"][regimes[j]][m]["r2_krr_p75"] - med[j] for j in range(len(regimes))]
        ax.errorbar(xpos + (i - 1.5) * 0.16, med, yerr=[lo, hi], fmt="s-", color=colors[m], capsize=3.5, lw=1.7, label=m)
    ax.axhline(0.0, color="#111827", ls="--", lw=1.0, alpha=0.7)
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_ylim(min(-0.35, min_r2 - 0.08), 1.05)
    ax.set_title("B. Held-Out Test R² (KRR, Unclipped Negative Axis)")
    ax.set_ylabel("Test R² (Median & IQR)")

    # Panel C: Runtime (log-y so fast methods' IQR bars are clearly readable!)
    ax = axes[2]
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["runtime_median_ms"] for r in regimes]
        lo = [med[j] - metrics["regimes"][regimes[j]][m]["runtime_p25_ms"] for j in range(len(regimes))]
        hi = [metrics["regimes"][regimes[j]][m]["runtime_p75_ms"] - med[j] for j in range(len(regimes))]
        ax.errorbar(xpos + (i - 1.5) * 0.16, med, yerr=[lo, hi], fmt="^-", color=colors[m], capsize=3.5, lw=1.7, label=m)
    ax.set_yscale("log")
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_title("C. Selection Runtime (ms, log, Median & IQR)")
    ax.set_ylabel("Runtime (ms, log)")

    fig.suptitle("Feature Selection Benchmark (V2, n=260, d=40, 12 seeds): CV-Lasso, Step-1 RFE & Unclipped R²", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "fs_benchmark.png")
    plt.close(fig)
    print("P02 V2 benchmark complete.")


if __name__ == "__main__":
    main()
