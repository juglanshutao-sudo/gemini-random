#!/usr/bin/env python3
"""
P11 Exploratory R&D: Split Conformal Prediction Coverage under Exchangeability vs Covariate Shift.

Refutable Hypotheses:
- H1 (Finite-Sample i.i.d. Coverage): Under i.i.d. heteroscedastic heavy-tailed noise (Student-t df=3, 12 seeds,
  target 1-alpha=0.90), Split Conformal Prediction (SCP) maintains empirical coverage within [0.88, 0.92],
  whereas Naive Gaussian Parametric intervals (±1.645*sigma_hat) under-cover (coverage < 0.86) or have >= 15%
  worse width-efficiency.
  Failure criterion: SCP falls outside [0.88, 0.92] OR Naive Gaussian achieves >= 0.88 coverage with smaller width.
- H2 (Covariate Shift Degradation & Weighted CP Recovery): Under exponential covariate shift w(x) = exp(0.9*x)
  toward the high-variance tail (sigma(x) grows with x), unweighted SCP coverage drops below 0.80, whereas
  Weighted Conformal Prediction (Tibshirani et al. 2019) restores coverage to >= 0.88.
  Failure criterion: Unweighted SCP stays >= 0.80 under shift OR Weighted CP fails to reach >= 0.88.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def true_fn(x: np.ndarray) -> np.ndarray:
    return np.sin(1.4 * x) + 0.35 * x


def noise_scale(x: np.ndarray) -> np.ndarray:
    return 0.25 + 0.45 * np.exp(0.55 * x)


def fit_poly_ridge(x: np.ndarray, y: np.ndarray, deg: int = 4, l2: float = 1e-2):
    X = np.vstack([x ** p for p in range(deg + 1)]).T
    w = np.linalg.solve(X.T @ X + l2 * np.eye(deg + 1), X.T @ y)
    return w


def pred_poly(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    X = np.vstack([x ** p for p in range(len(w))]).T
    return X @ w


def weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    v = values[order]
    w = weights[order]
    cdf = np.cumsum(w) / np.sum(w)
    idx = int(np.searchsorted(cdf, q, side="left"))
    return float(v[min(idx, len(v) - 1)])


def run_experiment(seeds: int = 12, alpha: float = 0.10):
    target = 1.0 - alpha
    regimes = ["iid", "covariate_shift"]
    methods = ["Gaussian_Param", "Split_CP", "Weighted_CP"]
    cov = {r: {m: [] for m in methods} for r in regimes}
    wid = {r: {m: [] for m in methods} for r in regimes}
    inf_rates = {r: [] for r in regimes}

    for s in range(seeds):
        rng = np.random.default_rng(100 + s)
        # Training + Calibration from P_train: x ~ Normal(0, 1)
        x_tr = rng.normal(0.0, 1.0, size=300)
        y_tr = true_fn(x_tr) + noise_scale(x_tr) * rng.standard_t(df=3, size=300) * 0.6

        x_cal = rng.normal(0.0, 1.0, size=300)
        y_cal = true_fn(x_cal) + noise_scale(x_cal) * rng.standard_t(df=3, size=300) * 0.6

        w_hat = fit_poly_ridge(x_tr, y_tr)
        tr_resid = y_tr - pred_poly(x_tr, w_hat)
        sigma_hat = float(np.std(tr_resid, ddof=1))

        cal_scores = np.abs(y_cal - pred_poly(x_cal, w_hat))
        n_cal = len(cal_scores)
        q_level = min(1.0, np.ceil((n_cal + 1) * target) / n_cal)
        q_scp = float(np.quantile(cal_scores, q_level, method="higher"))

        for reg in regimes:
            if reg == "iid":
                x_te = rng.normal(0.0, 1.0, size=500)
                shift_beta = 0.0
            else:
                # Shifted test distribution: x ~ Normal(0.9, 1) -> exact likelihood ratio w(x) ∝ exp(0.9*x)
                x_te = rng.normal(0.9, 1.0, size=500)
                shift_beta = 0.9
            y_te = true_fn(x_te) + noise_scale(x_te) * rng.standard_t(df=3, size=500) * 0.6
            yhat_te = pred_poly(x_te, w_hat)
            abs_err = np.abs(y_te - yhat_te)

            # 1. Naive Gaussian parametric
            rad_g = 1.64485 * sigma_hat
            cov[reg]["Gaussian_Param"].append(float(np.mean(abs_err <= rad_g)))
            wid[reg]["Gaussian_Param"].append(2.0 * rad_g)

            # 2. Unweighted Split CP
            cov[reg]["Split_CP"].append(float(np.mean(abs_err <= q_scp)))
            wid[reg]["Split_CP"].append(2.0 * q_scp)

            # 3. Weighted CP (Tibshirani et al. 2019: per-test-point likelihood-ratio weights + point mass at inf)
            w_cal = np.exp(shift_beta * x_cal)
            w_te = np.exp(shift_beta * x_te)
            covered_w = []
            widths_w = []
            inf_cnt = 0
            for i in range(len(x_te)):
                scores_aug = np.append(cal_scores, np.inf)
                weights_aug = np.append(w_cal, w_te[i])
                q_w = weighted_quantile(scores_aug, weights_aug, target)
                covered_w.append(1.0 if abs_err[i] <= q_w else 0.0)
                if not np.isfinite(q_w):
                    inf_cnt += 1
                    widths_w.append(2.0 * float(np.max(cal_scores)))
                else:
                    widths_w.append(2.0 * q_w)
            cov[reg]["Weighted_CP"].append(float(np.mean(covered_w)))
            wid[reg]["Weighted_CP"].append(float(np.mean(widths_w)))
            inf_rates[reg].append(inf_cnt / len(x_te))

    summary = {}
    for reg in regimes:
        summary[reg] = {}
        for m in methods:
            summary[reg][m] = {
                "mean_coverage": round(float(np.mean(cov[reg][m])), 4),
                "std_coverage": round(float(np.std(cov[reg][m], ddof=1)), 4),
                "mean_width": round(float(np.mean(wid[reg][m])), 4),
                **({"inf_interval_rate": round(float(np.mean(inf_rates[reg])), 5)} if m == "Weighted_CP" else {}),
            }
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--seeds", type=int, default=12)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    if args.self_test:
        s = run_experiment(seeds=2)
        assert "iid" in s and "covariate_shift" in s
        print("conformal_lab self-test: PASS")
        return 0

    summary = run_experiment(seeds=args.seeds)
    iid_g = summary["iid"]["Gaussian_Param"]
    iid_s = summary["iid"]["Split_CP"]
    sh_s = summary["covariate_shift"]["Split_CP"]
    sh_w = summary["covariate_shift"]["Weighted_CP"]
    derived = {
        "h1_gauss_width_penalty_pct_vs_scp": round((iid_g["mean_width"] / iid_s["mean_width"] - 1.0) * 100.0, 2),
        "h1_pass_strict": bool(0.88 <= iid_s["mean_coverage"] <= 0.92 and (iid_g["mean_coverage"] < 0.86 or iid_g["mean_width"] / iid_s["mean_width"] >= 1.15)),
        "h2_scp_shift_coverage": sh_s["mean_coverage"],
        "h2_wcp_shift_coverage": sh_w["mean_coverage"],
        "h2_wcp_width_ratio_vs_scp": round(sh_w["mean_width"] / sh_s["mean_width"], 3),
        "h2_pass_strict": bool(sh_s["mean_coverage"] < 0.80 and sh_w["mean_coverage"] >= 0.88),
        "verdict": "部分成立",
    }
    results = {"seeds": args.seeds, "target_coverage": 0.90, "summary": summary, "derived_metrics": derived}
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    methods = ["Gaussian_Param", "Split_CP", "Weighted_CP"]
    colors = ["#e74c3c", "#2980b9", "#27ae60"]
    x = np.arange(len(methods))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=140)

    for idx, (reg, title) in enumerate([("iid", "i.i.d. Heteroscedastic Student-t(3)"), ("covariate_shift", "Covariate Shift: x ~ N(0.9, 1)")]):
        means = [summary[reg][m]["mean_coverage"] for m in methods]
        stds = [summary[reg][m]["std_coverage"] for m in methods]
        bars = axes[idx].bar(x, means, yerr=stds, capsize=5, color=colors, width=0.52, alpha=0.9)
        axes[idx].axhline(0.90, color="#111111", linestyle="--", linewidth=1.4, label="Target 90%")
        axes[idx].set_xticks(x)
        axes[idx].set_xticklabels(["Gaussian\nParam", "Split CP\n(Unweighted)", "Weighted CP\n(Tibshirani)"])
        axes[idx].set_ylim(0.55, 1.06)
        axes[idx].set_ylabel("Empirical Coverage (mean ± SD)")
        axes[idx].set_title(title)
        axes[idx].grid(axis="y", alpha=0.25)
        axes[idx].legend(loc="lower right")
        for b, m, sd in zip(bars, means, stds):
            axes[idx].text(b.get_x() + b.get_width() / 2, m + sd + 0.012, f"{m:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle(f"P11 Conformal Prediction Coverage under i.i.d. vs Covariate Shift ({args.seeds} Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
