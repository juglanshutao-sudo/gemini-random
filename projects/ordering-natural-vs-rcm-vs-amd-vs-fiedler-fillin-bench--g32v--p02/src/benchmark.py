"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P02 (V2)."""
from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .orderings import (
    order_natural, order_rcm, order_min_degree, order_fiedler,
    evaluate_ordering, graph_grid_chords, graph_3d_lattice,
    graph_scale_free_ba, graph_random_geometric,
)

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
ASSETS_DIR = ROOT / "assets"
METHODS = [
    ("Natural", order_natural, "#7f7f7f"),
    ("RCM", order_rcm, "#1f77b4"),
    ("ExactMinDeg", order_min_degree, "#2ca02c"),
    ("Fiedler", order_fiedler, "#ff7f0e"),
]


def _iqr(vals: list[float]):
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return float(q1), float(med), float(q3)


def run_benchmark(seeds: int = 8) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    regimes = [
        ("Grid2D_Chords", lambda s: graph_grid_chords(12, 12, s)),
        ("Lattice3D_5x5x5", lambda s: graph_3d_lattice(5, 5, 5, s)),
        ("ScaleFree_BA120", lambda s: graph_scale_free_ba(120, 2, s)),
        ("Geom2D_N120", lambda s: graph_random_geometric(120, 0.19, s)),
    ]

    rows = []
    for reg_name, builder in regimes:
        for seed in range(seeds):
            adj = builder(2000 + seed)
            for m_name, fn, _ in METHODS:
                # Warmup + 3-repeat median to remove sub-microsecond timer jitter
                _ = fn(adj)
                reps = 15 if m_name == "Natural" else 3
                times = []
                perm = []
                for _ in range(reps):
                    t0 = time.perf_counter()
                    perm = fn(adj)
                    times.append((time.perf_counter() - t0) * 1000.0)
                dt = float(np.median(times))
                metrics = evaluate_ordering(adj, perm)
                rows.append({
                    "regime": reg_name,
                    "seed": seed,
                    "method": m_name,
                    "order_ms": round(dt, 5),
                    **metrics,
                })

    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        w_csv = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w_csv.writeheader()
        w_csv.writerows(rows)

    summary = {"seeds": seeds, "regimes": {}}
    for reg_name, _ in regimes:
        summary["regimes"][reg_name] = {}
        for m_name, _, _ in METHODS:
            sub = [r for r in rows if r["regime"] == reg_name and r["method"] == m_name]
            fr_q1, fr_m, fr_q3 = _iqr([r["fill_ratio"] for r in sub])
            bw_q1, bw_m, bw_q3 = _iqr([r["bandwidth"] for r in sub])
            fl_q1, fl_m, fl_q3 = _iqr([r["chol_flops"] for r in sub])
            ms_q1, ms_m, ms_q3 = _iqr([r["order_ms"] for r in sub])
            summary["regimes"][reg_name][m_name] = {
                "median_fill_ratio": round(fr_m, 4),
                "iqr_fill_ratio": [round(fr_q1, 4), round(fr_q3, 4)],
                "median_bandwidth": round(bw_m, 1),
                "iqr_bandwidth": [round(bw_q1, 1), round(bw_q3, 1)],
                "median_chol_flops": round(fl_m, 1),
                "iqr_chol_flops": [round(fl_q1, 1), round(fl_q3, 1)],
                "median_order_ms": round(ms_m, 5),
                "iqr_order_ms": [round(ms_q1, 5), round(ms_q3, 5)],
            }

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, [r[0] for r in regimes])
    return summary


def _plot(summary: dict, regime_names: list[str]):
    seeds = summary["seeds"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=150)
    fig.suptitle(f"Sparse SPD Orderings: Natural vs RCM vs ExactMinDeg vs Fiedler ({seeds} Seeds, Median ± IQR)", fontsize=13.5, fontweight="bold", y=0.98)
    x = np.arange(len(regime_names))
    w_bar = 0.19

    panels = [
        (axes[0, 0], "median_fill_ratio", "iqr_fill_ratio", "Fill-In Ratio nnz(L)/nnz(tril(A))", "A. Cholesky Symbolic Fill-In Ratio (Lower is Better)", False),
        (axes[0, 1], "median_bandwidth", "iqr_bandwidth", "Matrix Bandwidth", "B. Matrix Bandwidth (Lower is Better)", False),
        (axes[1, 0], "median_chol_flops", "iqr_chol_flops", "Symbolic Cholesky FLOPs (log)", "C. Cholesky Factorization FLOPs (Lower is Better)", True),
        (axes[1, 1], "median_order_ms", "iqr_order_ms", "Ordering Runtime (ms, log)", "D. Ordering Time Cost (Log Scale; Repeated-Run Median)", True),
    ]
    for ax, key, iqr_key, ylabel, title, use_log in panels:
        for i, (m_name, _, color) in enumerate(METHODS):
            meds, lo, hi = [], [], []
            for rg in regime_names:
                m = summary["regimes"][rg][m_name][key]
                q1, q3 = summary["regimes"][rg][m_name][iqr_key]
                meds.append(m)
                lo.append(max(m - q1, 0.0))
                hi.append(max(q3 - m, 0.0))
            ax.bar(x + (i - 1.5) * w_bar, meds, width=w_bar, yerr=[lo, hi], capsize=2.5, color=color, alpha=0.9, error_kw={"lw": 1.0})
        if use_log:
            ax.set_yscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels(regime_names, rotation=12, fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(axis="y", which="both", alpha=0.25)

    fig.legend([m[0] for m in METHODS], loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    plt.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
