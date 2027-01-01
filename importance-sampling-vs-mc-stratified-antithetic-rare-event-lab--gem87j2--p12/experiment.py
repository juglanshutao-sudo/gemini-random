#!/usr/bin/env python3
"""
Batch 87 P12 Exploratory R&D:
Exponential-Tilting Importance Sampling vs Crude MC vs Antithetic Variates vs Stratified Sampling
for rare-event tail probability estimation across 3 regimes (12 seeds, N=4000).
Includes an adversarial heavy-tailed Student-t3 misspecified proposal regime.
"""
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
N_SAMPLES = 4000
T_CRIT_DF11 = 2.201


def paired_t_df11(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    d = a - b
    n = len(d)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        return {
            "mean_diff": mean_d,
            "sd_diff": 0.0,
            "t_stat": 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9),
            "df": n - 1,
            "significant_p05": bool(abs(mean_d) > 1e-18),
            "deterministic": True,
        }
    sd_d = math.sqrt(var_d)
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d,
        "sd_diff": sd_d,
        "t_stat": float(t_stat),
        "df": n - 1,
        "significant_p05": bool(abs(t_stat) > T_CRIT_DF11),
        "deterministic": False,
    }


def norm_sf(x):
    return 0.5 * math.erfc(x / math.sqrt(2.0))


def t3_sf(x):
    """Exact survival function P(T > x) for Student-t with df=3."""
    s = x / math.sqrt(3.0)
    cdf = 0.5 + (s / (1.0 + s * s) + math.atan(s)) / math.pi
    return 1.0 - cdf


def t3_pdf(x):
    """PDF of Student-t with df=3: (2 / (pi * sqrt(3))) * (1 + x^2/3)^(-2)."""
    return (2.0 / (math.pi * math.sqrt(3.0))) * np.power(1.0 + (x * x) / 3.0, -2.0)


def norm_pdf(x, mu=0.0, sigma=1.0):
    z = (x - mu) / sigma
    return np.exp(-0.5 * z * z) / (sigma * math.sqrt(2.0 * math.pi))


def inv_norm_cdf_approx(u):
    """Acklam's rational approximation to Phi^{-1}(u) for vectorized stratified sampling."""
    u = np.clip(u, 1e-15, 1.0 - 1e-15)
    a = [-3.969683028665376e+01,  2.209460984245205e+02, -2.759285104469687e+02,
          1.383577518672690e+02, -3.066479806614716e+01,  2.506628277459239e+00]
    b = [-5.447609879822406e+01,  1.615858368580409e+02, -1.556989798598866e+02,
          6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00,  4.374664141464968e+00,  2.938163982698783e+00]
    d = [ 7.784695709041462e-03,  3.224671290700398e-01,  2.445134137142996e+00,
          3.754408661907416e+00]
    plow, phigh = 0.02425, 1.0 - 0.02425
    x = np.zeros_like(u)
    low = u < plow
    high = u > phigh
    mid = (~low) & (~high)
    if np.any(low):
        q = np.sqrt(-2.0 * np.log(u[low]))
        x[low] = (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    if np.any(mid):
        q = u[mid] - 0.5
        r = q * q
        x[mid] = (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1.0)
    if np.any(high):
        q = np.sqrt(-2.0 * np.log(1.0 - u[high]))
        x[high] = -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1.0)
    return x


def inv_t3_cdf_bisect(u):
    """Vectorized Newton-bisection inverse CDF for Student-t(df=3)."""
    u = np.clip(u, 1e-12, 1.0 - 1e-12)
    lo = np.full_like(u, -1e4)
    hi = np.full_like(u, 1e4)
    for _ in range(52):
        mid = 0.5 * (lo + hi)
        s = mid / math.sqrt(3.0)
        cdf = 0.5 + (s / (1.0 + s * s) + np.arctan(s)) / math.pi
        lo = np.where(cdf < u, mid, lo)
        hi = np.where(cdf >= u, mid, hi)
    return 0.5 * (lo + hi)


def run_regime(regime, seed):
    rng = np.random.default_rng(202700 + seed * 97)
    n = N_SAMPLES
    if regime == "moderate_tail_d1":
        thr = 2.5
        exact = norm_sf(thr)
        # Crude MC
        z = rng.standard_normal(n)
        est_cmc = float(np.mean(z > thr))
        # Antithetic Variates
        z_half = rng.standard_normal(n // 2)
        est_av = float(0.5 * (np.mean(z_half > thr) + np.mean((-z_half) > thr)))
        # Stratified Sampling
        u = (np.arange(n) + rng.random(n)) / n
        z_ss = inv_norm_cdf_approx(u)
        est_ss = float(np.mean(z_ss > thr))
        # Exponential-Tilting Importance Sampling: shift mu = thr
        mu = thr
        x = rng.normal(mu, 1.0, n)
        w = np.exp(-mu * x + 0.5 * mu * mu)
        hits = (x > thr).astype(float)
        contrib = hits * w
        est_is = float(np.mean(contrib))
        ess_ratio = float((np.sum(w) ** 2) / (n * np.sum(w * w)))
        running_is = np.cumsum(contrib) / np.arange(1, n + 1)
        running_cmc = np.cumsum((z > thr).astype(float)) / np.arange(1, n + 1)

    elif regime == "extreme_rare_sum_d8":
        # Sum of 8 i.i.d. N(0,1) > 12.0  =>  Z > 12/sqrt(8) = 4.242640687
        d = 8
        thr = 12.0
        exact = norm_sf(thr / math.sqrt(d))
        # Crude MC
        z = rng.standard_normal((n, d))
        s_cmc = np.sum(z, axis=1)
        est_cmc = float(np.mean(s_cmc > thr))
        # Antithetic Variates
        z_half = rng.standard_normal((n // 2, d))
        s_pos = np.sum(z_half, axis=1)
        est_av = float(0.5 * (np.mean(s_pos > thr) + np.mean((-s_pos) > thr)))
        # Stratified Sampling on radial/sum projection (exact 1D sum ~ N(0, d))
        u = (np.arange(n) + rng.random(n)) / n
        s_ss = math.sqrt(d) * inv_norm_cdf_approx(u)
        est_ss = float(np.mean(s_ss > thr))
        # Exponential-Tilting IS: shift each coordinate by mu = thr / d = 1.5
        mu = thr / d
        x = rng.normal(mu, 1.0, (n, d))
        s_x = np.sum(x, axis=1)
        w = np.exp(-mu * s_x + 0.5 * d * mu * mu)
        contrib = (s_x > thr).astype(float) * w
        est_is = float(np.mean(contrib))
        ess_ratio = float((np.sum(w) ** 2) / (n * np.sum(w * w)))
        running_is = np.cumsum(contrib) / np.arange(1, n + 1)
        running_cmc = np.cumsum((s_cmc > thr).astype(float)) / np.arange(1, n + 1)

    elif regime == "heavy_tail_misspecified_t3":
        # Adversarial regime: target is Student-t(df=3), P(T > 5.0)
        # Naive shifted-Gaussian proposal N(5.0, 1.0) has exponentially lighter tails than t3 -> weight explosion!
        thr = 5.0
        exact = t3_sf(thr)
        # Crude MC
        t_cmc = rng.standard_t(3.0, n)
        est_cmc = float(np.mean(t_cmc > thr))
        # Antithetic Variates
        t_half = rng.standard_t(3.0, n // 2)
        est_av = float(0.5 * (np.mean(t_half > thr) + np.mean((-t_half) > thr)))
        # Stratified Sampling
        u = (np.arange(n) + rng.random(n)) / n
        t_ss = inv_t3_cdf_bisect(u)
        est_ss = float(np.mean(t_ss > thr))
        # Misspecified Gaussian-shifted IS: proposal N(5.0, 1.0)
        mu = 5.0
        x = rng.normal(mu, 1.0, n)
        w = t3_pdf(x) / np.maximum(norm_pdf(x, mu, 1.0), 1e-300)
        contrib = (x > thr).astype(float) * w
        est_is = float(np.mean(contrib))
        ess_ratio = float((np.sum(w) ** 2) / (n * np.sum(w * w)))
        running_is = np.cumsum(contrib) / np.arange(1, n + 1)
        running_cmc = np.cumsum((t_cmc > thr).astype(float)) / np.arange(1, n + 1)
    else:
        raise ValueError(regime)

    return {
        "exact": exact,
        "estimates": {"importance_sampling": est_is, "crude_mc": est_cmc, "antithetic": est_av, "stratified": est_ss},
        "rel_err_pct": {
            m: 100.0 * abs(v - exact) / exact
            for m, v in [("importance_sampling", est_is), ("crude_mc", est_cmc), ("antithetic", est_av), ("stratified", est_ss)]
        },
        "ess_ratio": ess_ratio,
        "running_is": running_is,
        "running_cmc": running_cmc,
    }


def run_experiments():
    regimes = ["moderate_tail_d1", "extreme_rare_sum_d8", "heavy_tail_misspecified_t3"]
    methods = ["importance_sampling", "crude_mc", "antithetic", "stratified"]
    raw = {r: {m: {"est": [], "rel_err_pct": []} for m in methods} for r in regimes}
    ess_ratios = {r: [] for r in regimes}
    exacts = {}
    trace_extreme = None

    for regime in regimes:
        for seed in SEEDS:
            res = run_regime(regime, seed)
            exacts[regime] = res["exact"]
            ess_ratios[regime].append(res["ess_ratio"])
            for m in methods:
                raw[regime][m]["est"].append(res["estimates"][m])
                raw[regime][m]["rel_err_pct"].append(res["rel_err_pct"][m])
            if regime == "extreme_rare_sum_d8" and seed == 0:
                trace_extreme = (res["running_is"], res["running_cmc"], res["exact"])

    summary = {}
    for r in regimes:
        summary[r] = {
            "exact_prob": exacts[r],
            "is_ess_ratio_mean": float(np.mean(ess_ratios[r])),
            "is_ess_ratio_sd": float(np.std(ess_ratios[r], ddof=1)),
            "methods": {},
        }
        for m in methods:
            ests = np.array(raw[r][m]["est"])
            errs = np.array(raw[r][m]["rel_err_pct"])
            rel_rmse = 100.0 * math.sqrt(float(np.mean((ests - exacts[r]) ** 2))) / exacts[r]
            summary[r]["methods"][m] = {
                "mean_est": float(np.mean(ests)),
                "rel_err_pct_mean": float(np.mean(errs)),
                "rel_err_pct_sd": float(np.std(errs, ddof=1)),
                "rel_rmse_pct": rel_rmse,
            }

    tests = {
        "H1_extreme_cmc_vs_is_relerr": paired_t_df11(
            raw["extreme_rare_sum_d8"]["crude_mc"]["rel_err_pct"],
            raw["extreme_rare_sum_d8"]["importance_sampling"]["rel_err_pct"],
        ),
        "H2_moderate_cmc_vs_is_relerr": paired_t_df11(
            raw["moderate_tail_d1"]["crude_mc"]["rel_err_pct"],
            raw["moderate_tail_d1"]["importance_sampling"]["rel_err_pct"],
        ),
        "H3_heavy_tail_is_vs_stratified_relerr": paired_t_df11(
            raw["heavy_tail_misspecified_t3"]["importance_sampling"]["rel_err_pct"],
            raw["heavy_tail_misspecified_t3"]["stratified"]["rel_err_pct"],
        ),
    }

    h1_pass = (
        tests["H1_extreme_cmc_vs_is_relerr"]["significant_p05"]
        and tests["H1_extreme_cmc_vs_is_relerr"]["mean_diff"] > 0
        and summary["extreme_rare_sum_d8"]["methods"]["crude_mc"]["rel_rmse_pct"]
        / max(summary["extreme_rare_sum_d8"]["methods"]["importance_sampling"]["rel_rmse_pct"], 1e-9) > 20.0
    )
    h2_pass = tests["H2_moderate_cmc_vs_is_relerr"]["significant_p05"] and tests["H2_moderate_cmc_vs_is_relerr"]["mean_diff"] > 0
    h3_is_worse = (
        summary["heavy_tail_misspecified_t3"]["methods"]["importance_sampling"]["rel_rmse_pct"]
        > summary["heavy_tail_misspecified_t3"]["methods"]["stratified"]["rel_rmse_pct"]
        and summary["heavy_tail_misspecified_t3"]["is_ess_ratio_mean"] < 0.05
    )

    verdict = "有条件成立" if (h1_pass and h2_pass and h3_is_worse) else ("成立" if (h1_pass and h2_pass) else "部分成立")

    out = {
        "project": "importance-sampling-vs-mc-stratified-antithetic-rare-event-lab--gem87j2--p12",
        "seeds": SEEDS,
        "n_samples": N_SAMPLES,
        "verdict": verdict,
        "hypotheses": {
            "H1": "On extreme rare Gaussian sum (d=8, p=1.10e-5), exponential-tilting IS reduces relative error dramatically vs Crude MC (df=11, p<0.05) and achieves >20x lower relative RMSE.",
            "H2": "On moderate Gaussian tail (Z>2.5, p=6.21e-3), IS still significantly lowers relative error vs Crude MC.",
            "H3": "Adversarial regime: applying a light-tailed shifted-Gaussian proposal N(5,1) to heavy-tailed Student-t3 (P(T>5)) causes ESS collapse (<5%) and worse relative RMSE than Stratified Sampling.",
        },
        "hypothesis_outcomes": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "H3_adversarial_failure_confirmed": h3_is_worse,
        },
        "tests": tests,
        "summary": summary,
    }
    Path("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    make_plot(summary, trace_extreme)
    print(json.dumps({
        "verdict": verdict,
        "extreme_is_rmse_pct": round(summary["extreme_rare_sum_d8"]["methods"]["importance_sampling"]["rel_rmse_pct"], 2),
        "extreme_cmc_rmse_pct": round(summary["extreme_rare_sum_d8"]["methods"]["crude_mc"]["rel_rmse_pct"], 2),
        "H1_t": round(tests["H1_extreme_cmc_vs_is_relerr"]["t_stat"], 2),
        "H2_t": round(tests["H2_moderate_cmc_vs_is_relerr"]["t_stat"], 2),
        "t3_is_rmse_pct": round(summary["heavy_tail_misspecified_t3"]["methods"]["importance_sampling"]["rel_rmse_pct"], 2),
        "t3_ss_rmse_pct": round(summary["heavy_tail_misspecified_t3"]["methods"]["stratified"]["rel_rmse_pct"], 2),
        "t3_ess_ratio": round(summary["heavy_tail_misspecified_t3"]["is_ess_ratio_mean"], 4),
    }, ensure_ascii=False))


def make_plot(summary, trace_extreme):
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=150)
    fig.patch.set_facecolor("white")

    regimes = ["moderate_tail_d1", "extreme_rare_sum_d8", "heavy_tail_misspecified_t3"]
    r_labels = ["Moderate\nN(0,1)>2.5", "Extreme Rare\nSum(8)>12", "Misspecified\nt(3)>5 (Adv)"]
    methods = [("importance_sampling", "Importance Sampling", "#2563eb"),
               ("crude_mc", "Crude MC", "#6b7280"),
               ("antithetic", "Antithetic", "#f59e0b"),
               ("stratified", "Stratified", "#10b981")]
    x = np.arange(len(regimes))
    w = 0.19

    # Panel 1: Relative RMSE (%)
    ax = axes[0]
    for idx, (m, lbl, col) in enumerate(methods):
        vals = [max(summary[r]["methods"][m]["rel_rmse_pct"], 0.1) for r in regimes]
        bars = ax.bar(x + (idx - 1.5) * w, vals, w, label=lbl, color=col, alpha=0.88)
        for b, val in zip(bars, vals):
            txt = f"{val:.1f}%" if val < 100 else f"{val:.0f}%"
            ax.text(b.get_x() + b.get_width() / 2, val * 1.15, txt, ha="center", va="bottom", fontsize=7.0, rotation=0)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("Relative RMSE (% of exact p, log scale)", fontsize=9.5)
    ax.set_title("A. Relative RMSE Across Regimes (12 Seeds, N=4000)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0.5, 5000)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.legend(fontsize=7.8, loc="upper left", frameon=True)

    # Panel 2: IS Effective Sample Size Ratio (ESS / N)
    ax = axes[1]
    ess_means = [summary[r]["is_ess_ratio_mean"] * 100.0 for r in regimes]
    ess_sds = [summary[r]["is_ess_ratio_sd"] * 100.0 for r in regimes]
    cols = ["#2563eb", "#0ea5e9", "#dc2626"]
    bars = ax.bar(x, ess_means, 0.5, yerr=ess_sds, capsize=4, color=cols, alpha=0.88)
    for b, val in zip(bars, ess_means):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.6, f"{val:.2f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("IS Effective Sample Size Ratio (ESS / N, %)", fontsize=9.5)
    ax.set_title("B. Proposal Efficiency & Heavy-Tail ESS Collapse", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, max(ess_means) * 1.35 + 2.0)
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Panel 3: Running Estimate in Extreme Rare Regime (Seed 0)
    ax = axes[2]
    run_is, run_cmc, exact = trace_extreme
    ns = np.arange(50, N_SAMPLES + 1, 20)
    ax.plot(ns, run_is[ns - 1] * 1e5, color="#2563eb", lw=2.0, label="Importance Sampling")
    ax.plot(ns, run_cmc[ns - 1] * 1e5, color="#6b7280", lw=1.6, linestyle="--", label="Crude MC")
    ax.axhline(exact * 1e5, color="#dc2626", lw=1.5, linestyle=":", label=f"Exact ({exact*1e5:.3f}e-5)")
    ax.set_xlabel("Sample Count n", fontsize=9.5)
    ax.set_ylabel("Estimated Probability (× 1e-5)", fontsize=9.5)
    ax.set_title("C. Seed-0 Convergence: Extreme Rare Sum(8)>12", fontsize=10.5, fontweight="bold")
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.legend(fontsize=8.2, loc="upper right", frameon=True)

    fig.suptitle("Batch 87 P12: Exponential-Tilting Importance Sampling vs MC, Antithetic & Stratified", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig("benchmark_plot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_experiments()
