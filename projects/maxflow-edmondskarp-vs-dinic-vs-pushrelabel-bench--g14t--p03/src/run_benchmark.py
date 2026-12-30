#!/usr/bin/env python3
"""Benchmark Edmonds-Karp, Dinic, and Push-Relabel across 3 flow network topologies."""

import json
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from maxflow_algos import cut_capacity, dinic, edmonds_karp, push_relabel


def gen_layered(n_layers: int, width: int, seed: int):
    rng = random.Random(seed)
    s = 0
    t = 1 + n_layers * width
    edges = []
    for j in range(width):
        edges.append((s, 1 + j, rng.randint(5, 30)))
        edges.append((1 + (n_layers - 1) * width + j, t, rng.randint(5, 30)))
    for l in range(n_layers - 1):
        for j in range(width):
            u = 1 + l * width + j
            for dj in (-1, 0, 1):
                nj = j + dj
                if 0 <= nj < width:
                    v = 1 + (l + 1) * width + nj
                    edges.append((u, v, rng.randint(2, 25)))
    return t + 1, edges, s, t


def gen_dense(n: int, seed: int):
    rng = random.Random(seed)
    edges = []
    for u in range(n):
        for v in range(n):
            if u != v and rng.random() < 0.45:
                edges.append((u, v, rng.randint(1, 50)))
    return n, edges, 0, n - 1


def gen_bipartite(side: int, seed: int):
    rng = random.Random(seed)
    s = 0
    t = 2 * side + 1
    edges = []
    for i in range(1, side + 1):
        edges.append((s, i, 1))
        edges.append((side + i, t, 1))
        for j in rng.sample(range(1, side + 1), min(6, side)):
            edges.append((i, side + j, 1))
    return t + 1, edges, s, t


def fit_slope(xs, ys):
    lx, ly = np.log(xs), np.log(ys)
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = np.sum((ly - pred) ** 2)
    ss_tot = np.sum((ly - np.mean(ly)) ** 2)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return round(float(slope), 3), round(float(r2), 4)


def run_all():
    seeds = list(range(6))
    algos = [("Edmonds-Karp", edmonds_karp), ("Dinic", dinic), ("Push-Relabel", push_relabel)]
    configs = {
        "layered_sparse": [(6, 6), (10, 8), (14, 10), (18, 12)],
        "dense_random": [30, 50, 75, 100],
        "bipartite_unit": [40, 80, 140, 220],
    }

    out = {"metadata": {"seeds": seeds, "shuffled_order": True}, "topologies": {}, "slopes": {}}

    for topo, sizes in configs.items():
        rows = []
        for sz in sizes:
            times = {name: [] for name, _ in algos}
            n_nodes, n_edges = 0, 0
            for seed in seeds:
                if topo == "layered_sparse":
                    n, edges, s, t = gen_layered(sz[0], sz[1], seed)
                elif topo == "dense_random":
                    n, edges, s, t = gen_dense(sz, seed)
                else:
                    n, edges, s, t = gen_bipartite(sz, seed)
                n_nodes, n_edges = n, len(edges)

                order = list(algos)
                random.Random(seed * 97 + n_nodes).shuffle(order)
                flows = []
                for name, fn in order:
                    t0 = time.perf_counter()
                    f, s_side = fn(n, edges, s, t)
                    ms = (time.perf_counter() - t0) * 1000.0
                    assert f == cut_capacity(edges, s_side), f"Max-flow != min-cut for {name}"
                    flows.append(f)
                    times[name].append(ms)
                assert len(set(flows)) == 1, f"Flow mismatch: {flows}"

            row = {"V": n_nodes, "E": n_edges}
            for name, _ in algos:
                row[name] = {
                    "median_ms": round(float(np.median(times[name])), 3),
                    "p25": round(float(np.percentile(times[name], 25)), 3),
                    "p75": round(float(np.percentile(times[name], 75)), 3),
                }
            rows.append(row)
        out["topologies"][topo] = rows
        out["slopes"][topo] = {}
        vs = [r["V"] for r in rows]
        for name, _ in algos:
            ys = [r[name]["median_ms"] for r in rows]
            a, r2 = fit_slope(vs, ys)
            out["slopes"][topo][name] = {"alpha": a, "r2": r2}

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "maxflow_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # 3-panel log-log plot
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {"Edmonds-Karp": "#e11d48", "Dinic": "#10b981", "Push-Relabel": "#0ea5e9"}
    markers = {"Edmonds-Karp": "o", "Dinic": "D", "Push-Relabel": "^"}
    titles = {
        "layered_sparse": "A. Layered Grid Network",
        "dense_random": "B. Dense Random Capacity (p=0.45)",
        "bipartite_unit": "C. Unit-Capacity Bipartite Matching",
    }

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    fig.subplots_adjust(top=0.80, bottom=0.16, left=0.06, right=0.98, wspace=0.28)

    for ax, topo in zip(axes, configs.keys()):
        rows = out["topologies"][topo]
        vs = [r["V"] for r in rows]
        for name, _ in algos:
            meds = [r[name]["median_ms"] for r in rows]
            p25 = [r[name]["p25"] for r in rows]
            p75 = [r[name]["p75"] for r in rows]
            al = out["slopes"][topo][name]["alpha"]
            ax.loglog(vs, meds, marker=markers[name], color=colors[name], linewidth=2.0, markersize=6, label=f"{name} (α={al:.2f})")
            ax.fill_between(vs, p25, p75, color=colors[name], alpha=0.15)
        ax.set_title(titles[topo], fontweight="bold", pad=10)
        ax.set_xlabel("Vertices |V| (log scale)")
        ax.set_ylabel("Median Time (ms, log scale)")
        ax.set_xticks(vs)
        ax.set_xticklabels([str(v) for v in vs])
        ax.minorticks_off()
        ax.grid(True, which="major", linestyle="--", alpha=0.35)
        ax.legend(loc="upper left", fontsize=8.3, frameon=True, framealpha=0.9)

    fig.suptitle("Exact Max-Flow / Min-Cut Scaling Across Network Topologies (6 Seeds, Median & IQR)", fontsize=11.5, fontweight="bold", y=0.95)
    fig.savefig(out_dir / "maxflow_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    run_all()
