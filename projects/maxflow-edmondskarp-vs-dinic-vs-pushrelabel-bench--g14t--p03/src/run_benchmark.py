#!/usr/bin/env python3
"""Benchmark Edmonds-Karp, iterative Dinic, and Push-Relabel across 3 topologies (V2)."""

import json
import os
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import linregress

from maxflow_algos import build_adj, cut_capacity, dinic_adj, edmonds_karp_adj, push_relabel_adj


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


def fit_slope_se(xs, ys):
    lx, ly = np.log(xs), np.log(ys)
    reg = linregress(lx, ly)
    return round(float(reg.slope), 3), round(float(reg.stderr), 3), round(float(reg.rvalue ** 2), 4)


def run_all():
    seeds = list(range(6))
    repeats = 3
    algos = [("Edmonds-Karp", edmonds_karp_adj), ("Dinic", dinic_adj), ("Push-Relabel", push_relabel_adj)]
    configs = {
        "layered_sparse": [(6, 6), (10, 8), (14, 10), (18, 12)],
        "dense_random": [30, 50, 75, 100],
        "bipartite_unit": [40, 80, 140, 220],
    }

    out = {
        "metadata": {
            "seeds": seeds,
            "repeats_per_seed": repeats,
            "shuffled_order": True,
            "timed_scope": "solve_only_excluding_graph_build",
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "topologies": {},
        "slopes": {},
    }

    # Warm-up
    nw, ew, sw, tw = gen_dense(30, 99)
    for _, fn in algos:
        fn(nw, build_adj(nw, ew), sw, tw)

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
                    rep_ms = []
                    f_val = None
                    for _ in range(repeats):
                        adj = build_adj(n, edges)
                        t0 = time.perf_counter()
                        f_val, s_side = fn(n, adj, s, t)
                        rep_ms.append((time.perf_counter() - t0) * 1000.0)
                        assert f_val == cut_capacity(edges, s_side), f"Max-flow != min-cut for {name}"
                    flows.append(f_val)
                    times[name].append(float(np.median(rep_ms)))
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
            a, se, r2 = fit_slope_se(vs, ys)
            out["slopes"][topo][name] = {"alpha": a, "se": se, "r2": r2}

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "maxflow_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # 3-panel log-log plot (V2: denser y-ticks, α±SE & R², hollow/filled marker distinction)
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {"Edmonds-Karp": "#e11d48", "Dinic": "#10b981", "Push-Relabel": "#0ea5e9"}
    markers = {"Edmonds-Karp": "o", "Dinic": "D", "Push-Relabel": "^"}
    titles = {
        "layered_sparse": "A. Layered Grid Network",
        "dense_random": "B. Dense Random Capacity (p=0.45)",
        "bipartite_unit": "C. Unit-Capacity Bipartite Matching",
    }
    ytick_candidates = [0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0]

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.0), dpi=160)
    fig.subplots_adjust(top=0.80, bottom=0.17, left=0.06, right=0.98, wspace=0.27)

    for ax, topo in zip(axes, configs.keys()):
        rows = out["topologies"][topo]
        vs = [r["V"] for r in rows]
        ymin_v, ymax_v = 1e9, 0.0
        for name, _ in algos:
            meds = [r[name]["median_ms"] for r in rows]
            p25 = [r[name]["p25"] for r in rows]
            p75 = [r[name]["p75"] for r in rows]
            ymin_v = min(ymin_v, min(p25))
            ymax_v = max(ymax_v, max(p75))
            sl = out["slopes"][topo][name]
            mfc = "white" if name == "Push-Relabel" else colors[name]
            ax.loglog(
                vs, meds, marker=markers[name], color=colors[name], markerfacecolor=mfc,
                markeredgewidth=1.5, linewidth=2.0, markersize=6.2,
                label=f"{name} (α={sl['alpha']:.2f}±{sl['se']:.2f}, R²={sl['r2']:.2f})",
            )
            ax.fill_between(vs, p25, p75, color=colors[name], alpha=0.14)
        ax.set_title(titles[topo], fontweight="bold", pad=10)
        ax.set_xlabel("Vertices |V| (log scale)")
        ax.set_ylabel("Solve Time (ms, log scale)")
        ax.set_xticks(vs)
        ax.set_xticklabels([str(v) for v in vs])
        yticks = [yt for yt in ytick_candidates if ymin_v * 0.6 <= yt <= ymax_v * 1.8]
        if yticks:
            ax.set_yticks(yticks)
            ax.set_yticklabels([f"{yt:g}" for yt in yticks])
        ax.minorticks_off()
        ax.grid(True, which="major", linestyle="--", alpha=0.32)
        ax.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.92)

    fig.suptitle("Exact Max-Flow / Min-Cut Scaling (Solve-Only Time, 6 Seeds × 3 Repeats, Median & IQR)", fontsize=11.2, fontweight="bold", y=0.95)
    fig.savefig(out_dir / "maxflow_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 V2 benchmark complete.")


if __name__ == "__main__":
    run_all()
