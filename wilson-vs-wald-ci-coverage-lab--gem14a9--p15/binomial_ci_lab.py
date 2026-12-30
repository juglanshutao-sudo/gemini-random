#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): Binomial Proportion 95% CI Coverage — Wald vs Wilson Score vs Agresti-Coull vs Clopper-Pearson.

Preregistered Hypotheses:
- H1 (Extreme-Rate Small-Sample Coverage Collapse, n=30, p=0.05): Across 12 independent Monte Carlo
  replications (2,000 trials/seed), the textbook Wald 95% CI suffers catastrophic under-coverage (<= 80%),
  while Wilson Score and Agresti-Coull maintain mean coverage within [93%, 98%].
- H2 (Clopper-Pearson Conservatism vs Width Trade-Off, n=30, p=0.05): Clopper-Pearson Exact guarantees
  >= 95% coverage (conservative) across all seeds, while Wilson Score achieves >= 15% narrower mean interval
  width than Clopper-Pearson without dropping below 93% coverage.

V3 Extension:
- Adds exact analytical Binomial PMF coverage and expected width alongside the 12-seed Monte Carlo
  replication, plus explicit min/max per-seed coverage telemetry.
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
from scipy.stats import beta as beta_dist
from scipy.stats import binom as binom_dist

Z = 1.959963984540054


def wald_ci(k: int, n: int) -> tuple[float, float]:
    ph = k / n
    se = math.sqrt(ph * (1.0 - ph) / n)
    return max(0.0, ph - Z * se), min(1.0, ph + Z * se)


def wilson_ci(k: int, n: int) -> tuple[float, float]:
    ph = k / n
    z2 = Z * Z
    denom = 1.0 + z2 / n
    center = (ph + z2 / (2.0 * n)) / denom
    half = (Z * math.sqrt((ph * (1.0 - ph) + z2 / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def agresti_coull_ci(k: int, n: int) -> tuple[float, float]:
    z2 = Z * Z
    nt = n + z2
    pt = (k + 0.5 * z2) / nt
    half = Z * math.sqrt(pt * (1.0 - pt) / nt)
    return max(0.0, pt - half), min(1.0, pt + half)


def clopper_pearson_ci(k: int, n: int) -> tuple[float, float]:
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return lo, hi


def run_experiment(n_seeds: int = 12) -> dict:
    trials_per_seed = 2000
    regimes = [("n30_p005", 30, 0.05), ("n100_p002", 100, 0.02)]
    methods = [
        ("Wald", wald_ci),
        ("Wilson", wilson_ci),
        ("Agresti_Coull", agresti_coull_ci),
        ("Clopper_Pearson", clopper_pearson_ci),
    ]

    cov = {r: {m: [] for m, _ in methods} for r, _, _ in regimes}
    wid = {r: {m: [] for m, _ in methods} for r, _, _ in regimes}
    exact_cov: dict[str, dict[str, float]] = {}
    exact_wid: dict[str, dict[str, float]] = {}

    for rname, n, p in regimes:
        table = {m: [fn(k, n) for k in range(n + 1)] for m, fn in methods}
        pmf = binom_dist.pmf(np.arange(n + 1), n, p)
        exact_cov[rname] = {}
        exact_wid[rname] = {}
        for m, _ in methods:
            tbl = table[m]
            ec = sum(float(pmf[k]) for k, (lo, hi) in enumerate(tbl) if lo <= p <= hi) * 100.0
            ew = sum(float(pmf[k]) * (hi - lo) for k, (lo, hi) in enumerate(tbl))
            exact_cov[rname][m] = round(ec, 2)
            exact_wid[rname][m] = round(ew, 4)

        for seed in range(n_seeds):
            rng = np.random.default_rng(141500 + n + seed)
            ks = rng.binomial(n, p, size=trials_per_seed)
            for m, _ in methods:
                tbl = table[m]
                hits = 0
                w_sum = 0.0
                for k in ks:
                    lo, hi = tbl[int(k)]
                    if lo <= p <= hi:
                        hits += 1
                    w_sum += (hi - lo)
                cov[rname][m].append(hits / trials_per_seed * 100.0)
                wid[rname][m].append(w_sum / trials_per_seed)

    summary: dict = {
        "config": {"n_seeds": n_seeds, "trials_per_seed": trials_per_seed, "nominal_ci_pct": 95.0},
        "regimes": {},
    }
    for rname, n, p in regimes:
        summary["regimes"][rname] = {
            m: {
                "mean_coverage_pct": round(float(np.mean(cov[rname][m])), 2),
                "std_coverage_pct": round(float(np.std(cov[rname][m], ddof=1)), 2),
                "min_seed_coverage_pct": round(float(np.min(cov[rname][m])), 2),
                "max_seed_coverage_pct": round(float(np.max(cov[rname][m])), 2),
                "exact_pmf_coverage_pct": exact_cov[rname][m],
                "mean_width": round(float(np.mean(wid[rname][m])), 4),
                "exact_pmf_width": exact_wid[rname][m],
            }
            for m, _ in methods
        }

    r1 = summary["regimes"]["n30_p005"]
    summary["derived"] = {
        "h1_wald_cov_n30_p005_pct": r1["Wald"]["mean_coverage_pct"],
        "h1_wilson_cov_n30_p005_pct": r1["Wilson"]["mean_coverage_pct"],
        "h1_ac_cov_n30_p005_pct": r1["Agresti_Coull"]["mean_coverage_pct"],
        "h2_cp_cov_n30_p005_pct": r1["Clopper_Pearson"]["mean_coverage_pct"],
        "h2_cp_min_seed_cov_n30_p005_pct": r1["Clopper_Pearson"]["min_seed_coverage_pct"],
        "h2_wilson_width_cut_vs_cp_pct": round((1.0 - r1["Wilson"]["mean_width"] / r1["Clopper_Pearson"]["mean_width"]) * 100.0, 2),
        "exact_pmf_wilson_width_cut_vs_cp_pct": round((1.0 - r1["Wilson"]["exact_pmf_width"] / r1["Clopper_Pearson"]["exact_pmf_width"]) * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    regimes = ["n30_p005", "n100_p002"]
    r_lbl = ["n = 30, p = 0.05", "n = 100, p = 0.02"]
    methods = [
        ("Wald", "#dc2626", "Wald"),
        ("Wilson", "#2563eb", "Wilson Score"),
        ("Agresti_Coull", "#16a34a", "Agresti-Coull"),
        ("Clopper_Pearson", "#f59e0b", "Clopper-Pearson"),
    ]
    x = np.arange(len(regimes))
    w = 0.20
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), dpi=140)
    for idx, (m, col, lbl) in enumerate(methods):
        cs = [summary["regimes"][r][m]["mean_coverage_pct"] for r in regimes]
        ws = [summary["regimes"][r][m]["mean_width"] for r in regimes]
        b1 = ax1.bar(x + (idx - 1.5) * w, cs, w, color=col, label=lbl)
        for b, v in zip(b1, cs):
            ax1.text(b.get_x() + b.get_width() / 2.0, v + 1.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
        b2 = ax2.bar(x + (idx - 1.5) * w, ws, w, color=col, label=lbl)
        for b, v in zip(b2, ws):
            ax2.text(b.get_x() + b.get_width() / 2.0, v + 0.005, f"{v:.3f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")

    ax1.axhline(95.0, color="#0f172a", ls="--", lw=1.2, label="Nominal 95%")
    ax1.set_ylim(0, 118)
    ax1.set_xticks(x)
    ax1.set_xticklabels(r_lbl)
    ax1.set_ylabel("Empirical Coverage (%)")
    ax1.set_title("Actual Coverage at Nominal 95% CI", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=7.8, loc="lower right")

    ax2.set_ylim(0, 0.24)
    ax2.set_xticks(x)
    ax2.set_xticklabels(r_lbl)
    ax2.set_ylabel("Mean Interval Width (hi - lo)")
    ax2.set_title("Interval Precision (Mean Width)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=7.8, loc="upper right")

    fig.suptitle("Binomial 95% CI Benchmark: Wald vs Wilson vs Agresti-Coull vs Clopper-Pearson (12 Seeds)", fontsize=10.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    lo_w, hi_w = wald_ci(0, 30)
    lo_wi, hi_wi = wilson_ci(0, 30)
    assert lo_w == 0.0 and hi_w == 0.0 and hi_wi > 0.10
    # Verify exact PMF coverage sum at n=30, p=0.05 for Clopper-Pearson is >= 95%
    pmf = binom_dist.pmf(np.arange(31), 30, 0.05)
    cp_cov = sum(float(pmf[k]) for k in range(31) if clopper_pearson_ci(k, 30)[0] <= 0.05 <= clopper_pearson_ci(k, 30)[1])
    assert cp_cov >= 0.95
    print(f"binomial_ci_lab self-test: PASS (k=0/30: Wald=[0,0], Wilson=[0,{hi_wi:.4f}], exact CP cov={cp_cov*100:.2f}%)")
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
