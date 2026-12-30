#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): Two-Sample Hypothesis Testing —
Student Pooled t-test vs Welch t-test vs Mann-Whitney U vs Two-Sample Permutation Test.

Preregistered Hypotheses:
- H1 (Heavy-Tailed Power, Student-t df=2, location shift δ=1.0, n=30/group, α=0.05, 12 seeds × 500 trials):
  Mann-Whitney U achieves >= 75% statistical power and outperforms Welch t-test by >= 20 percentage points.
- H2 (Heteroscedastic Unbalanced Null Type-I Error, σ1=1, σ2=4, n1=45, n2=15, δ=0, α=0.05):
  Student pooled t-test inflates Type-I error to >= 15%, whereas Welch t-test remains calibrated
  within [3.5%, 6.5%]. (Note: Mann-Whitney U and pooled Permutation also violate exchangeability under
  heteroscedasticity and are logged explicitly in derived metrics.)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import mannwhitneyu, ttest_ind


def permutation_pvalue(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, n_perm: int = 200) -> float:
    obs = abs(float(np.mean(x) - np.mean(y)))
    pooled = np.concatenate([x, y])
    nx = len(x)
    ny = len(y)
    tot = float(np.sum(pooled))
    # Vectorized Monte Carlo permutations for speed while preserving exact shuffle distribution
    idx = np.argsort(rng.random((n_perm, nx + ny)), axis=1)
    x_sums = np.sum(pooled[idx[:, :nx]], axis=1)
    diffs = np.abs((x_sums / nx) - ((tot - x_sums) / ny))
    hits = int(np.sum(diffs >= obs))
    return (hits + 1.0) / (n_perm + 1.0)


def run_experiment(n_seeds: int = 12) -> dict:
    trials = 500
    n_perm = 200
    alpha = 0.05
    methods = ["Student_t", "Welch_t", "MannWhitney_U", "Permutation_Mean"]
    regimes = ["heavy_tail_power", "hetero_null_type1", "normal_power"]
    rates = {r: {m: [] for m in methods} for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(151500 + seed)
        for rname in regimes:
            rej = {m: 0 for m in methods}
            for _ in range(trials):
                if rname == "heavy_tail_power":
                    x = rng.standard_t(df=2, size=30)
                    y = rng.standard_t(df=2, size=30) + 1.0
                elif rname == "hetero_null_type1":
                    # Smaller sample has larger variance -> textbook Student pooled t-test Type-I inflation
                    x = rng.normal(0.0, 1.0, size=45)
                    y = rng.normal(0.0, 4.0, size=15)
                else:
                    x = rng.normal(0.0, 1.0, size=30)
                    y = rng.normal(0.6, 1.0, size=30)

                p_stu = float(ttest_ind(x, y, equal_var=True).pvalue)
                p_wel = float(ttest_ind(x, y, equal_var=False).pvalue)
                p_mwu = float(mannwhitneyu(x, y, alternative="two-sided").pvalue)
                p_prm = permutation_pvalue(x, y, rng, n_perm=n_perm)

                if p_stu < alpha:
                    rej["Student_t"] += 1
                if p_wel < alpha:
                    rej["Welch_t"] += 1
                if p_mwu < alpha:
                    rej["MannWhitney_U"] += 1
                if p_prm < alpha:
                    rej["Permutation_Mean"] += 1

            for m in methods:
                rates[rname][m].append(rej[m] / trials * 100.0)

    summary: dict = {
        "config": {"n_seeds": n_seeds, "trials_per_seed": trials, "n_perm": n_perm, "alpha": alpha},
        "regimes": {},
    }
    for rname in regimes:
        summary["regimes"][rname] = {
            m: {
                "mean_reject_pct": round(float(np.mean(rates[rname][m])), 2),
                "std_reject_pct": round(float(np.std(rates[rname][m], ddof=1)), 2),
            }
            for m in methods
        }

    h1_mwu = summary["regimes"]["heavy_tail_power"]["MannWhitney_U"]["mean_reject_pct"]
    h1_wel = summary["regimes"]["heavy_tail_power"]["Welch_t"]["mean_reject_pct"]
    h2_stu = summary["regimes"]["hetero_null_type1"]["Student_t"]["mean_reject_pct"]
    h2_wel = summary["regimes"]["hetero_null_type1"]["Welch_t"]["mean_reject_pct"]
    h2_mwu = summary["regimes"]["hetero_null_type1"]["MannWhitney_U"]["mean_reject_pct"]
    h2_prm = summary["regimes"]["hetero_null_type1"]["Permutation_Mean"]["mean_reject_pct"]
    summary["derived"] = {
        "h1_mwu_heavy_power_pct": h1_mwu,
        "h1_welch_heavy_power_pct": h1_wel,
        "h1_mwu_power_gain_vs_welch_pp": round(h1_mwu - h1_wel, 2),
        "h2_student_hetero_type1_pct": h2_stu,
        "h2_welch_hetero_type1_pct": h2_wel,
        "h2_mwu_hetero_type1_pct": h2_mwu,
        "h2_perm_hetero_type1_pct": h2_prm,
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [
        ("Student_t", "#dc2626", "Student\nPooled t"),
        ("Welch_t", "#2563eb", "Welch\nt-test"),
        ("MannWhitney_U", "#16a34a", "Mann-Whitney\nU"),
        ("Permutation_Mean", "#f59e0b", "Permutation\nMean"),
    ]
    p_vals = [summary["regimes"]["heavy_tail_power"][m]["mean_reject_pct"] for m, _, _ in methods]
    p_stds = [summary["regimes"]["heavy_tail_power"][m]["std_reject_pct"] for m, _, _ in methods]
    b1 = ax1.bar([l for _, _, l in methods], p_vals, yerr=p_stds, capsize=3, color=[c for _, c, _ in methods])
    for b, v, s in zip(b1, p_vals, p_stds):
        ax1.text(b.get_x() + b.get_width() / 2, v + s + 2.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Statistical Power (%) at α = 0.05")
    ax1.set_title("Heavy-Tail Power: Student-t (df=2), δ = 1.0", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    t_vals = [summary["regimes"]["hetero_null_type1"][m]["mean_reject_pct"] for m, _, _ in methods]
    t_stds = [summary["regimes"]["hetero_null_type1"][m]["std_reject_pct"] for m, _, _ in methods]
    b2 = ax2.bar([l for _, _, l in methods], t_vals, yerr=t_stds, capsize=3, color=[c for _, c, _ in methods])
    mx2 = max(v + s for v, s in zip(t_vals, t_stds))
    for b, v, s in zip(b2, t_vals, t_stds):
        ax2.text(b.get_x() + b.get_width() / 2, v + s + mx2 * 0.03, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax2.axhline(5.0, color="#0f172a", ls="--", lw=1.2, label="Nominal α = 5%")
    ax2.set_ylim(0, mx2 * 1.28)
    ax2.set_ylabel("False-Positive Rate (%) under Null")
    ax2.set_title("Heteroscedastic Null Type-I Error (n₁=45 σ=1, n₂=15 σ=4)", fontsize=10.0, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8.2, loc="upper right")

    fig.suptitle("Two-Sample Tests: Student t vs Welch t vs Mann-Whitney U vs Permutation (12 × 500 Trials)", fontsize=10.4, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, size=40)
    y = rng.normal(2.0, 1, size=40)
    assert ttest_ind(x, y, equal_var=False).pvalue < 0.001
    assert mannwhitneyu(x, y).pvalue < 0.001
    assert permutation_pvalue(x, y, rng, n_perm=200) < 0.01
    print("rank_vs_ttest_lab self-test: PASS (Welch t, Mann-Whitney U & Permutation strong shift verified)")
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
