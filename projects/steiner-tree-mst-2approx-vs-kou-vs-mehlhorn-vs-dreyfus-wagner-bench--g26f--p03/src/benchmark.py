"""Benchmark Exact Dreyfus-Wagner vs KMB vs Mehlhorn vs Takahashi-Matsuyama."""
from __future__ import annotations
import json
import pathlib
import random
import statistics
import time
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .methods import (
    generate_random_geometric_graph,
    steiner_dreyfus_wagner,
    steiner_kmb,
    steiner_mehlhorn,
    steiner_takahashi_matsuyama,
    verify_steiner_tree,
)


def run_benchmark(out_dir: pathlib.Path) -> Dict:
    n_nodes = 35
    k_values = [4, 6, 8, 10]
    n_trials = 15
    algos = ["dreyfus_wagner", "kmb", "mehlhorn", "takahashi_matsuyama"]

    by_k: Dict[str, Dict] = {}
    for k in k_values:
        ratios = {a: [] for a in algos}
        times_ms = {a: [] for a in algos}
        for seed in range(n_trials):
            adj = generate_random_geometric_graph(n_nodes, radius=0.34, seed=260300 + k * 100 + seed)
            rng = random.Random(260350 + k * 100 + seed)
            terminals = rng.sample(range(n_nodes), k)

            t0 = time.perf_counter()
            opt = steiner_dreyfus_wagner(adj, terminals)
            times_ms["dreyfus_wagner"].append((time.perf_counter() - t0) * 1000.0)
            ratios["dreyfus_wagner"].append(1.0)

            for name, fn in [
                ("kmb", steiner_kmb),
                ("mehlhorn", steiner_mehlhorn),
                ("takahashi_matsuyama", steiner_takahashi_matsuyama),
            ]:
                t0 = time.perf_counter()
                w, edges = fn(adj, terminals)
                dt = (time.perf_counter() - t0) * 1000.0
                assert verify_steiner_tree(n_nodes, edges, terminals), f"{name} invalid tree"
                ratios[name].append(w / max(opt, 1e-12))
                times_ms[name].append(dt)

        by_k[str(k)] = {
            a: {
                "mean_ratio": round(float(statistics.mean(ratios[a])), 5),
                "p95_ratio": round(float(np.percentile(ratios[a], 95)), 5),
                "max_ratio": round(float(max(ratios[a])), 5),
                "median_ms": round(float(statistics.median(times_ms[a])), 4),
            }
            for a in algos
        }

    metrics = {"n_nodes": n_nodes, "k_values": k_values, "n_trials": n_trials, "by_k": by_k}
    (out_dir / "data").mkdir(parents=True, exist_ok=True)
    (out_dir / "assets").mkdir(parents=True, exist_ok=True)
    (out_dir / "data" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 2-panel figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    palette = {
        "dreyfus_wagner": "#2c3e50",
        "kmb": "#0275d8",
        "mehlhorn": "#16a085",
        "takahashi_matsuyama": "#e67e22",
    }
    labels = {
        "dreyfus_wagner": "Dreyfus-Wagner (Exact OPT)",
        "kmb": "Kou-Markowsky-Berman (KMB)",
        "mehlhorn": "Mehlhorn (Voronoi Fast)",
        "takahashi_matsuyama": "Takahashi-Matsuyama (Greedy)",
    }

    for a in ["kmb", "mehlhorn", "takahashi_matsuyama"]:
        means = [by_k[str(k)][a]["mean_ratio"] for k in k_values]
        ax1.plot(k_values, means, "o-", lw=2.2, ms=6, color=palette[a], label=labels[a])
    ax1.axhline(1.0, color="#2c3e50", ls="--", lw=1.3, label="Exact OPT = 1.000")
    ax1.set_title("A. Mean Approximation Ratio vs Terminal Count |S| (n=35)", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Number of terminals |S|", fontsize=10)
    ax1.set_ylabel("Weight / OPT (lower is better)", fontsize=10)
    ax1.set_xticks(k_values)
    ax1.grid(True, alpha=0.25)
    ax1.legend(fontsize=8.5, loc="upper right")

    for a in algos:
        ms = [by_k[str(k)][a]["median_ms"] for k in k_values]
        ax2.semilogy(k_values, ms, "o-", lw=2.2, ms=6, color=palette[a], label=labels[a])
    ax2.set_title("B. Median Runtime Scaling vs |S| (log scale)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Number of terminals |S|", fontsize=10)
    ax2.set_ylabel("Median runtime (ms)", fontsize=10)
    ax2.set_xticks(k_values)
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Graph Steiner Tree: Exact Dreyfus-Wagner vs KMB vs Mehlhorn vs Greedy", fontsize=12.5, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    return metrics


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parents[1]
    res = run_benchmark(root)
    print(json.dumps(res["by_k"]["10"], indent=2))
