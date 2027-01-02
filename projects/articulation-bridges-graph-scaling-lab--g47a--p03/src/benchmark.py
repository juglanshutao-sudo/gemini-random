"""CPU-time scaling benchmark for Graph Bridges & Articulation Points (P03 V2)."""
from __future__ import annotations

import csv
import gc
import json
import os
import random
import statistics
import sys
import time
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bridges_algos import (
    naive_edge_removal_bridges,
    schmidt_chain_bridges,
    tarjan_iterative,
    tarjan_recursive,
)

sys.setrecursionlimit(20000)


def make_graph(n: int, regime: str, seed: int) -> List[List[int]]:
    rng = random.Random(seed)
    adj_sets = [set() for _ in range(n)]

    def add(u: int, v: int) -> None:
        if u != v:
            adj_sets[u].add(v)
            adj_sets[v].add(u)

    if regime == "sparse_er":
        m = int(n * 2.2)
        for _ in range(m):
            add(rng.randrange(n), rng.randrange(n))
    elif regime == "ring_chain":
        k = 10
        for start in range(0, n, k):
            end = min(n, start + k)
            for u in range(start, end - 1):
                add(u, u + 1)
            if end - start >= 3:
                add(end - 1, start)
            if start > 0:
                add(start - 1, start)
    elif regime == "high_deg_12v":
        m = min(n * (n - 1) // 2, n * 12)
        for i in range(n - 1):
            add(i, i + 1)
        for _ in range(m):
            add(rng.randrange(n), rng.randrange(n))
    else:
        raise ValueError(regime)
    return [sorted(s) for s in adj_sets]


def time_cpu_ms(fn: Callable[[], object], min_loops: int = 3, trials: int = 5) -> Dict[str, float]:
    for _ in range(2):
        fn()
    samples: List[float] = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for _ in range(trials):
            t0 = time.process_time()
            for _ in range(min_loops):
                fn()
            dt = (time.process_time() - t0) * 1000.0 / min_loops
            samples.append(dt)
    finally:
        if gc_was:
            gc.enable()
    samples.sort()
    med = statistics.median(samples)
    q1 = samples[len(samples) // 4]
    q3 = samples[(3 * len(samples)) // 4]
    return {"median_ms": med, "iqr_ms": q3 - q1}


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(root, "data")
    assets_dir = os.path.join(root, "assets")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    regimes = ["sparse_er", "ring_chain", "high_deg_12v"]
    sizes = [100, 250, 500, 1000, 2000]
    rows = []

    for r_idx, regime in enumerate(regimes):
        for n in sizes:
            adj = make_graph(n, regime, seed=4703 + r_idx * 100 + n)
            edge_cnt = sum(len(x) for x in adj) // 2
            aps_r, br_r = tarjan_recursive(n, adj)
            aps_i, br_i = tarjan_iterative(n, adj)
            br_s = schmidt_chain_bridges(n, adj)
            assert aps_r == aps_i and br_r == br_i == br_s

            algos = [
                ("Tarjan Rec (AP+Br)", lambda n=n, a=adj: tarjan_recursive(n, a)),
                ("Tarjan Iter (AP+Br)", lambda n=n, a=adj: tarjan_iterative(n, a)),
                ("Schmidt Chains (Br)", lambda n=n, a=adj: schmidt_chain_bridges(n, a)),
            ]
            if n <= 250 and edge_cnt <= 2500:
                assert naive_edge_removal_bridges(n, adj) == br_r
                algos.append(("Naive BFS (Br, capped)", lambda n=n, a=adj: naive_edge_removal_bridges(n, a)))

            loops = 5 if n <= 500 else 3
            for name, fn in algos:
                st = time_cpu_ms(fn, min_loops=loops, trials=5)
                rows.append({
                    "regime": regime,
                    "n": n,
                    "edges": edge_cnt,
                    "bridges": len(br_r),
                    "articulation_points": len(aps_r),
                    "algorithm": name,
                    "median_ms": round(st["median_ms"], 4),
                    "iqr_ms": round(st["iqr_ms"], 4),
                })

    with open(os.path.join(data_dir, "benchmark_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["regime", "n", "edges", "bridges", "articulation_points", "algorithm", "median_ms", "iqr_ms"],
        )
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(data_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P03", "rows": rows}, f, indent=2)

    colors = {
        "Tarjan Rec (AP+Br)": "#2563eb",
        "Tarjan Iter (AP+Br)": "#059669",
        "Schmidt Chains (Br)": "#ea580c",
        "Naive BFS (Br, capped)": "#dc2626",
    }
    markers = {"Tarjan Rec (AP+Br)": "o", "Tarjan Iter (AP+Br)": "D", "Schmidt Chains (Br)": "^", "Naive BFS (Br, capped)": "x"}
    titles = {
        "sparse_er": "Sparse Random Graph (E \u2248 2.2V)",
        "ring_chain": "Ring-of-Cycles Chain (High Bridges)",
        "high_deg_12v": "High-Degree Sparse Graph (E \u2248 12V)",
    }

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), sharey=True)
    for ax, regime in zip(axes, regimes):
        for algo in list(colors.keys()):
            sub = [r for r in rows if r["regime"] == regime and r["algorithm"] == algo]
            if not sub:
                continue
            ax.errorbar([r["n"] for r in sub], [r["median_ms"] for r in sub],
                        yerr=[r["iqr_ms"] * 0.5 for r in sub],
                        marker=markers[algo], color=colors[algo], linewidth=2, capsize=2.5, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xlabel("Vertices |V|")
        ax.set_title(titles[regime], fontsize=11, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, \u00b1IQR/2)")
    axes[2].legend(loc="lower right", fontsize=8.5)
    fig.suptitle("Graph Bridges & Articulation Points (V2): Tarjan vs Schmidt vs Naive (capped at |V|\u2264250, |E|\u22642500)",
                 fontsize=12.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P03 V2 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    main()
