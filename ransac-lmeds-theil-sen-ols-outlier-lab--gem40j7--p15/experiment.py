#!/usr/bin/env python3
"""
Batch 40 - P15 (Exploratory R&D, V3 Revised):
Heavy-Contamination Robust Linear Regression (30% Adversarial High-Leverage Outliers & 10% Mild Outliers):
RANSAC vs LMedS (Least Median of Squares) vs Theil-Sen vs Huber IRLS vs OLS.
V3 fixes:
  1. Fixes critical sqrt(w) weighting bug in fit_huber_irls (minimize sum w_i r_i^2, not w_i^2 r_i^2).
  2. Implements LMedS (matching slug 'lmeds', zero oracle threshold, same 250-trial budget as RANSAC).
  3. Uses log10 y-axis on the 30% adversarial leverage panel so 100x accuracy gap is legible.
"""
import argparse
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4001, 4013))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if sd_d == 0.0:
        t_val = 0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def generate_dataset(seed, n_total=120, outlier_frac=0.30, adversarial_leverage=True):
    rng = np.random.default_rng(seed)
    true_slope = float(rng.uniform(1.5, 2.8))
    true_intercept = float(rng.uniform(-1.0, 1.5))
    n_out = int(round(n_total * outlier_frac))
    n_in = n_total - n_out

    x_in = rng.uniform(-3.0, 3.0, size=n_in)
    y_in = true_slope * x_in + true_intercept + rng.normal(0.0, 0.35, size=n_in)

    if adversarial_leverage:
        x_out = rng.uniform(4.5, 7.5, size=n_out)
        y_out = -1.8 * x_out + true_intercept + rng.normal(0.0, 0.6, size=n_out)
    else:
        x_out = rng.uniform(-3.0, 3.0, size=n_out)
        y_out = true_slope * x_out + true_intercept + rng.choice([-1.0, 1.0], size=n_out) * rng.uniform(3.0, 6.0, size=n_out)

    x = np.concatenate([x_in, x_out])
    y = np.concatenate([y_in, y_out])
    perm = rng.permutation(n_total)
    return x[perm], y[perm], (true_slope, true_intercept)


def fit_ols(x, y):
    A = np.column_stack([x, np.ones_like(x)])
    beta, _, _, _ = np.linalg.lstsq(A, y, rcond=None)
    return float(beta[0]), float(beta[1])


def fit_huber_irls(x, y, max_iter=50):
    m, b = fit_ols(x, y)
    A = np.column_stack([x, np.ones_like(x)])
    for _ in range(max_iter):
        r = y - (m * x + b)
        mad = float(np.median(np.abs(r - np.median(r)))) / 0.6745
        scale = max(mad, 1e-3)
        delta = 1.345 * scale
        abs_r = np.abs(r)
        w = np.where(abs_r <= delta, 1.0, delta / np.maximum(abs_r, 1e-12))
        sw = np.sqrt(w)  # V3 fix: WLS minimizes sum w_i r_i^2 = ||sqrt(w) (Ax - y)||_2^2
        Aw = A * sw[:, None]
        yw = y * sw
        beta, _, _, _ = np.linalg.lstsq(Aw, yw, rcond=None)
        if abs(beta[0] - m) + abs(beta[1] - b) < 1e-7:
            m, b = float(beta[0]), float(beta[1])
            break
        m, b = float(beta[0]), float(beta[1])
    return m, b


def fit_theil_sen(x, y):
    n = len(x)
    dx = x[:, None] - x[None, :]
    dy = y[:, None] - y[None, :]
    iu = np.triu_indices(n, k=1)
    dx_u = dx[iu]
    dy_u = dy[iu]
    valid = np.abs(dx_u) > 1e-9
    slopes = dy_u[valid] / dx_u[valid]
    m = float(np.median(slopes))
    b = float(np.median(y - m * x))
    return m, b


def fit_ransac(x, y, rng, n_trials=250, thresh=0.95):
    n = len(x)
    best_inliers = None
    best_count = -1
    best_err = float("inf")
    for _ in range(n_trials):
        i, j = rng.choice(n, size=2, replace=False)
        if abs(x[j] - x[i]) < 1e-8:
            continue
        m = (y[j] - y[i]) / (x[j] - x[i])
        b = y[i] - m * x[i]
        resid = np.abs(y - (m * x + b))
        inliers = resid <= thresh
        cnt = int(np.sum(inliers))
        if cnt > best_count or (cnt == best_count and float(np.sum(resid[inliers])) < best_err):
            best_count = cnt
            best_inliers = inliers
            best_err = float(np.sum(resid[inliers])) if cnt > 0 else float("inf")
    if best_inliers is None or best_count < 2:
        return fit_ols(x, y)
    return fit_ols(x[best_inliers], y[best_inliers])


def fit_lmeds(x, y, rng, n_trials=250):
    """Least Median of Squares (Rousseeuw 1984): threshold-free 50% breakdown estimator."""
    n = len(x)
    best_med = float("inf")
    best_mb = None
    for _ in range(n_trials):
        i, j = rng.choice(n, size=2, replace=False)
        if abs(x[j] - x[i]) < 1e-8:
            continue
        m = (y[j] - y[i]) / (x[j] - x[i])
        b = y[i] - m * x[i]
        med_sq = float(np.median((y - (m * x + b)) ** 2))
        if med_sq < best_med:
            best_med = med_sq
            best_mb = (m, b)
    if best_mb is None:
        return fit_ols(x, y)
    m0, b0 = best_mb
    # Standard Rousseeuw scale-adaptive reweighted OLS refit (no oracle threshold)
    sigma_hat = 1.4826 * (1.0 + 5.0 / max(n - 2, 1)) * math.sqrt(max(best_med, 1e-18))
    inliers = np.abs(y - (m0 * x + b0)) <= 2.5 * max(sigma_hat, 1e-6)
    if int(np.sum(inliers)) >= 2:
        return fit_ols(x[inliers], y[inliers])
    return m0, b0


def evaluate_regime(outlier_frac, adversarial_leverage):
    methods = ["RANSAC", "LMedS", "Theil_Sen", "Huber_IRLS", "OLS"]
    param_errs = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}

    for seed in SEEDS:
        x, y, (m_true, b_true) = generate_dataset(
            seed, n_total=120, outlier_frac=outlier_frac, adversarial_leverage=adversarial_leverage
        )
        for name, fn in [
            ("RANSAC", lambda: fit_ransac(x, y, np.random.default_rng(seed + 500), n_trials=250, thresh=0.95)),
            ("LMedS", lambda: fit_lmeds(x, y, np.random.default_rng(seed + 500), n_trials=250)),
            ("Theil_Sen", lambda: fit_theil_sen(x, y)),
            ("Huber_IRLS", lambda: fit_huber_irls(x, y)),
            ("OLS", lambda: fit_ols(x, y)),
        ]:
            t0 = time.perf_counter()
            mh, bh = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            err = math.hypot(mh - m_true, bh - b_true)
            param_errs[name].append(err)
            times_ms[name].append(dt)

    summary = {}
    for m in methods:
        summary[m] = {
            "param_err_mean": float(np.mean(param_errs[m])),
            "param_err_std": float(np.std(param_errs[m], ddof=1)),
            "runtime_ms_mean": float(np.mean(times_ms[m])),
            "per_seed_err": [float(v) for v in param_errs[m]],
        }
    tests = {}
    for base in ["LMedS", "Theil_Sen", "Huber_IRLS", "OLS"]:
        md, sd, tv, sig = paired_ttest(param_errs["RANSAC"], param_errs[base])
        tests[f"RANSAC_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    rng = np.random.default_rng(7)
    x = np.linspace(-2, 2, 50)
    y = 2.5 * x - 0.7
    for fn in [fit_ols, fit_huber_irls, fit_theil_sen, lambda a, b: fit_ransac(a, b, rng), lambda a, b: fit_lmeds(a, b, rng)]:
        m, b = fn(x, y)
        assert abs(m - 2.5) < 1e-6 and abs(b + 0.7) < 1e-6, f"Exact line failed: {m}, {b}"
    print("SELF-TEST PASS: All 5 estimators (RANSAC, LMedS, Theil-Sen, Huber IRLS, OLS) recover noiseless line exactly.")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum_adv, tests_adv = evaluate_regime(outlier_frac=0.30, adversarial_leverage=True)
    sum_mild, tests_mild = evaluate_regime(outlier_frac=0.10, adversarial_leverage=False)

    # Focal hypothesis: RANSAC beats non-50%-breakdown baselines (Theil-Sen, Huber, OLS) and is compared head-to-head with threshold-free LMedS
    beats_classic_adv = all(tests_adv[f"RANSAC_vs_{b}"]["significant_better"] for b in ["Theil_Sen", "Huber_IRLS", "OLS"])
    beats_all_adv = all(v["significant_better"] for v in tests_adv.values())
    beats_all_mild = all(v["significant_better"] for v in tests_mild.values())

    if beats_all_adv and beats_all_mild:
        verdict_cn = "成立"
        verdict_en = "SUPPORTED"
    elif beats_classic_adv and not beats_all_mild:
        verdict_cn = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif any(v["significant_better"] for v in tests_adv.values()):
        verdict_cn = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict_cn = "已否证"
        verdict_en = "FALSIFIED"

    results = {
        "project": "ransac-lmeds-theil-sen-ols-outlier-lab--gem40j7--p15",
        "seeds": SEEDS,
        "n_total": 120,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_30pct_leverage": {"summary": sum_adv, "paired_tests": tests_adv},
        "regime_10pct_mild": {"summary": sum_mild, "paired_tests": tests_mild},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    methods = ["RANSAC", "LMedS", "Theil_Sen", "Huber_IRLS", "OLS"]
    labels = ["RANSAC\n(250)", "LMedS\n(250)", "Theil-Sen", "Huber\nIRLS", "OLS"]
    colors = ["#059669", "#0891b2", "#2563eb", "#d97706", "#dc2626"]

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.9), dpi=140)
    # Left: 30% Adversarial High-Leverage on log10 scale
    ax = axes[0]
    means_adv = [max(sum_adv[m]["param_err_mean"], 1e-6) for m in methods]
    x_pos = np.arange(len(methods))
    bars = ax.bar(x_pos, means_adv, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
    ax.set_yscale("log")
    ax.set_ylim(0.01, max(means_adv) * 5.0)
    for bar, m_val, meth in zip(bars, means_adv, methods):
        rt = sum_adv[meth]["runtime_ms_mean"]
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            m_val * 1.25,
            f"{m_val:.3f}\n({rt:.1f}ms)",
            ha="center",
            va="bottom",
            fontsize=8.3,
            color="#0f172a",
        )
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("Parameter L2 Error (log scale)", fontsize=9.5)
    ax.set_title("30% Adversarial High-Leverage Outliers", fontsize=10.5, fontweight="bold")
    ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Right: 10% Mild Vertical Outliers on linear scale
    ax2 = axes[1]
    means_m = [sum_mild[m]["param_err_mean"] for m in methods]
    stds_m = [sum_mild[m]["param_err_std"] for m in methods]
    bars2 = ax2.bar(x_pos, means_m, yerr=stds_m, capsize=4, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
    top_m = max(m + s for m, s in zip(means_m, stds_m))
    ax2.set_ylim(0, top_m * 1.28 + 0.02)
    for bar, m_val, s_val, meth in zip(bars2, means_m, stds_m, methods):
        rt = sum_mild[meth]["runtime_ms_mean"]
        ax2.text(
            bar.get_x() + bar.get_width() / 2.0,
            m_val + s_val + top_m * 0.04,
            f"{m_val:.3f}\n({rt:.1f}ms)",
            ha="center",
            va="bottom",
            fontsize=8.3,
            color="#0f172a",
        )
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylabel("Parameter L2 Error ||beta - beta*||_2", fontsize=9.5)
    ax2.set_title("10% Mild Vertical Outliers (Control)", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle(
        f"P15 Robust Regression: RANSAC & LMedS vs Baselines (12 Seeds, N=120) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P15 V3 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("30% Leverage", sum_adv, tests_adv), ("10% Mild", sum_mild, tests_mild)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(f"    {m:12s}: ParamErr={summ[m]['param_err_mean']:.5f} +/- {summ[m]['param_err_std']:.5f}, {summ[m]['runtime_ms_mean']:.2f}ms")
        for k, v in tst.items():
            print(f"    t-test {k}: diff={v['mean_diff']:+.5f}, t={v['t_stat']:+.2f}, sig={v['significant_better']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark(args.out_dir)
