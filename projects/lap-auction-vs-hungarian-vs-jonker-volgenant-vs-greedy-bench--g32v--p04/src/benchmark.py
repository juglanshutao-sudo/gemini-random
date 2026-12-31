"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P04."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .lap_solvers import (
    solve_greedy, solve_auction, solve_hungarian, solve_lapjv,
    cost_uniform, cost_euclidean_2d, cost_near_tied_int,
)

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
ASSETS_DIR = ROOT / "assets"
METHODS = [
    ("Greedy", solve_greedy, "#7f7f7f"),
    ("Auction", solve_auction, "#ff7f0e"),
    ("Hungarian", solve_hungarian, "#1f77b4"),
    ("LAPJV", solve_lapjv, "#2ca02c"),
]


def run_benchmark(seeds: int = 8) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("Uniform_N64", lambda s: cost_uniform(64, s)),
        ("Euclidean2D_N64", lambda s: cost_euclidean_2d(64, s)),
        ("NearTied_N64", lambda s: cost_near_tied_int(64, s)),
    ]
    sizes = [16, 32, 64, 96]

    rows = []
    for reg_name, builder in regimes:
        for seed in range(seeds):
            C = builder(5000 + seed)
            opt = solve_hungarian(C).total_cost
            for m_name, fn, _ in METHODS:
                res = fn(C)
                gap_pct = ((res.total_cost - opt) / max(abs(opt), 1e-9)) * 100.0
                rows.append({
                    "experiment": "regime",
                    "regime": reg_name,
                    "n": C.shape[0],
                    "seed": seed,
                    "method": m_name,
                    "total_cost": round(res.total_cost, 4),
                    "opt_gap_pct": round(max(gap_pct, 0.0), 6),
                    "wall_time_ms": round(res.wall_time_ms, 4),
                    "valid": int(res.valid_bijection),
                })

    scale_rows = []
    for n in sizes:
        for seed in range(seeds):
            C = cost_uniform(n, 6000 + n * 10 + seed)
            opt = solve_hungarian(C).total_cost
            for m_name, fn, _ in METHODS:
                res = fn(C)
                gap_pct = ((res.total_cost - opt) / max(abs(opt), 1e-9)) * 100.0
                scale_rows.append({
                    "experiment": "scaling",
                    "regime": "Uniform",
                    "n": n,
                    "seed": seed,
                    "method": m_name,
                    "total_cost": round(res.total_cost, 4),
                    "opt_gap_pct": round(max(gap_pct, 0.0), 6),
                    "wall_time_ms": round(res.wall_time_ms, 4),
                    "valid": int(res.valid_bijection),
                })

    all_rows = rows + scale_rows
    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        w_csv = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w_csv.writeheader()
        w_csv.writerows(all_rows)

    summary = {"seeds": seeds, "regimes": {}, "scaling_ms": {}}
    for reg_name, _ in regimes:
        summary["regimes"][reg_name] = {}
        for m_name, _, _ in METHODS:
            sub = [r for r in rows if r["regime"] == reg_name and r["method"] == m_name]
            summary["regimes"][reg_name][m_name] = {
                "median_gap_pct": round(float(np.median([r["opt_gap_pct"] for r in sub])), 5),
                "median_wall_ms": round(float(np.median([r["wall_time_ms"] for r in sub])), 3),
                "valid_rate": round(float(np.mean([r["valid"] for r in sub])), 4),
            }
    for n in sizes:
        summary["scaling_ms"][str(n)] = {}
        for m_name, _, _ in METHODS:
            sub = [r["wall_time_ms"] for r in scale_rows if r["n"] == n and r["method"] == m_name]
            summary["scaling_ms"][str(n)][m_name] = round(float(np.median(sub)), 3)

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, [r[0] for r in regimes], sizes)
    return summary


def _plot(summary: dict, regime_names: list[str], sizes: list[int]):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), dpi=150)
    fig.suptitle("Linear Assignment Solvers: Greedy vs Auction vs Hungarian vs LAPJV (8 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    x = np.arange(len(regime_names))
    w_bar = 0.19

    # Panel A: Optimality Gap (%)
    ax = axes[0, 0]
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["median_gap_pct"] for rg in regime_names]
        ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
    ax.set_ylabel("Median Optimality Gap (%)")
    ax.set_title("A. Optimality Gap vs Exact Optimum (0% = Optimal)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8)

    # Panel B: Wall time by regime
    ax = axes[0, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [summary["regimes"][rg][m_name]["median_wall_ms"] for rg in regime_names]
        ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("B. Runtime Across Cost Structures (N=64)")
    ax.grid(axis="y", alpha=0.3)

    # Panel C: Size scaling
    ax = axes[1, 0]
    for m_name, _, color in METHODS:
        ys = [summary["scaling_ms"][str(n)][m_name] for n in sizes]
        ax.loglog(sizes, ys, marker="o", label=m_name, color=color, linewidth=2.0)
    ax.set_xlabel("Matrix Size N")
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("C. Uniform Cost Scaling (N = 16 to 96)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)

    # Panel D: Speedup of LAPJV over Hungarian
    ax = axes[1, 1]
    speedups = [summary["scaling_ms"][str(n)]["Hungarian"] / max(summary["scaling_ms"][str(n)]["LAPJV"], 1e-6) for n in sizes]
    bars = ax.bar([str(n) for n in sizes], speedups, color="#2ca02c", alpha=0.85)
    for b_bar, v in zip(bars, speedups):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v + 0.05, f"{v:.2f}x", ha="center", va="bottom", fontsize=9)
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Matrix Size N")
    ax.set_ylabel("Speedup (Hungarian / LAPJV)")
    ax.set_title("D. LAPJV Speedup over Hungarian (Uniform)")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
