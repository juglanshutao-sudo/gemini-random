"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P04 (V2)."""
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


def _iqr(vals: list[float]):
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return float(q1), float(med), float(q3)


def run_benchmark(seeds: int = 8) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("Uniform_N64", lambda s: cost_uniform(64, s)),
        ("Euclidean2D_N64", lambda s: cost_euclidean_2d(64, s)),
        ("NearTied_N64", lambda s: cost_near_tied_int(64, s)),
    ]
    sizes = [16, 32, 64, 96, 128]

    rows = []
    for reg_name, builder in regimes:
        for seed in range(seeds):
            C = builder(5000 + seed)
            res_map = {m_name: fn(C) for m_name, fn, _ in METHODS}
            opt = min(res_map["Hungarian"].total_cost, res_map["LAPJV"].total_cost)
            for m_name, _, _ in METHODS:
                res = res_map[m_name]
                gap_pct = ((res.total_cost - opt) / max(abs(opt), 1e-9)) * 100.0
                rows.append({
                    "experiment": "regime",
                    "regime": reg_name,
                    "n": C.shape[0],
                    "seed": seed,
                    "method": m_name,
                    "total_cost": round(res.total_cost, 6),
                    "opt_gap_pct": round(gap_pct, 6),
                    "wall_time_ms": round(res.wall_time_ms, 4),
                    "valid": int(res.valid_bijection),
                })

    scale_rows = []
    for n in sizes:
        for seed in range(seeds):
            C = cost_uniform(n, 6000 + n * 10 + seed)
            res_map = {m_name: fn(C) for m_name, fn, _ in METHODS}
            opt = min(res_map["Hungarian"].total_cost, res_map["LAPJV"].total_cost)
            for m_name, _, _ in METHODS:
                res = res_map[m_name]
                gap_pct = ((res.total_cost - opt) / max(abs(opt), 1e-9)) * 100.0
                scale_rows.append({
                    "experiment": "scaling",
                    "regime": "Uniform",
                    "n": n,
                    "seed": seed,
                    "method": m_name,
                    "total_cost": round(res.total_cost, 6),
                    "opt_gap_pct": round(gap_pct, 6),
                    "wall_time_ms": round(res.wall_time_ms, 4),
                    "valid": int(res.valid_bijection),
                })

    all_rows = rows + scale_rows
    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        w_csv = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w_csv.writeheader()
        w_csv.writerows(all_rows)

    summary = {"seeds": seeds, "regimes": {}, "scaling_ms": {}, "scaling_iqr_ms": {}}
    for reg_name, _ in regimes:
        summary["regimes"][reg_name] = {}
        for m_name, _, _ in METHODS:
            sub = [r for r in rows if r["regime"] == reg_name and r["method"] == m_name]
            g_q1, g_m, g_q3 = _iqr([r["opt_gap_pct"] for r in sub])
            t_q1, t_m, t_q3 = _iqr([r["wall_time_ms"] for r in sub])
            summary["regimes"][reg_name][m_name] = {
                "median_gap_pct": round(g_m, 6),
                "max_gap_pct": round(float(np.max([r["opt_gap_pct"] for r in sub])), 6),
                "iqr_gap_pct": [round(g_q1, 6), round(g_q3, 6)],
                "median_wall_ms": round(t_m, 3),
                "iqr_wall_ms": [round(t_q1, 3), round(t_q3, 3)],
                "valid_rate": round(float(np.mean([r["valid"] for r in sub])), 4),
            }
    for n in sizes:
        summary["scaling_ms"][str(n)] = {}
        summary["scaling_iqr_ms"][str(n)] = {}
        for m_name, _, _ in METHODS:
            sub = [r["wall_time_ms"] for r in scale_rows if r["n"] == n and r["method"] == m_name]
            q1, med, q3 = _iqr(sub)
            summary["scaling_ms"][str(n)][m_name] = round(med, 3)
            summary["scaling_iqr_ms"][str(n)][m_name] = [round(q1, 3), round(q3, 3)]

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, [r[0] for r in regimes], sizes)
    return summary


def _plot(summary: dict, regime_names: list[str], sizes: list[int]):
    seeds = summary["seeds"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=150)
    fig.suptitle(f"Linear Assignment Solvers: Greedy vs Auction vs Vectorized Hungarian vs LAPJV ({seeds} Seeds)", fontsize=13.5, fontweight="bold", y=0.98)
    x = np.arange(len(regime_names))
    w_bar = 0.19

    # Panel A: Symlog Optimality Gap (%)
    ax = axes[0, 0]
    for i, (m_name, _, color) in enumerate(METHODS):
        vals = [max(summary["regimes"][rg][m_name]["median_gap_pct"], 0.0) for rg in regime_names]
        bars = ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
        for b_bar, v in zip(bars, vals):
            if v > 0.0:
                ax.text(b_bar.get_x() + b_bar.get_width() / 2, v * 1.15 + 0.0005, f"{v:.2g}%", ha="center", va="bottom", fontsize=7.5)
    ax.set_yscale("symlog", linthresh=0.01)
    ax.set_ylim(0, 260)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=10, fontsize=9)
    ax.set_ylabel("Median Optimality Gap (%, symlog)")
    ax.set_title("A. Optimality Gap vs Exact Optimum (0% = Optimal)")
    ax.grid(axis="y", which="both", alpha=0.25)

    # Panel B: Log-scale wall time by regime + IQR
    ax = axes[0, 1]
    for i, (m_name, _, color) in enumerate(METHODS):
        meds, lo, hi = [], [], []
        for rg in regime_names:
            m = summary["regimes"][rg][m_name]["median_wall_ms"]
            q1, q3 = summary["regimes"][rg][m_name]["iqr_wall_ms"]
            meds.append(m)
            lo.append(max(m - q1, 0.0))
            hi.append(max(q3 - m, 0.0))
        ax.bar(x + (i - 1.5) * w_bar, meds, width=w_bar, yerr=[lo, hi], capsize=2.5, color=color, alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(regime_names, rotation=10, fontsize=9)
    ax.set_ylabel("Median Wall Time (ms, log)")
    ax.set_title("B. Runtime Across Cost Structures (N=64, Median ± IQR)")
    ax.grid(axis="y", which="both", alpha=0.25)

    # Panel C: Size scaling with explicit x-ticks + empirical slopes
    ax = axes[1, 0]
    for m_name, _, color in METHODS:
        ys = [summary["scaling_ms"][str(n)][m_name] for n in sizes]
        q1s = [summary["scaling_iqr_ms"][str(n)][m_name][0] for n in sizes]
        q3s = [summary["scaling_iqr_ms"][str(n)][m_name][1] for n in sizes]
        slope = np.polyfit(np.log2(sizes[-3:]), np.log2(ys[-3:]), 1)[0]
        ax.loglog(sizes, ys, marker="o", label=f"{m_name} (m={slope:.2f})", color=color, linewidth=2.0)
        ax.fill_between(sizes, q1s, q3s, color=color, alpha=0.14)
    ax.set_xticks(sizes)
    ax.xaxis.set_minor_formatter(plt.NullFormatter())
    ax.set_xticklabels([str(n) for n in sizes])
    ax.set_xlabel("Matrix Size N")
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("C. Uniform Cost Scaling (N = 16 to 128)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)

    # Panel D: Fair Speedup of LAPJV over Vectorized Hungarian
    ax = axes[1, 1]
    speedups = [summary["scaling_ms"][str(n)]["Hungarian"] / max(summary["scaling_ms"][str(n)]["LAPJV"], 1e-6) for n in sizes]
    bars = ax.bar([str(n) for n in sizes], speedups, color="#2ca02c", alpha=0.85)
    ax.set_ylim(0, max(speedups) * 1.18)
    for b_bar, v in zip(bars, speedups):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v + max(speedups) * 0.025, f"{v:.2f}x", ha="center", va="bottom", fontsize=9)
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Matrix Size N")
    ax.set_ylabel("Speedup (Vec-Hungarian / LAPJV)")
    ax.set_title("D. Algorithmic Speedup: LAPJV vs Vectorized Hungarian")
    ax.grid(axis="y", alpha=0.3)

    fig.legend([m[0] for m in METHODS], loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
