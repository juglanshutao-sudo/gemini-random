"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P02."""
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
    ("MinDegree", order_min_degree, "#2ca02c"),
    ("Fiedler", order_fiedler, "#ff7f0e"),
]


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
                t0 = time.perf_counter()
                perm = fn(adj)
                dt = (time.perf_counter() - t0) * 1000.0
                metrics = evaluate_ordering(adj, perm)
                rows.append({
                    "regime": reg_name,
                    "seed": seed,
                    "method": m_name,
                    "order_ms": round(dt, 4),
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
            summary["regimes"][reg_name][m_name] = {
                "median_fill_ratio": round(float(np.median([r["fill_ratio"] for r in sub])), 4),
                "median_chol_nnz": round(float(np.median([r["chol_nnz"] for r in sub])), 1),
                "median_bandwidth": round(float(np.median([r["bandwidth"] for r in sub])), 1),
                "median_envelope": round(float(np.median([r["envelope"] for r in sub])), 1),
                "median_order_ms": round(float(np.median([r["order_ms"] for r in sub])), 3),
            }

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, [r[0] for r in regimes])
    return summary


def _plot(summary: dict, regime_names: list[str]):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), dpi=150)
    fig.suptitle("Sparse SPD Matrix Orderings: Natural vs RCM vs MinDegree vs Fiedler (8 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    x = np.arange(len(regime_names))
    w_bar = 0.19

    panels = [
        (axes[0, 0], "median_fill_ratio", "Fill-In Ratio nnz(L) / nnz(tril(A))", "A. Cholesky Symbolic Fill-In Ratio (Lower is Better)"),
        (axes[0, 1], "median_bandwidth", "Matrix Bandwidth", "B. Matrix Bandwidth (Lower is Better)"),
        (axes[1, 0], "median_envelope", "Matrix Envelope / Profile", "C. Envelope / Profile Size (Lower is Better)"),
        (axes[1, 1], "median_order_ms", "Ordering Runtime (ms)", "D. Ordering Time Cost (ms)"),
    ]
    for ax, key, ylabel, title in panels:
        for i, (m_name, _, color) in enumerate(METHODS):
            vals = [summary["regimes"][rg][m_name][key] for rg in regime_names]
            ax.bar(x + (i - 1.5) * w_bar, vals, width=w_bar, label=m_name, color=color, alpha=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(regime_names, rotation=15, fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(axis="y", alpha=0.3)
    axes[0, 0].legend(fontsize=8, loc="upper right")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
