#!/usr/bin/env python3
"""Benchmark Iterative Tarjan, Kosaraju, and Gabow SCC across 3 directed graph topologies."""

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

from scc_algos import (
    build_directed_adj,
    canonical_partition,
    gabow_scc_adj,
    kosaraju_scc_adj,
    tarjan_scc_adj,
    verify_condensation_dag,
)


def gen_er_critical(n: int, seed: int):
    rng = random.Random(seed)
    m = int(n * 2.2)
    edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(m)]
    return n, edges


def gen_dag_of_cliques(n_cliques: int, clique_sz: int, seed: int):
    rng = random.Random(seed)
    n = n_cliques * clique_sz
    edges = []
    for c in range(n_cliques):
        base = c * clique_sz
        for i in range(clique_sz):
            edges.append((base + i, base + (i + 1) % clique_sz))
            for _ in range(2):
                edges.append((base + i, base + rng.randrange(clique_sz)))
        if c + 1 < n_cliques:
            for _ in range(clique_sz):
                u = base + rng.randrange(clique_sz)
                target_c = rng.randint(c + 1, min(n_cliques - 1, c + 3))
                v = target_c * clique_sz + rng.randrange(clique_sz)
                edges.append((u, v))
    return n, edges


def gen_long_cycle_chain(n: int, seed: int):
    rng = random.Random(seed)
    edges = [(i, (i + 1) % n) for i in range(n)]
    for i in range(0, n, 4):
        edges.append((i, (i + rng.randint(2, 15)) % n))
    return n, edges


def fit_slope_se(xs, ys):
    reg = linregress(np.log(xs), np.log(ys))
    return round(float(reg.slope), 3), round(float(reg.stderr), 3), round(float(reg.rvalue ** 2), 4)


def run_all():
    seeds = list(range(6))
    repeats = 3
    algos = [("Tarjan (Iter)", tarjan_scc_adj), ("Kosaraju (Iter)", kosaraju_scc_adj), ("Gabow Path-Based", gabow_scc_adj)]
    configs = {
        "er_critical": [400, 900, 1800, 3600],
        "dag_of_cliques": [(40, 10), (90, 10), (180, 10), (360, 10)],
        "long_cycle_chain": [600, 1200, 2400, 4800],
    }

    out = {
        "metadata": {"seeds": seeds, "repeats_per_seed": repeats, "timed_scope": "solve_only_excluding_graph_build", "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")},
        "topologies": {},
        "slopes": {},
    }

    # Warm-up
    nw, ew = gen_er_critical(300, 99)
    aw = build_directed_adj(nw, ew)
    for _, fn in algos:
        fn(nw, aw)

    for topo, sizes in configs.items():
        rows = []
        for sz in sizes:
            times = {name: [] for name, _ in algos}
            n_nodes, n_edges = 0, 0
            for seed in seeds:
                if topo == "er_critical":
                    n, edges = gen_er_critical(sz, seed)
                elif topo == "dag_of_cliques":
                    n, edges = gen_dag_of_cliques(sz[0], sz[1], seed)
                else:
                    n, edges = gen_long_cycle_chain(sz, seed)
                adj = build_directed_adj(n, edges)
                n_nodes, n_edges = n, len(edges)

                order = list(algos)
                random.Random(seed * 73 + n).shuffle(order)
                parts = []
                for name, fn in order:
                    rep_ms = []
                    sccs = None
                    for _ in range(repeats):
                        t0 = time.perf_counter()
                        sccs = fn(n, adj)
                        rep_ms.append((time.perf_counter() - t0) * 1000.0)
                    assert verify_condensation_dag(n, adj, sccs), f"Invalid SCC DAG for {name}"
                    parts.append(canonical_partition(sccs))
                    times[name].append(float(np.median(rep_ms)))
                assert parts[0] == parts[1] == parts[2], "SCC partition mismatch!"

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
    (out_dir / "scc_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {"Tarjan (Iter)": "#10b981", "Kosaraju (Iter)": "#e11d48", "Gabow Path-Based": "#0ea5e9"}
    markers = {"Tarjan (Iter)": "D", "Kosaraju (Iter)": "o", "Gabow Path-Based": "^"}
    titles = {
        "er_critical": "A. Sparse Directed ER (E = 2.2V)",
        "dag_of_cliques": "B. Condensation DAG of Cliques",
        "long_cycle_chain": "C. Deep Long-Cycle Chain",
    }
    ytick_candidates = [0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]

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
            mfc = "white" if name == "Gabow Path-Based" else colors[name]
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

    fig.suptitle("Iterative Strongly Connected Components Scaling (Solve-Only, 6 Seeds × 3 Repeats)", fontsize=11.2, fontweight="bold", y=0.95)
    fig.savefig(out_dir / "scc_benchmark.png", dpi=160)
    plt.close(fig)
    print("P03 benchmark complete.")


if __name__ == "__main__":
    run_all()
