import gc
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cliques import (
    bk_bitmask_degeneracy_pivot,
    bk_degeneracy_pivot,
    bk_naive,
    bk_tomita_pivot,
    graph_edge_density,
    make_clustered_graph,
    make_erdos_renyi_graph,
)

# Okabe-Ito colorblind-safe palette
COLORS = {
    "BK Naive": "#CC79A7",
    "BK Tomita Pivot": "#E69F00",
    "BK Degeneracy": "#009E73",
    "BK Bitset-Degen": "#0072B2",
}
MARKERS = {
    "BK Naive": "D",
    "BK Tomita Pivot": "s",
    "BK Degeneracy": "^",
    "BK Bitset-Degen": "o",
}


def _time_fn(fn, min_batch_s=0.03, batches=7):
    for _ in range(2):
        res = fn()
    t0 = time.perf_counter()
    fn()
    dt = max(time.perf_counter() - t0, 1e-6)
    reps = max(1, min(120, int(min_batch_s / dt)))
    samples = []
    for _ in range(batches):
        gc.collect()
        was = gc.isenabled()
        gc.disable()
        try:
            s = time.perf_counter()
            for _ in range(reps):
                res = fn()
            e = time.perf_counter()
        finally:
            if was:
                gc.enable()
        samples.append(((e - s) / reps) * 1000.0)
    return float(np.median(samples)), res


def _stats(vals):
    arr = np.asarray(vals, dtype=np.float64)
    return float(np.median(arr)), float(np.percentile(arr, 25)), float(np.percentile(arr, 75))


def main():
    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)

    methods = [
        ("BK Naive", bk_naive),
        ("BK Tomita Pivot", bk_tomita_pivot),
        ("BK Degeneracy", bk_degeneracy_pivot),
        ("BK Bitset-Degen", bk_bitmask_degeneracy_pivot),
    ]
    seeds = [11, 23, 37, 53, 71]
    records = []

    densities = [0.15, 0.30, 0.45, 0.55]
    for dens in densities:
        for seed in seeds:
            adj = make_erdos_renyi_graph(36, dens, seed=seed + int(dens * 1000))
            actual_d = graph_edge_density(adj)
            order = np.random.default_rng(seed + int(dens * 997)).permutation(len(methods))
            counts = set()
            for idx in order:
                name, fn = methods[idx]
                ms, (n_cliques, calls) = _time_fn(lambda f=fn, g=adj: f(g))
                counts.add(n_cliques)
                records.append({
                    "sweep": "er_density",
                    "n": 36,
                    "density": dens,
                    "actual_density": round(actual_d, 4),
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "cliques": int(n_cliques),
                    "calls": int(calls),
                })
            assert len(counts) == 1

    sizes = [40, 70, 100, 130]
    for n in sizes:
        for seed in seeds:
            adj = make_clustered_graph(n, max(4, n // 10), p_in=0.65, p_out=0.03, seed=seed + n)
            actual_d = graph_edge_density(adj)
            order = np.random.default_rng(seed + n * 13).permutation(len(methods))
            counts = set()
            for idx in order:
                name, fn = methods[idx]
                ms, (n_cliques, calls) = _time_fn(lambda f=fn, g=adj: f(g))
                counts.add(n_cliques)
                records.append({
                    "sweep": "clustered",
                    "n": n,
                    "density": round(actual_d, 4),
                    "actual_density": round(actual_d, 4),
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "cliques": int(n_cliques),
                    "calls": int(calls),
                })
            assert len(counts) == 1

    (root / "data" / "benchmark_results.json").write_text(json.dumps({"records": records}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.5), dpi=180)
    names = [m[0] for m in methods]

    ax = axes[0, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for d in densities:
            vals = [r["ms"] for r in records if r["sweep"] == "er_density" and r["density"] == d and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(densities, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("A. Erdos-Renyi Density Sweep (V = 36)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Edge Density (p)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.set_xticks(densities)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[0, 1]
    for name in names:
        meds, q25s, q75s = [], [], []
        for n in sizes:
            vals = [r["ms"] for r in records if r["sweep"] == "clustered" and r["n"] == n and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(sizes, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("B. Sparse Clustered Graph Scaling (p_in=0.65, p_out=0.03)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.set_xticks(sizes)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for d in densities:
            vals = [r["calls"] for r in records if r["sweep"] == "er_density" and r["density"] == d and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ls = "--" if name == "BK Bitset-Degen" else "-"
        mfc = "white" if name == "BK Bitset-Degen" else COLORS[name]
        ax.errorbar(densities, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], mfc=mfc, ls=ls, lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("C. Search Tree Pruning: Recursive Calls (V = 36)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Edge Density (p)")
    ax.set_ylabel("Recursive Calls (Log Scale)")
    ax.set_xticks(densities)
    ax.text(0.03, 0.92, "Note: Degeneracy & Bitset-Degen share identical call tree", transform=ax.transAxes, fontsize=8, color="#334155")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "BK Naive": (10, -14, "left"),
        "BK Tomita Pivot": (-12, 12, "right"),
        "BK Degeneracy": (-10, 14, "right"),
        "BK Bitset-Degen": (12, -12, "left"),
    }
    xs_all, ys_all = [], []
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "er_density" and r["density"] == 0.55 and r["method"] == name]
        ys = [r["ms"] for r in records if r["sweep"] == "clustered" and r["n"] == 130 and r["method"] == name]
        xs_all.extend(xs); ys_all.extend(ys)
        ax.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], alpha=0.45, s=42)
        xm, ym = float(np.median(xs)), float(np.median(ys))
        ax.scatter([xm], [ym], color=COLORS[name], marker=MARKERS[name], edgecolors="black", s=115, lw=1.2, zorder=5)
        dx, dy, ha = offsets[name]
        ax.annotate(name, (xm, ym), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.5, fontweight="bold",
                    color=COLORS[name], arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(min(xs_all) * 0.45, max(xs_all) * 2.4)
    ax.set_ylim(min(ys_all) * 0.65, max(ys_all) * 1.75)
    ax.set_title("D. Dense (p=0.55) vs Clustered (V=130) Tradeoff", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Dense ER (V=36, p=0.55) Runtime (ms)")
    ax.set_ylabel("Clustered (V=130) Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("Maximal Clique Enumeration: Bron-Kerbosch Variants (Median [Q25, Q75], 5 Seeds)", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(root / "assets" / "benchmark.png", dpi=180)
    plt.close(fig)
    print("P01 V2 benchmark complete:", len(records), "records")


if __name__ == "__main__":
    main()
