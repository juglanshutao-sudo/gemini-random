"""Single-threaded benchmark for P03 Minimum Spanning Tree Engines."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from mst_algorithms import make_connected_graph, mst_kruskal, mst_prim_heap, mst_boruvka, mst_prim_dense

METHODS = [
    ("Kruskal (DSU)", "#1f77b4", "o"),
    ("Prim (Binary Heap)", "#ff7f0e", "s"),
    ("Boruvka", "#2ca02c", "^"),
    ("Prim (Dense O(V^2))", "#d62728", "D"),
]


def _run(name, n, edges, adj):
    def _call():
        if name.startswith("Kruskal"):
            return mst_kruskal(n, edges)
        if name == "Prim (Binary Heap)":
            return mst_prim_heap(n, adj)
        if name == "Boruvka":
            return mst_boruvka(n, edges)
        return mst_prim_dense(n, adj)

    w = _call()
    gc.collect(); gc.disable()
    try:
        t0 = time.perf_counter()
        w = _call()
        dt = time.perf_counter() - t0
        reps = max(2, min(15, int(0.006 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            w = _call()
        ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return w, ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []
    # Sweep 1: Edge density at V=220
    for dens in [0.03, 0.15, 0.45, 0.85]:
        for seed in seeds:
            n, edges, adj = make_connected_graph(220, density=dens, seed=100 + seed)
            for name, _, _ in METHODS:
                w, ms = _run(name, n, edges, adj)
                records.append({"sweep": "density", "param": dens, "seed": seed, "method": name, "mst_weight": w, "edges": len(edges), "time_ms": ms})
    # Sweep 2: Sparse graph size V (density = 6/V)
    for V in [100, 250, 500, 800]:
        for seed in seeds:
            n, edges, adj = make_connected_graph(V, density=min(0.5, 6.0 / V), seed=200 + seed)
            for name, _, _ in METHODS:
                w, ms = _run(name, n, edges, adj)
                records.append({"sweep": "sparse_v", "param": V, "seed": seed, "method": name, "mst_weight": w, "edges": len(edges), "time_ms": ms})

    out_dir = Path(__file__).resolve().parent.parent
    payload = {"meta": {"seeds": seeds, "threads": os.environ.get("OPENBLAS_NUM_THREADS", "1")}, "records": records}
    (out_dir / "data/benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(records, out_dir / "assets/benchmark.png")
    return payload


def _agg(records, sweep, method, metric):
    params = sorted({r["param"] for r in records if r["sweep"] == sweep})
    med, lo, hi = [], [], []
    for p in params:
        vals = [r[metric] for r in records if r["sweep"] == sweep and r["method"] == method and r["param"] == p]
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        med.append(q50); lo.append(q50 - q25); hi.append(q75 - q50)
    return params, np.array(med), np.array([lo, hi])


def plot_results(records, out_path: Path):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6), dpi=160)
    fig.suptitle("Minimum Spanning Tree: Kruskal DSU vs Prim Heap vs Boruvka vs Prim Dense (Median [Q25, Q75], 5 Seeds)", fontsize=10.8, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "density", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("A. Runtime vs Edge Density (V=220)")
    ax.set_xlabel("Edge Density"); ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both"); ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "sparse_v", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("B. Sparse Graph Scaling (avg degree ~ 6)")
    ax.set_xlabel("Vertices V"); ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1, 0]
    names = [m[0] for m in METHODS]
    sp = [np.median([r["time_ms"] for r in records if r["sweep"] == "sparse_v" and r["param"] == 800 and r["method"] == nm]) for nm in names]
    dn = [np.median([r["time_ms"] for r in records if r["sweep"] == "density" and r["param"] == 0.85 and r["method"] == nm]) for nm in names]
    x = np.arange(len(names))
    ax.bar(x - 0.18, sp, width=0.35, label="Sparse (V=800)", color="#1f77b4")
    ax.bar(x + 0.18, dn, width=0.35, label="Dense (V=220, d=0.85)", color="#ff7f0e")
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(names, rotation=12, fontsize=8)
    ax.set_title("C. Sparse vs Dense Regime Crossover")
    ax.set_ylabel("Runtime (ms, log scale)"); ax.grid(alpha=0.25, axis="y", which="both")
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1, 1]
    offsets = {"Kruskal (DSU)": (14, 16), "Prim (Binary Heap)": (14, -18), "Boruvka": (-76, 16), "Prim (Dense O(V^2))": (-118, -18)}
    for name, col, mk in METHODS:
        xs_v = [r["time_ms"] for r in records if r["sweep"] == "sparse_v" and r["param"] == 800 and r["method"] == name]
        ys_v = [r["time_ms"] for r in records if r["sweep"] == "density" and r["param"] == 0.85 and r["method"] == name]
        ax.scatter(xs_v, ys_v, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(xs_v)), float(np.median(ys_v))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.margins(x=0.28, y=0.25)
    ax.set_title("D. Sparse (V=800) vs Dense (V=220, d=0.85) Trade-off")
    ax.set_xlabel("Sparse Runtime ms (log)"); ax.set_ylabel("Dense Runtime ms (log)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160); plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
