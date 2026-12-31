"""Run multi-seed Matrix Square Root benchmark and generate 4-panel chart."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .solvers import denman_beavers, newton_schulz_sqrtm, schur_bjorck_sqrtm, make_test_matrix

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["SPD_WellCond", "SPD_IllCond_1e4", "NonNormal_PosSpec", "NearSingular_1e6"]
METHODS = ["DenmanBeavers", "ScaledDB", "NewtonSchulz", "SchurBjorck"]
COLORS = {"DenmanBeavers": "#1f77b4", "ScaledDB": "#2ca02c", "NewtonSchulz": "#d62728", "SchurBjorck": "#9467bd"}


def run_benchmark(n: int = 32, seeds: int = 8) -> dict:
    rows = []
    summary = {"n": n, "seeds": seeds, "regimes": {}}
    for reg in REGIMES:
        summary["regimes"][reg] = {}
        by_m = {m: [] for m in METHODS}
        for s in range(seeds):
            A = make_test_matrix(reg, n=n, seed=100 + s)
            res_map = {
                "DenmanBeavers": denman_beavers(A, scaled=False),
                "ScaledDB": denman_beavers(A, scaled=True),
                "NewtonSchulz": newton_schulz_sqrtm(A),
                "SchurBjorck": schur_bjorck_sqrtm(A),
            }
            for m, r in res_map.items():
                by_m[m].append(r)
                rows.append({
                    "regime": reg, "seed": s, "method": m,
                    "converged": int(r.converged), "iters": r.iters,
                    "rel_residual": r.rel_residual, "wall_ms": r.wall_ms,
                })
        for m in METHODS:
            rs = by_m[m]
            resids = [r.rel_residual if np.isfinite(r.rel_residual) else 1.0 for r in rs]
            wms = [r.wall_ms for r in rs]
            its = [r.iters for r in rs]
            summary["regimes"][reg][m] = {
                "convergence_rate": round(sum(r.converged for r in rs) / len(rs), 3),
                "median_rel_residual": float(f"{np.median(resids):.3e}"),
                "iqr_rel_residual": [float(f"{np.percentile(resids, 25):.3e}"), float(f"{np.percentile(resids, 75):.3e}")],
                "median_iters": round(float(np.median(its)), 1),
                "median_wall_ms": round(float(np.median(wms)), 3),
                "iqr_wall_ms": [round(float(np.percentile(wms, 25)), 3), round(float(np.percentile(wms, 75)), 3)],
            }
    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    with (ROOT / "results/raw_trials.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "results/summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    plot_benchmark(summary)
    return summary


def plot_benchmark(summary: dict) -> None:
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    x = np.arange(len(REGIMES))
    w = 0.19

    # Panel A: Relative Residual (log)
    ax = axes[0, 0]
    for i, m in enumerate(METHODS):
        vals = [max(summary["regimes"][r][m]["median_rel_residual"], 1e-16) for r in REGIMES]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.axhline(1e-6, color="black", linestyle="--", linewidth=0.9, alpha=0.7)
    ax.set_title("A. Relative Residual ||X^2 - A||_F / ||A||_F (log, Lower Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Median Relative Residual")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Convergence Rate
    ax = axes[0, 1]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["convergence_rate"] * 100.0 for r in REGIMES]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_ylim(0, 118)
    ax.set_title("B. Convergence Success Rate (Residual < 1e-6)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Success Rate (%)")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Median Iterations
    ax = axes[1, 0]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["median_iters"] for r in REGIMES]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_title("C. Iterations to Convergence (SchurBjorck = 1 Direct Pass)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Median Iterations")
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Wall-Clock Time (log)
    ax = axes[1, 1]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["median_wall_ms"] for r in REGIMES]
        lo = [max(0.0, v - summary["regimes"][r][m]["iqr_wall_ms"][0]) for v, r in zip(vals, REGIMES)]
        hi = [max(0.0, summary["regimes"][r][m]["iqr_wall_ms"][1] - v) for v, r in zip(vals, REGIMES)]
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=[lo, hi], capsize=2.5, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("D. Wall-Clock Runtime (ms, log, Median +/- IQR)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Wall Time (ms)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("Matrix Square Root Solvers: Denman-Beavers vs Scaled DB vs Newton-Schulz vs Schur-Bjorck (N=32, 8 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
