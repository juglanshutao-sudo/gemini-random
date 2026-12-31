"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P01 (V2)."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .solvers import (
    solve_bicg, solve_cgs, solve_bicgstab, solve_tfqmr,
    build_convection_diffusion_2d, build_nonnormal_perturbed, build_indefinite_nonsymmetric,
)

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
ASSETS_DIR = ROOT / "assets"
METHODS = [
    ("BiCG", solve_bicg, "#1f77b4"),
    ("CGS", solve_cgs, "#d62728"),
    ("BiCGSTAB", solve_bicgstab, "#2ca02c"),
    ("TFQMR", solve_tfqmr, "#9467bd"),
]


def _iqr(vals: list[float]):
    if not vals:
        return None, None, None
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return float(q1), float(med), float(q3)


def run_benchmark(seeds: int = 10) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("ConvDiff_Pe5", lambda s: build_convection_diffusion_2d(10, 5.0, s)),
        ("ConvDiff_Pe40", lambda s: build_convection_diffusion_2d(10, 40.0, s)),
        ("NonNormal_g1.4", lambda s: build_nonnormal_perturbed(100, 1.4, s)),
        ("Indefinite_N100", lambda s: build_indefinite_nonsymmetric(100, s)),
    ]

    rows = []
    indef_histories = {m[0]: [] for m in METHODS}
    for reg_name, builder in regimes:
        for seed in range(seeds):
            A, b = builder(1000 + seed)
            for m_name, fn, _ in METHODS:
                res = fn(A, b, tol=1e-8, max_iter=350)
                rows.append({
                    "regime": reg_name,
                    "seed": seed,
                    "method": m_name,
                    "converged": int(res.converged),
                    "breakdown": int(res.breakdown),
                    "iterations": res.iterations,
                    "matvecs": res.matvecs,
                    "true_rel_residual": res.true_rel_residual,
                    "wall_time_ms": round(res.wall_time_ms, 4),
                })
                if reg_name == "Indefinite_N100":
                    indef_histories[m_name].append(res.residual_history)

    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {"seeds": seeds, "regimes": {}}
    for reg_name, _ in regimes:
        summary["regimes"][reg_name] = {}
        for m_name, _, _ in METHODS:
            sub = [r for r in rows if r["regime"] == reg_name and r["method"] == m_name]
            conv_cnt = sum(r["converged"] for r in sub)
            mv_q1, mv_med, mv_q3 = _iqr([r["matvecs"] for r in sub])
            ms_q1, ms_med, ms_q3 = _iqr([r["wall_time_ms"] for r in sub])
            fin_res = [r["true_rel_residual"] for r in sub if np.isfinite(r["true_rel_residual"])]
            med_res = float(np.median(fin_res)) if fin_res else float("inf")
            summary["regimes"][reg_name][m_name] = {
                "converged_count": conv_cnt,
                "total_count": seeds,
                "convergence_rate": round(conv_cnt / seeds, 4),
                "median_matvecs_all": round(mv_med, 1),
                "iqr_matvecs_all": [round(mv_q1, 1), round(mv_q3, 1)],
                "median_wall_ms_all": round(ms_med, 3),
                "iqr_wall_ms_all": [round(ms_q1, 3), round(ms_q3, 3)],
                "median_true_rel_residual": None if not np.isfinite(med_res) else float(f"{med_res:.3e}"),
            }

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, indef_histories, [r[0] for r in regimes])
    return summary


def _plot(summary: dict, indef_histories: dict, regime_names: list[str]):
    seeds = summary["seeds"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=150)
    fig.suptitle(f"Unsymmetric Krylov Solvers: BiCG vs CGS vs BiCGSTAB vs TFQMR ({seeds} Seeds, Median & IQR)", fontsize=13.5, fontweight="bold", y=0.98)
    x = np.arange(len(regime_names))
    w_bar = 0.19

    # Panel A: Convergence rate (no occluding legend!)
    ax = axes[0, 0]
    handles = []
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["convergence_rate"] * 100 for rg in regime_names]
        bars = ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
        handles.append(bars)
        for b_bar, v in zip(bars, vals):
            if v < 100.0:
                ax.text(b_bar.get_x() + b_bar.get_width() / 2, v + 3.0, f"{v:.0f}%", ha="center", va="bottom", fontsize=8, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
    ax.set_ylabel("Convergence Rate (%)")
    ax.set_ylim(0, 118)
    ax.set_title("A. Convergence Success Rate (tol=1e-8)")
    ax.grid(axis="y", alpha=0.3)

    # Panel B: All-trial median + IQR matvecs (log scale)
    ax = axes[0, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        meds, lo, hi = [], [], []
        for rg in regime_names:
            d = summary["regimes"][rg][m_name]
            med = d["median_matvecs_all"]
            q1, q3 = d["iqr_matvecs_all"]
            meds.append(med)
            lo.append(max(med - q1, 0.0))
            hi.append(max(q3 - med, 0.0))
        bars = ax.bar(x + (i - 1.5) * w_bar, meds, width=w_bar, yerr=[lo, hi], capsize=2.5, color=color, alpha=0.9, error_kw={"lw": 1.0})
        for idx_r, (b_bar, rg) in enumerate(zip(bars, regime_names)):
            cc = summary["regimes"][rg][m_name]["converged_count"]
            if cc < seeds:
                ax.text(b_bar.get_x() + b_bar.get_width() / 2, meds[idx_r] * 1.15, f"{cc}/{seeds}", ha="center", va="bottom", fontsize=7.5, color="#111")
    ax.set_yscale("log")
    ax.set_ylim(10, 1400)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
    ax.set_ylabel("Total Matvecs (A@v + A.T@v, log)")
    ax.set_title("B. All-Trial Matvecs (Median ± IQR; n/N if <100% conv)")
    ax.grid(axis="y", which="both", alpha=0.25)

    # Panel C: Indefinite_N100 median + IQR residual trajectory across all seeds
    ax = axes[1, 0]
    for m_name, _, color in METHODS:
        hlist = indef_histories[m_name]
        max_len = min(max(len(h) for h in hlist), 260)
        mat = np.full((len(hlist), max_len), np.nan)
        for idx_s, h in enumerate(hlist):
            arr = np.clip(np.array(h[:max_len], dtype=float), 1e-12, 1e4)
            mat[idx_s, :len(arr)] = arr
            if len(arr) < max_len:
                mat[idx_s, len(arr):] = arr[-1]
        q1 = np.nanpercentile(mat, 25, axis=0)
        med = np.nanpercentile(mat, 50, axis=0)
        q3 = np.nanpercentile(mat, 75, axis=0)
        iters = np.arange(max_len)
        ax.semilogy(iters, med, label=m_name, color=color, linewidth=1.8)
        ax.fill_between(iters, q1, q3, color=color, alpha=0.14)
    ax.axhline(1e-8, color="black", linestyle="--", linewidth=1.0, label="tol=1e-8")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Relative Residual Norm (Median & IQR)")
    ax.set_title("C. Indefinite_N100 Residual Trajectories (All Seeds)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: All-trial median + IQR wall time (log scale)
    ax = axes[1, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        meds, lo, hi = [], [], []
        for rg in regime_names:
            d = summary["regimes"][rg][m_name]
            med = d["median_wall_ms_all"]
            q1, q3 = d["iqr_wall_ms_all"]
            meds.append(med)
            lo.append(max(med - q1, 0.0))
            hi.append(max(q3 - med, 0.0))
        ax.bar(x + (i - 1.5) * w_bar, meds, width=w_bar, yerr=[lo, hi], capsize=2.5, color=color, alpha=0.9, error_kw={"lw": 1.0})
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
    ax.set_ylabel("Wall-Clock Time (ms, log)")
    ax.set_title("D. All-Trial Wall-Clock Time (Median ± IQR)")
    ax.grid(axis="y", which="both", alpha=0.25)

    fig.legend([m[0] for m in METHODS], loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
