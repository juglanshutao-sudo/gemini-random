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
from apsp import make_directed_graph, floyd_warshall, johnson_apsp, repeated_dijkstra, repeated_bellman_ford

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Floyd-Warshall (Vec)", "Johnson (BF+Heap)", "Repeated Dijkstra", "Repeated Bellman-Ford"]
COLORS = {
    "Floyd-Warshall (Vec)": "#1f77b4",
    "Johnson (BF+Heap)": "#ff7f0e",
    "Repeated Dijkstra": "#2ca02c",
    "Repeated Bellman-Ford": "#d62728",
}
MARKERS = {"Floyd-Warshall (Vec)": "o", "Johnson (BF+Heap)": "s", "Repeated Dijkstra": "^", "Repeated Bellman-Ford": "D"}


def _time_fn(fn, batches=3):
    gc.collect()
    gc.disable()
    try:
        fn()
        times = []
        for _ in range(batches):
            t0 = time.perf_counter()
            out = fn()
            dt = time.perf_counter() - t0
            reps = max(1, min(8, int(0.012 / max(dt, 1e-6))))
            t1 = time.perf_counter()
            for _ in range(reps):
                out = fn()
            times.append((time.perf_counter() - t1) * 1000.0 / reps)
        return out, float(np.median(times))
    finally:
        gc.enable()


def run_benchmark():
    records = []
    rng_order = random.Random(41)
    # Sweep 1: Sparse scaling (E ~ 3V)
    for n in [25, 50, 80, 120]:
        dens = min(0.8, 3.0 / max(1, n - 1))
        for seed in range(5):
            edges, adj = make_directed_graph(n, density=dens, seed=100 + seed, allow_negative=False)
            runners = [
                ("Floyd-Warshall (Vec)", lambda: floyd_warshall(n, edges)),
                ("Johnson (BF+Heap)", lambda: johnson_apsp(n, edges, adj)),
                ("Repeated Dijkstra", lambda: repeated_dijkstra(n, adj)),
                ("Repeated Bellman-Ford", lambda: repeated_bellman_ford(n, edges)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                D, ms = _time_fn(fn)
                records.append({"sweep": "sparse_v", "v": n, "e": len(edges), "density": dens, "seed": seed, "method": name, "checksum": float(np.sum(D)), "ms": ms})

    # Sweep 2: Density sweep at V=60
    n = 60
    for dens in [0.06, 0.20, 0.50, 0.85]:
        for seed in range(5):
            edges, adj = make_directed_graph(n, density=dens, seed=200 + seed, allow_negative=False)
            runners = [
                ("Floyd-Warshall (Vec)", lambda: floyd_warshall(n, edges)),
                ("Johnson (BF+Heap)", lambda: johnson_apsp(n, edges, adj)),
                ("Repeated Dijkstra", lambda: repeated_dijkstra(n, adj)),
                ("Repeated Bellman-Ford", lambda: repeated_bellman_ford(n, edges)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                D, ms = _time_fn(fn)
                records.append({"sweep": "density", "v": n, "e": len(edges), "density": dens, "seed": seed, "method": name, "checksum": float(np.sum(D)), "ms": ms})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("All-Pairs Shortest Paths: Floyd-Warshall vs Johnson vs Repeated Dijkstra vs Bellman-Ford (Median [Q25, Q75], 5 Seeds)",
                 fontsize=11.8, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    vs = [25, 50, 80, 120]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for v in vs:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == v and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(vs, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_xticks(vs)
    ax.set_title("A. Sparse Graph Scaling (E ~ 3V)", fontweight="bold")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    ax = axes[0, 1]
    ds = [0.06, 0.20, 0.50, 0.85]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for d in ds:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == d and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ds, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("B. Edge Density Sweep (V = 60)", fontweight="bold")
    ax.set_xlabel("Edge Density (E / V(V-1))")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    x = np.arange(len(METHODS))
    w = 0.35
    sp_m, sp_lo, sp_hi, dn_m, dn_lo, dn_hi = [], [], [], [], [], []
    for m in METHODS:
        sm, sl, sh = _stats([r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == 120 and r["method"] == m])
        dm, dl, dh = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.85 and r["method"] == m])
        sp_m.append(sm); sp_lo.append(sl); sp_hi.append(sh)
        dn_m.append(dm); dn_lo.append(dl); dn_hi.append(dh)
    ax.bar(x - w/2, sp_m, w, yerr=[sp_lo, sp_hi], capsize=3, label="Sparse V=120", color="#4e79a7")
    ax.bar(x + w/2, dn_m, w, yerr=[dn_lo, dn_hi], capsize=3, label="Dense V=60 (d=0.85)", color="#e15759")
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Floyd-W", "Johnson", "Dijkstra×V", "Bellman-F×V"])
    ax.set_title("C. Sparse vs Dense Runtime Comparison (Median + IQR)", fontweight="bold")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.legend(fontsize=8.2)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Floyd-Warshall (Vec)": (14, -18, "left"),
        "Johnson (BF+Heap)": (14, 16, "left"),
        "Repeated Dijkstra": (-14, -20, "right"),
        "Repeated Bellman-Ford": (-14, -20, "right"),
    }
    for m in METHODS:
        xs = [r["ms"] for r in records if r["sweep"] == "sparse_v" and r["v"] == 120 and r["method"] == m]
        ys = [r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.85 and r["method"] == m]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.2,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.30)
    ax.set_title("D. Sparse (V=120) vs Dense (V=60, d=0.85) Tradeoff", fontweight="bold")
    ax.set_xlabel("Sparse V=120 Runtime (ms, Log Scale)")
    ax.set_ylabel("Dense V=60 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
