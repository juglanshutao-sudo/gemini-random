import gc
import json
import os
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
from mst_algorithms import make_connected_graph, mst_kruskal, mst_prim_heap, mst_boruvka, mst_prim_dense

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Kruskal (DSU)", "Prim (Binary Heap)", "Boruvka", "Prim (Dense O(V^2))"]
COLORS = {"Kruskal (DSU)": "#1f77b4", "Prim (Binary Heap)": "#ff7f0e", "Boruvka": "#2ca02c", "Prim (Dense O(V^2))": "#d62728"}
MARKERS = {"Kruskal (DSU)": "o", "Prim (Binary Heap)": "s", "Boruvka": "^", "Prim (Dense O(V^2))": "D"}


def _time_fn(fn, batches=3):
    gc.collect()
    gc.disable()
    try:
        fn()
        batch_times = []
        for _ in range(batches):
            t0 = time.perf_counter()
            out = fn()
            dt = time.perf_counter() - t0
            reps = max(1, min(12, int(0.015 / max(dt, 1e-6))))
            t1 = time.perf_counter()
            for _ in range(reps):
                out = fn()
            batch_times.append((time.perf_counter() - t1) * 1000.0 / reps)
        return out, float(np.median(batch_times))
    finally:
        gc.enable()


def run_benchmark():
    records = []
    n_seeds = 5
    rng_order = random.Random(40)
    # Sweep 1: Sparse graphs (E ≈ 3V) scaling V
    for n in [100, 250, 500, 800]:
        dens = min(0.9, (3.0 * n) / (n * (n - 1) / 2.0))
        for seed in range(n_seeds):
            edges, adj = make_connected_graph(n, density=dens, seed=100 + seed)
            runners = [
                ("Kruskal (DSU)", lambda: mst_kruskal(n, edges)),
                ("Prim (Binary Heap)", lambda: mst_prim_heap(n, adj)),
                ("Boruvka", lambda: mst_boruvka(n, edges)),
                ("Prim (Dense O(V^2))", lambda: mst_prim_dense(n, adj)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                w, ms = _time_fn(fn)
                records.append({"sweep": "sparse_v", "v": n, "e": len(edges), "density": dens, "seed": seed, "method": name, "mst_weight": w, "ms": ms})

    # Sweep 2: Density sweep at V=220
    n = 220
    for dens in [0.03, 0.15, 0.45, 0.85]:
        for seed in range(n_seeds):
            edges, adj = make_connected_graph(n, density=dens, seed=200 + seed)
            runners = [
                ("Kruskal (DSU)", lambda: mst_kruskal(n, edges)),
                ("Prim (Binary Heap)", lambda: mst_prim_heap(n, adj)),
                ("Boruvka", lambda: mst_boruvka(n, edges)),
                ("Prim (Dense O(V^2))", lambda: mst_prim_dense(n, adj)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                w, ms = _time_fn(fn)
                records.append({"sweep": "density", "v": n, "e": len(edges), "density": dens, "seed": seed, "method": name, "mst_weight": w, "ms": ms})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("Minimum Spanning Tree Scaling: Kruskal vs Prim-Heap vs Boruvka vs Prim-Dense (Median [Q25, Q75], 5 Seeds)",
                 fontsize=12.2, fontweight="bold", y=0.98)

    # Panel A: Sparse V scaling
    ax = axes[0, 0]
    vs = [100, 250, 500, 800]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for v in vs:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == v and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(vs, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.1", "0.2", "0.5", "1", "2", "5", "10"]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title("A. Sparse Graph Scaling (E ~ 3V)", fontweight="bold")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.2, loc="upper left")

    # Panel B: Density sweep at V=220
    ax = axes[0, 1]
    ds = [0.03, 0.15, 0.45, 0.85]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for d in ds:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == d and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ds, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("B. Edge Density Sweep (V = 220)", fontweight="bold")
    ax.set_xlabel("Graph Edge Density (E / E_max)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Sparse vs Dense Bar Chart (Median + IQR)
    ax = axes[1, 0]
    x = np.arange(len(METHODS))
    w = 0.35
    sp_m, sp_lo, sp_hi = [], [], []
    dn_m, dn_lo, dn_hi = [], [], []
    for m in METHODS:
        sm, sl, sh = _stats([r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == 800 and r["method"] == m])
        dm, dl, dh = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.85 and r["method"] == m])
        sp_m.append(sm); sp_lo.append(sl); sp_hi.append(sh)
        dn_m.append(dm); dn_lo.append(dl); dn_hi.append(dh)
    ax.bar(x - w/2, sp_m, w, yerr=[sp_lo, sp_hi], capsize=3, label="Sparse V=800", color="#4e79a7")
    ax.bar(x + w/2, dn_m, w, yerr=[dn_lo, dn_hi], capsize=3, label="Dense V=220 (0.85)", color="#e15759")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "5", "10"]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_xticks(x)
    ax.set_xticklabels(["Kruskal", "Prim-Heap", "Boruvka", "Prim-Dense"])
    ax.set_title("C. Sparse vs Dense Runtime Comparison (Median + IQR)", fontweight="bold")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.legend(fontsize=8.2)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    # Panel D: Sparse vs Dense Tradeoff Scatter
    ax = axes[1, 1]
    offsets = {
        "Kruskal (DSU)": (-14, -22, "right"),
        "Prim (Binary Heap)": (16, 20, "left"),
        "Boruvka": (-14, 18, "right"),
        "Prim (Dense O(V^2))": (-16, -20, "right"),
    }
    for m in METHODS:
        xs = [r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == 800 and r["method"] == m]
        ys = [r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.85 and r["method"] == m]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20]))
    ax.xaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "5", "10", "20"]))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 10, 20]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "2", "3", "5", "10", "20"]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.margins(x=0.32, y=0.30)
    ax.set_title("D. Sparse (V=800) vs Dense (V=220, d=0.85) Tradeoff", fontweight="bold")
    ax.set_xlabel("Sparse V=800 Runtime (ms, Log Scale)")
    ax.set_ylabel("Dense V=220 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
