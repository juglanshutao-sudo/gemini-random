"""Multi-seed benchmark & 4-panel visualization for LCA engines (V2: decoupled tracemalloc, GC-isolated, median+IQR)."""
from __future__ import annotations
import csv
import gc
import json
import os
import platform
import random
import statistics
import time
import tracemalloc
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np

from .lca_engines import ALL_ENGINES, generate_tree

SEEDS = [101, 202, 303, 404, 505]
SIZES = [500, 1500, 4000, 10000]
SHAPES = ["random", "balanced", "skewed", "caterpillar"]
N_QUERIES = 4000
INNER_REPEATS = 3


def _robust_stats(vals: List[float]):
    arr = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(arr, [25, 50, 75])
    return float(med), float(med - q25), float(q75 - med)


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup across sizes
    for n_w in (500, 4000):
        p_w, c_w = generate_tree(n_w, "random", 7)
        for cls in ALL_ENGINES:
            eng = cls(p_w, c_w)
            for i in range(100):
                eng.lca(i, (i * 17) % n_w)

    records = []
    for shape in SHAPES:
        for n in SIZES:
            for seed in SEEDS:
                parent, children = generate_tree(n, shape, seed)
                rng = random.Random(seed + 999)
                queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(N_QUERIES)]
                ref_answers = None
                order = list(ALL_ENGINES)
                rng.shuffle(order)

                for cls in order:
                    # Pass 1: Pure build & query timing with GC disabled (NO tracemalloc!)
                    gc.collect()
                    gc.disable()
                    try:
                        build_runs = []
                        eng = None
                        for _ in range(INNER_REPEATS):
                            t0 = time.perf_counter()
                            eng = cls(parent, children)
                            build_runs.append((time.perf_counter() - t0) * 1000.0)
                        build_ms = statistics.median(build_runs)

                        query_runs = []
                        ans = None
                        for _ in range(INNER_REPEATS):
                            t1 = time.perf_counter()
                            ans = [eng.lca(u, v) for u, v in queries]
                            query_runs.append((time.perf_counter() - t1) * 1000.0)
                        query_ms = statistics.median(query_runs)
                    finally:
                        gc.enable()

                    # Pass 2: Separate memory measurement
                    gc.collect()
                    tracemalloc.start()
                    _ = cls(parent, children)
                    _, peak_bytes = tracemalloc.get_traced_memory()
                    tracemalloc.stop()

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

    csv_path = os.path.join(out_dir, "data", "benchmark_raw.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    summary = {
        "env": {"python": platform.python_version(), "numpy": np.__version__, "inner_repeats": INNER_REPEATS},
        "seeds": SEEDS, "sizes": SIZES, "shapes": SHAPES, "n_queries": N_QUERIES, "records": records,
    }
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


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
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=160)
    fig.suptitle(
        "Lowest Common Ancestor (LCA) Engine Benchmark — Median ± IQR (5 Seeds × 4,000 Queries)",
        fontsize=13.5, fontweight="bold", y=0.985
    )

    # Panel 1: Skewed tree query latency (median + IQR)
    ax = axes[0, 0]
    for cls in ALL_ENGINES:
        meds, los, his = [], [], []
        for n in SIZES:
            vals = [r["us_per_query"] for r in records if r["shape"] == "skewed" and r["engine"] == cls.name and r["n"] == n]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(SIZES, meds, yerr=[los, his], label=cls.name, color=colors[cls.name], marker=markers[cls.name], linewidth=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2g"))
    ax.set_title("A. Query Latency on Skewed Trees (85% Chain)")
    ax.set_xlabel("Tree Nodes N")
    ax.set_ylabel("Latency (µs / query, log)")

    # Panel 2: Preprocessing build time (decoupled from tracemalloc)
    ax = axes[0, 1]
    for cls in ALL_ENGINES:
        meds, los, his = [], [], []
        for n in SIZES:
            vals = [r["build_ms"] for r in records if r["shape"] == "random" and r["engine"] == cls.name and r["n"] == n]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(SIZES, meds, yerr=[los, his], label=cls.name, color=colors[cls.name], marker=markers[cls.name], linewidth=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.get_xaxis().set_major_formatter(ticker.ScalarFormatter())
    ax.set_title("B. Preprocessing Build Time (Random, GC-Isolated)")
    ax.set_xlabel("Tree Nodes N")
    ax.set_ylabel("Build Time (ms, log)")

    # Panel 3: Peak memory at N=10,000 across 4 shapes
    ax = axes[1, 0]
    x = np.arange(len(SHAPES))
    width = 0.19
    for idx, cls in enumerate(ALL_ENGINES):
        vals = [
            statistics.median([r["peak_kb"] for r in records if r["shape"] == sh and r["engine"] == cls.name and r["n"] == max(SIZES)])
            for sh in SHAPES
        ]
        ax.bar(x + (idx - 1.5) * width, vals, width, label=cls.name, color=colors[cls.name], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([s.title() for s in SHAPES])
    ax.set_title(f"C. Peak Index Memory at N = {max(SIZES):,} (Separate Pass)")
    ax.set_ylabel("Peak Memory (KB)")

    # Panel 4: Topology sensitivity at N=10,000 (median + IQR whiskers)
    ax = axes[1, 1]
    for idx, cls in enumerate(ALL_ENGINES):
        meds, los, his = [], [], []
        for sh in SHAPES:
            vals = [r["us_per_query"] for r in records if r["shape"] == sh and r["engine"] == cls.name and r["n"] == max(SIZES)]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.bar(x + (idx - 1.5) * width, meds, width, yerr=[los, his], capsize=2, label=cls.name, color=colors[cls.name], alpha=0.9)
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.2g"))
    ax.set_xticks(x)
    ax.set_xticklabels([s.title() for s in SHAPES])
    ax.set_title(f"D. Topology Sensitivity at N = {max(SIZES):,} (Median ± IQR)")
    ax.set_ylabel("Latency (µs / query, log)")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    fig.tight_layout(rect=[0, 0.01, 1, 0.90])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P01 V2 LCA benchmark complete.")
