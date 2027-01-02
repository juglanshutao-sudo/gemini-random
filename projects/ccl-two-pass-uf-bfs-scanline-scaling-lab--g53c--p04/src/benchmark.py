"""V2 Benchmark: 2D Connected-Component Labeling (interleaved 3x5, mean_components annotation)."""
import csv
import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.ccl_algos import (
    bfs_flood_ccl,
    dfs_flood_ccl,
    two_pass_uf_ccl,
    run_length_scanline_ccl,
)

ROOT = Path(__file__).resolve().parents[1]
ALGOS = [
    ("bfs", "Flood-Fill BFS", bfs_flood_ccl),
    ("dfs", "Flood-Fill DFS (stack)", dfs_flood_ccl),
    ("two_pass_uf", "Two-Pass Union-Find", two_pass_uf_ccl),
    ("scanline_rle", "Run-Length Scanline UF", run_length_scanline_ccl),
]
SIZES = [32, 64, 96, 128]
REGIMES = ["sparse_20pct", "percolation_59pct", "dense_stripes"]


def make_grid(regime: str, n: int, seed: int):
    rng = random.Random(seed)
    if regime == "sparse_20pct":
        return [[1 if rng.random() < 0.20 else 0 for _ in range(n)] for _ in range(n)]
    if regime == "percolation_59pct":
        return [[1 if rng.random() < 0.59 else 0 for _ in range(n)] for _ in range(n)]
    g = [[1 if (y % 2 == 0) else 0 for _ in range(n)] for y in range(n)]
    for y in range(1, n, 2):
        for _ in range(max(1, n // 8)):
            g[y][rng.randrange(n)] = 1
    return g


def run():
    rows = []
    for regime in REGIMES:
        for n in SIZES:
            grids = [make_grid(regime, n, 400 + i) for i in range(3)]
            refs = [bfs_flood_ccl(g) for g in grids]
            for g, (ref_lbl, ref_k) in zip(grids, refs):
                for key, _, fn in ALGOS:
                    lbl, k = fn(g)
                    assert k == ref_k and lbl == ref_lbl
            comp_mean = round(statistics.mean([k for _, k in refs]), 1)
            reps_map = {}
            for key, _, fn in ALGOS:
                t0 = time.perf_counter()
                fn(grids[0])
                dt = time.perf_counter() - t0
                reps_map[key] = max(1, min(40, int(0.020 / max(dt, 1e-6))))
            samples = {k: [] for k, _, _ in ALGOS}
            gc.disable()
            try:
                for rnd in range(5):
                    for idx, g in enumerate(grids):
                        order = list(ALGOS)
                        random.Random(rnd * 41 + idx).shuffle(order)
                        for key, _, fn in order:
                            reps = reps_map[key]
                            s0 = time.perf_counter()
                            for _ in range(reps):
                                fn(g)
                            samples[key].append(((time.perf_counter() - s0) / reps) * 1000.0)
            finally:
                gc.enable()
            for key, label, _ in ALGOS:
                q1, med, q3 = statistics.quantiles(samples[key], n=4)
                rows.append({
                    "regime": regime,
                    "side": n,
                    "pixels": n * n,
                    "algo": key,
                    "label": label,
                    "median_ms": round(med, 4),
                    "q1_ms": round(q1, 4),
                    "q3_ms": round(q3, 4),
                    "reps": reps_map[key],
                    "n_samples": len(samples[key]),
                    "mean_components": comp_mean,
                    "us_per_kpx": round((med * 1000.0) / (n * n / 1000.0), 2),
                })

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    with open(data_dir / "benchmark_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(data_dir / "benchmark_summary.json", "w", encoding="utf-8") as f:
        json.dump({
            "meta": {"sizes": SIZES, "instances": 3, "rounds": 5, "interleaved": True, "gc_disabled": True, "python": platform.python_version()},
            "rows": rows,
        }, f, indent=2)

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 6.9), sharex=True)
    styles = {
        "bfs": ("#d62728", "s", "--"),
        "dfs": ("#ff7f0e", "^", "-."),
        "two_pass_uf": ("#1f77b4", "o", "-"),
        "scanline_rle": ("#2ca02c", "D", ":"),
    }
    titles = {
        "sparse_20pct": "Sparse Dots (p = 0.20)",
        "percolation_59pct": "2D Percolation Threshold (p = 0.59)",
        "dense_stripes": "Dense Horizontal Bars + Bridges",
    }
    for col, regime in enumerate(REGIMES):
        ax_t, ax_u = axes[0, col], axes[1, col]
        max_k = [row["mean_components"] for row in rows if row["regime"] == regime and row["side"] == 128][0]
        for key, label, _ in ALGOS:
            sub = [row for row in rows if row["regime"] == regime and row["algo"] == key]
            xs = [row["side"] for row in sub]
            ys = [row["median_ms"] for row in sub]
            q1s = [row["q1_ms"] for row in sub]
            q3s = [row["q3_ms"] for row in sub]
            us = [row["us_per_kpx"] for row in sub]
            c, mk, ls = styles[key]
            ax_t.plot(xs, ys, color=c, marker=mk, linestyle=ls, linewidth=2, label=label)
            ax_t.fill_between(xs, q1s, q3s, color=c, alpha=0.14)
            ax_u.plot(xs, us, color=c, marker=mk, linestyle=ls, linewidth=2)
        ax_t.set_yscale("log")
        ax_t.set_title(f"{titles[regime]} (N=128: ~{int(round(max_k))} comps)", fontsize=10.0, fontweight="bold")
        ax_t.grid(True, which="both", alpha=0.25)
        ax_u.grid(True, which="both", alpha=0.25)
        ax_u.set_xticks(SIZES)
        ax_u.set_xlabel("Grid Side Length (N × N)")
        if col == 0:
            ax_t.set_ylabel("Labeling Time (ms, median & IQR)")
            ax_u.set_ylabel("Cost per 1,000 Pixels (μs/kpx)")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("2D Connected-Component Labeling (Pure Python, Interleaved 3×5): BFS/DFS vs Two-Pass UF vs Scanline RLE", fontsize=11.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P04 V2 benchmark complete: {len(rows)} rows")


if __name__ == "__main__":
    run()
