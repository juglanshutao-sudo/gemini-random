#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): 95% Confidence Interval Coverage Under Skewness —
Normal-t CI vs Percentile Bootstrap vs Studentized Bootstrap-t vs BCa (Bias-Corrected & Accelerated).

Preregistered Hypotheses:
- H1 (Heavy Right-Skew Lognormal(μ=0, σ=1.0), small n=20, nominal 95% CI, 12 seeds × 300 trials):
  Standard Normal-t CI under-covers severely (<= 88% empirical coverage), while Studentized
  Bootstrap-t recovers >= 92% coverage and improves over Normal-t by >= 4.0 percentage points.
- H2 (Moderate-Skew Exponential(scale=1.0), n=25, nominal 95% CI):
  Studentized Bootstrap-t and BCa both outperform Percentile Bootstrap, with Studentized
  Bootstrap-t staying within [92.5%, 97.5%] coverage.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm, t as student_t


def ci_normal_t(x: np.ndarray, alpha: float = 0.05) -> tuple[float, float]:
    n = len(x)
    m = float(np.mean(x))
    se = float(np.std(x, ddof=1)) / math.sqrt(n)
    crit = float(student_t.ppf(1.0 - alpha / 2.0, df=n - 1))
    return m - crit * se, m + crit * se


def ci_boot_all(x: np.ndarray, rng: np.random.Generator, B: int = 800, alpha: float = 0.05) -> dict[str, tuple[float, float]]:
    n = len(x)
    m = float(np.mean(x))
    se = float(np.std(x, ddof=1)) / math.sqrt(n)
    idx = rng.integers(0, n, size=(B, n))
    samples = x[idx]
    b_means = np.mean(samples, axis=1)
    b_ses = np.std(samples, axis=1, ddof=1) / math.sqrt(n)

    # 1. Percentile bootstrap
    pct_lo, pct_hi = float(np.quantile(b_means, alpha / 2.0)), float(np.quantile(b_means, 1.0 - alpha / 2.0))

    # 2. Studentized bootstrap-t
    valid = b_ses > 1e-12
    t_stars = (b_means[valid] - m) / b_ses[valid]
    q_hi = float(np.quantile(t_stars, 1.0 - alpha / 2.0))
    q_lo = float(np.quantile(t_stars, alpha / 2.0))
    bt_lo, bt_hi = m - q_hi * se, m - q_lo * se

    # 3. BCa (jackknife acceleration)
    prop_lt = float(np.mean(b_means < m))
    prop_lt = min(max(prop_lt, 1.0 / (B + 1.0)), B / (B + 1.0))
    z0 = float(norm.ppf(prop_lt))
    # Leave-one-out jackknife means
    tot = float(np.sum(x))
    jack = (tot - x) / (n - 1)
    j_mean = float(np.mean(jack))
    diff = j_mean - jack
    denom = 6.0 * (float(np.sum(diff ** 2)) ** 1.5)
    acc = float(np.sum(diff ** 3)) / denom if denom > 1e-15 else 0.0

    z_a = float(norm.ppf(alpha / 2.0))
    z_b = float(norm.ppf(1.0 - alpha / 2.0))

    def adj(z: float) -> float:
        d = 1.0 - acc * (z0 + z)
        if abs(d) < 1e-6:
            return 0.5
        return float(norm.cdf(z0 + (z0 + z) / d))

    a1 = min(max(adj(z_a), 0.001), 0.999)
    a2 = min(max(adj(z_b), 0.001), 0.999)
    bca_lo, bca_hi = float(np.quantile(b_means, a1)), float(np.quantile(b_means, a2))

    return {
        "Normal_t": ci_normal_t(x, alpha),
        "Boot_Percentile": (pct_lo, pct_hi),
        "Boot_Studentized_t": (bt_lo, bt_hi),
        "Boot_BCa": (bca_lo, bca_hi),
    }


def run_experiment(n_seeds: int = 12) -> dict:
    trials = 300
    B = 400
    methods = ["Normal_t", "Boot_Percentile", "Boot_Studentized_t", "Boot_BCa"]
    regimes = [
        ("lognormal_s1_n20", math.exp(0.5), 20),
        ("exponential_n25", 1.0, 25),
    ]
    cov = {r: {m: [] for m in methods} for r, _, _ in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(161500 + seed)
        for rname, true_mu, n in regimes:
            hits = {m: 0 for m in methods}
            for _ in range(trials):
                if rname == "lognormal_s1_n20":
                    x = rng.lognormal(0.0, 1.0, size=n)
                else:
                    x = rng.exponential(1.0, size=n)
                cis = ci_boot_all(x, rng, B=B)
                for m in methods:
                    lo, hi = cis[m]
                    if lo <= true_mu <= hi:
                        hits[m] += 1
            for m in methods:
                cov[rname][m].append(hits[m] / trials * 100.0)

    summary: dict = {"config": {"n_seeds": n_seeds, "trials_per_seed": trials, "B": B, "nominal_pct": 95.0}, "regimes": {}}
    for rname, _, _ in regimes:
        summary["regimes"][rname] = {
            m: {
                "mean_cov_pct": round(float(np.mean(cov[rname][m])), 2),
                "std_cov_pct": round(float(np.std(cov[rname][m], ddof=1)), 2),
            }
            for m in methods
        }

    r1 = summary["regimes"]["lognormal_s1_n20"]
    r2 = summary["regimes"]["exponential_n25"]
    summary["derived"] = {
        "h1_lognorm_normal_t_cov_pct": r1["Normal_t"]["mean_cov_pct"],
        "h1_lognorm_boot_t_cov_pct": r1["Boot_Studentized_t"]["mean_cov_pct"],
        "h1_boot_t_gain_vs_normal_pp": round(r1["Boot_Studentized_t"]["mean_cov_pct"] - r1["Normal_t"]["mean_cov_pct"], 2),
        "h2_exp_percentile_cov_pct": r2["Boot_Percentile"]["mean_cov_pct"],
        "h2_exp_bca_cov_pct": r2["Boot_BCa"]["mean_cov_pct"],
        "h2_exp_boot_t_cov_pct": r2["Boot_Studentized_t"]["mean_cov_pct"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [
        ("Normal_t", "#dc2626", "Normal-t\nCI"),
        ("Boot_Percentile", "#f59e0b", "Bootstrap\nPercentile"),
        ("Boot_BCa", "#2563eb", "Bootstrap\nBCa"),
        ("Boot_Studentized_t", "#16a34a", "Bootstrap-t\n(Studentized)"),
    ]
    for ax, rname, title in [
        (ax1, "lognormal_s1_n20", "Heavy Skew: Lognormal(0, 1), n = 20"),
        (ax2, "exponential_n25", "Moderate Skew: Exponential(1), n = 25"),
    ]:
        ys = [summary["regimes"][rname][m]["mean_cov_pct"] for m, _, _ in methods]
        es = [summary["regimes"][rname][m]["std_cov_pct"] for m, _, _ in methods]
        bars = ax.bar([l for _, _, l in methods], ys, yerr=es, capsize=3, color=[c for _, c, _ in methods])
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + 1.0, f"{y:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
        ax.axhline(95.0, color="#0f172a", ls="--", lw=1.2, label="Nominal 95%")
        ax.set_ylim(72, 102)
        ax.set_ylabel("Empirical Coverage (%)")
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.grid(True, axis="y", alpha=0.25)
        ax.legend(fontsize=8.2, loc="lower right")

    fig.suptitle("95% Confidence Interval Coverage Under Skewness (12 Seeds × 300 Trials)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(16)
    x = rng.normal(5.0, 1.0, size=40)
    cis = ci_boot_all(x, rng, B=300)
    for m, (lo, hi) in cis.items():
        assert lo < 5.0 < hi, f"{m} missed normal mean: {(lo, hi)}"
    print("ci_coverage_skew_lab self-test: PASS (all 4 CI methods bracket normal mean cleanly)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
