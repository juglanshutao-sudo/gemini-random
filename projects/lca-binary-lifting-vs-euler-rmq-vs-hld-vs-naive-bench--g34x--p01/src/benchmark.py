"""Multi-seed benchmark & 4-panel visualization for LCA query engines."""
from __future__ import annotations
import csv
import json
import os
import random
import statistics
import time
import tracemalloc
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .lca_engines import ALL_ENGINES, generate_tree

SEEDS = [101, 202, 303, 404, 505]
SIZES = [500, 1500, 4000, 10000]
SHAPES = ["random", "balanced", "skewed"]
N_QUERIES = 4000


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    records = []
    # Warmup
    p_w, c_w = generate_tree(300, "random", 7)
    for cls in ALL_ENGINES:
        eng = cls(p_w, c_w)
        for i in range(50):
            eng.lca(i, (i * 17) % 300)

    for shape in SHAPES:
        for n in SIZES:
            for seed in SEEDS:
                parent, children = generate_tree(n, shape, seed)
                rng = random.Random(seed + 999)
                queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(N_QUERIES)]
                ref_answers = None
                for cls in ALL_ENGINES:
                    # Measure memory & build time
                    tracemalloc.start()
                    t0 = time.perf_counter()
                    eng = cls(parent, children)
                    build_ms = (time.perf_counter() - t0) * 1000.0
                    _, peak_bytes = tracemalloc.get_traced_memory()
                    tracemalloc.stop()

                    # Measure query throughput
                    t1 = time.perf_counter()
                    ans = [eng.lca(u, v) for u, v in queries]
                    query_ms = (time.perf_counter() - t1) * 1000.0

                    if ref_answers is None:
                        ref_answers = ans
                    mismatches = sum(1 for a, b in zip(ans, ref_answers) if a != b)
                    assert mismatches == 0, f"LCA mismatch for {cls.name}!"
                    records.append({
                        "shape": shape,
                        "n": n,
                        "seed": seed,
                        "engine": cls.name,
                        "build_ms": round(build_ms, 4),
                        "query_ms": round(query_ms, 4),
                        "us_per_query": round((query_ms * 1000.0) / N_QUERIES, 4),
                        "peak_kb": round(peak_bytes / 1024.0, 2),
                        "mismatches": mismatches,
                    })

    # Save raw CSV & JSON
    csv_path = os.path.join(out_dir, "data", "benchmark_raw.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    summary = {"seeds": SEEDS, "sizes": SIZES, "shapes": SHAPES, "n_queries": N_QUERIES, "records": records}
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _agg(records, shape, engine, metric):
    means, stds = [], []
    for n in SIZES:
        vals = [r[metric] for r in records if r["shape"] == shape and r["engine"] == engine and r["n"] == n]
        means.append(statistics.mean(vals))
        stds.append(statistics.stdev(vals) if len(vals) > 1 else 0.0)
    return np.array(means), np.array(stds)


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Naive Parent Walk": "#d95f02",
        "Binary Lifting": "#1b9e77",
        "Euler-Tour RMQ": "#7570b3",
        "Heavy-Light Decomp": "#e7298a",
    }
    markers = {
        "Naive Parent Walk": "o",
        "Binary Lifting": "s",
        "Euler-Tour RMQ": "^",
        "Heavy-Light Decomp": "D",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=160)
    fig.suptitle(
        "Lowest Common Ancestor (LCA) Engine Benchmark — 5 Seeds × 4,000 Queries",
        fontsize=14, fontweight="bold", y=0.98
    )

    # Panel 1: Skewed tree query latency (log-log)
    ax = axes[0, 0]
    for cls in ALL_ENGINES:
        m, s = _agg(records, "skewed", cls.name, "us_per_query")
        ax.errorbar(SIZES, m, yerr=s, label=cls.name, color=colors[cls.name], marker=markers[cls.name], linewidth=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("A. Query Latency on Skewed Trees (85% Chain)")
    ax.set_xlabel("Tree Nodes N (log scale)")
    ax.set_ylabel("Latency (µs / query, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 2: Preprocessing time on random trees
    ax = axes[0, 1]
    for cls in ALL_ENGINES:
        m, s = _agg(records, "random", cls.name, "build_ms")
        ax.errorbar(SIZES, m, yerr=s, label=cls.name, color=colors[cls.name], marker=markers[cls.name], linewidth=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("B. Preprocessing Build Time (Random Trees)")
    ax.set_xlabel("Tree Nodes N (log scale)")
    ax.set_ylabel("Build Time (ms, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 3: Peak memory footprint at N=10,000 across shapes
    ax = axes[1, 0]
    x = np.arange(len(SHAPES))
    width = 0.19
    for idx, cls in enumerate(ALL_ENGINES):
        vals = [
            statistics.mean([r["peak_kb"] for r in records if r["shape"] == sh and r["engine"] == cls.name and r["n"] == max(SIZES)])
            for sh in SHAPES
        ]
        ax.bar(x + (idx - 1.5) * width, vals, width, label=cls.name, color=colors[cls.name], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([s.title() for s in SHAPES])
    ax.set_title(f"C. Peak Index Memory at N = {max(SIZES):,}")
    ax.set_ylabel("Peak Memory (KB)")
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)

    # Panel 4: Query latency across tree topologies at N=10,000 (log scale)
    ax = axes[1, 1]
    for idx, cls in enumerate(ALL_ENGINES):
        vals = [
            statistics.mean([r["us_per_query"] for r in records if r["shape"] == sh and r["engine"] == cls.name and r["n"] == max(SIZES)])
            for sh in SHAPES
        ]
        ax.bar(x + (idx - 1.5) * width, vals, width, label=cls.name, color=colors[cls.name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([s.title() for s in SHAPES])
    ax.set_title(f"D. Topology Sensitivity at N = {max(SIZES):,}")
    ax.set_ylabel("Latency (µs / query, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    fig.tight_layout(rect=[0, 0.01, 1, 0.95])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P01 LCA benchmark complete.")
