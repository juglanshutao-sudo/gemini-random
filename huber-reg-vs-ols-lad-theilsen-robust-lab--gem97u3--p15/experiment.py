#!/usr/bin/env python3
"""Exploratory R&D (P15): Huber M-Estimation vs OLS, LAD (L1) & Theil-Sen Robust Regression Lab."""
import json, math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [9751 + i for i in range(12)]
T_CRIT_DF11 = 2.201
TRUE_SLOPE = 2.5
TRUE_INTERCEPT = -1.0

def fit_ols(x, y):
    X = np.column_stack([x, np.ones_like(x)])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    return float(beta[0]), float(beta[1])

def fit_huber_irls(x, y, c=1.345, iters=40):
    X = np.column_stack([x, np.ones_like(x)])
    beta = np.array(fit_ols(x, y), dtype=float)
    for _ in range(iters):
        r = y - X @ beta
        mad = float(np.median(np.abs(r - np.median(r))))
        scale = max(1e-6, mad / 0.67448975)
        u = np.abs(r) / (c * scale)
        w = np.where(u <= 1.0, 1.0, 1.0 / np.maximum(u, 1e-12))
        sw = np.sqrt(w)
        beta = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    return float(beta[0]), float(beta[1])

def fit_lad_irls(x, y, iters=50):
    X = np.column_stack([x, np.ones_like(x)])
    beta = np.array(fit_ols(x, y), dtype=float)
    for _ in range(iters):
        r = y - X @ beta
        w = 1.0 / np.maximum(np.abs(r), 1e-4)
        sw = np.sqrt(w)
        beta = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)[0]
    return float(beta[0]), float(beta[1])

def fit_theil_sen(x, y):
    n = len(x)
    slopes = []
    for i in range(n):
        dx = x[i + 1:] - x[i]
        dy = y[i + 1:] - y[i]
        mask = np.abs(dx) > 1e-9
        if np.any(mask):
            slopes.append(dy[mask] / dx[mask])
    if not slopes:
        return 0.0, float(np.median(y))
    all_s = np.concatenate(slopes)
    slope = float(np.median(all_s))
    intercept = float(np.median(y - slope * x))
    return slope, intercept

def gen_data(regime, seed, n=120):
    rng = np.random.default_rng(seed)
    x = rng.normal(0.0, 1.5, size=n)
    y = TRUE_SLOPE * x + TRUE_INTERCEPT + rng.normal(0.0, 1.0, size=n)
    if regime == "R1_GaussianClean":
        return x, y
    elif regime == "R2_VerticalOutliers":
        k = int(0.15 * n)
        idx = rng.choice(n, size=k, replace=False)
        signs = rng.choice([-1.0, 1.0], size=k)
        y[idx] += signs * rng.uniform(18.0, 30.0, size=k)
        return x, y
    elif regime == "R3_HighLeverageBad":
        k = int(0.12 * n)
        idx = rng.choice(n, size=k, replace=False)
        x[idx] = rng.uniform(12.0, 18.0, size=k)
        y[idx] = -1.5 * x[idx] + rng.normal(0.0, 1.0, size=k)
        return x, y
    raise ValueError(regime)

def paired_t(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_stat = math.inf if mean_d > 0 else (-math.inf if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / math.sqrt(var_d / n)
    return mean_d, t_stat

def main():
    algos = {"Huber": fit_huber_irls, "OLS": fit_ols, "LAD-L1": fit_lad_irls, "Theil-Sen": fit_theil_sen}
    regimes = ["R1_GaussianClean", "R2_VerticalOutliers", "R3_HighLeverageBad"]
    raw_err = {r: {a: [] for a in algos} for r in regimes}

    for r in regimes:
        for s in SEEDS:
            x, y = gen_data(r, s, n=120)
            for a, fn in algos.items():
                sl, _ = fn(x, y)
                raw_err[r][a].append(abs(sl - TRUE_SLOPE))

    summary = {}
    ttests = {}
    for r in regimes:
        summary[r] = {a: {"mean_abs_err": float(np.mean(raw_err[r][a])), "std": float(np.std(raw_err[r][a], ddof=1))} for a in algos}
        ttests[r] = {}
        for base in ("OLS", "LAD-L1", "Theil-Sen"):
            md, ts = paired_t(raw_err[r][base], raw_err[r]["Huber"])
            ttests[r][f"Huber_lower_err_vs_{base}"] = {
                "mean_err_reduction": md,
                "t_stat": (999.0 if math.isinf(ts) and ts > 0 else (-999.0 if math.isinf(ts) else ts)),
                "sig_better": bool(ts > T_CRIT_DF11),
                "sig_worse": bool(ts < -T_CRIT_DF11),
            }

    c_r1_near_ols = summary["R1_GaussianClean"]["Huber"]["mean_abs_err"] <= summary["R1_GaussianClean"]["OLS"]["mean_abs_err"] * 1.15
    c_r2_beats_ols = ttests["R2_VerticalOutliers"]["Huber_lower_err_vs_OLS"]["sig_better"]
    c_r3_beats_ts = ttests["R3_HighLeverageBad"]["Huber_lower_err_vs_Theil-Sen"]["sig_better"]
    if c_r1_near_ols and c_r2_beats_ols and c_r3_beats_ts:
        verdict = "成立"
    elif c_r1_near_ols and c_r2_beats_ols and not c_r3_beats_ts:
        verdict = "有条件成立"
    elif c_r2_beats_ols:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "huber-reg-vs-ols-lad-theilsen-robust-lab--gem97u3--p15",
        "seeds": SEEDS,
        "true_params": {"slope": TRUE_SLOPE, "intercept": TRUE_INTERCEPT},
        "verdict": verdict,
        "checks": {
            "R1_Huber_near_OLS": c_r1_near_ols,
            "R2_Huber_beats_OLS": c_r2_beats_ols,
            "R3_Huber_beats_TheilSen": c_r3_beats_ts,
        },
        "summary": summary,
        "ttests": ttests,
    }
    base_dir = Path(__file__).parent
    (base_dir / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150)
    colors = {"Huber": "#2563eb", "OLS": "#dc2626", "LAD-L1": "#f97316", "Theil-Sen": "#16a34a"}
    names = ["Huber", "OLS", "LAD-L1", "Theil-Sen"]
    titles = ["R1: Gaussian Clean", "R2: 15% Vertical Outliers", "R3: 12% High-Leverage Outliers"]
    for ax, r, title in zip(axes, regimes, titles):
        means = [summary[r][a]["mean_abs_err"] for a in names]
        stds = [summary[r][a]["std"] for a in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=[colors[a] for a in names], alpha=0.9, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Slope |Error| (lower is better)", fontsize=9.5)
        top = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top * 1.24 + 0.02)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + top * 0.03, f"{m:.3f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    verdict_en = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}[verdict]
    fig.suptitle(f"Huber M-Est vs OLS / LAD-L1 / Theil-Sen Regression (12 Seeds, N=120) | Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(base_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print(f"P15_DONE verdict={verdict} R1(Huber={summary['R1_GaussianClean']['Huber']['mean_abs_err']:.3f},OLS={summary['R1_GaussianClean']['OLS']['mean_abs_err']:.3f}) R2(Huber={summary['R2_VerticalOutliers']['Huber']['mean_abs_err']:.3f},OLS={summary['R2_VerticalOutliers']['OLS']['mean_abs_err']:.3f}) R3(Huber={summary['R3_HighLeverageBad']['Huber']['mean_abs_err']:.3f},TS={summary['R3_HighLeverageBad']['Theil-Sen']['mean_abs_err']:.3f})")

if __name__ == "__main__":
    main()
