"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P01."""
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


def run_benchmark(seeds: int = 8) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    regimes = [
        ("ConvDiff_Pe5", lambda s: build_convection_diffusion_2d(10, 5.0, s)),
        ("ConvDiff_Pe40", lambda s: build_convection_diffusion_2d(10, 40.0, s)),
        ("NonNormal_g1.4", lambda s: build_nonnormal_perturbed(100, 1.4, s)),
        ("Indefinite_N100", lambda s: build_indefinite_nonsymmetric(100, s)),
    ]

    rows = []
    histories = {}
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
                if seed == 0 and reg_name == "ConvDiff_Pe40":
                    histories[m_name] = res.residual_history

    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {"seeds": seeds, "regimes": {}}
    for reg_name, _ in regimes:
        summary["regimes"][reg_name] = {}
        for m_name, _, _ in METHODS:
            sub = [r for r in rows if r["regime"] == reg_name and r["method"] == m_name]
            conv_rate = float(np.mean([r["converged"] for r in sub]))
            conv_sub = [r for r in sub if r["converged"] == 1]
            med_mv = float(np.median([r["matvecs"] for r in conv_sub])) if conv_sub else float("nan")
            med_ms = float(np.median([r["wall_time_ms"] for r in conv_sub])) if conv_sub else float("nan")
            med_res = float(np.median([r["true_rel_residual"] for r in sub if np.isfinite(r["true_rel_residual"])])) if any(np.isfinite(r["true_rel_residual"]) for r in sub) else float("inf")
            summary["regimes"][reg_name][m_name] = {
                "convergence_rate": round(conv_rate, 4),
                "median_matvecs": None if np.isnan(med_mv) else round(med_mv, 1),
                "median_wall_ms": None if np.isnan(med_ms) else round(med_ms, 3),
                "median_true_rel_residual": None if not np.isfinite(med_res) else float(f"{med_res:.3e}"),
            }

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, histories, [r[0] for r in regimes])
    return summary


def _plot(summary: dict, histories: dict, regime_names: list[str]):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), dpi=150)
    fig.suptitle("Unsymmetric Krylov Solvers: BiCG vs CGS vs BiCGSTAB vs TFQMR (8 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel 1: Convergence rate
    ax = axes[0, 0]
    x = np.arange(len(regime_names))
    w_bar = 0.19
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["convergence_rate"] * 100 for rg in regime_names]
        ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=15, fontsize=9)
    ax.set_ylabel("Convergence Rate (%)")
    ax.set_ylim(0, 115)
    ax.set_title("A. Convergence Success Rate (tol=1e-8)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")

    # Panel 2: Median matvecs on converged runs
    ax = axes[0, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["median_matvecs"] or 0.0 for rg in regime_names]
        ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=15, fontsize=9)
    ax.set_ylabel("Median Matrix-Vector Products")
    ax.set_title("B. Total Matvecs (A@v + A.T@v) to Converge")
    ax.grid(axis="y", alpha=0.3)

    # Panel 3: Residual trajectory on ConvDiff_Pe40
    ax = axes[1, 0]
    for m_name, _, color in METHODS:
        h = histories.get(m_name, [])
        if h:
            clipped = np.clip(np.array(h, dtype=float), 1e-16, 1e6)
            ax.semilogy(np.arange(len(clipped)), clipped, label=m_name, color=color, linewidth=1.8)
    ax.axhline(1e-8, color="black", linestyle="--", linewidth=1.0, label="tol=1e-8")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Relative Residual Norm")
    ax.set_title("C. Residual Trajectory (ConvDiff Pe=40, Seed 0)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)

    # Panel 4: Median wall time
    ax = axes[1, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["median_wall_ms"] or 0.0 for rg in regime_names]
        ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=15, fontsize=9)
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("D. Wall-Clock Time Across Regimes")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    s = run_benchmark()
    print(json.dumps(s, indent=2))
