import gc
import json
import os
import time
from pathlib import Path

# Single-threaded BLAS enforcement BEFORE importing numpy/matplotlib
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator
import numpy as np

from apsp import (
    floyd_warshall,
    floyd_warshall_py,
    johnson_apsp,
    make_directed_graph,
    repeated_bellman_ford,
    repeated_dijkstra,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def _time_fn(fn, min_batch_s: float = 0.012, batches: int = 5):
    fn()
    fn()
    t0 = time.perf_counter()
    res = fn()
    dt = max(time.perf_counter() - t0, 1e-6)
    reps = max(1, min(100, int(min_batch_s / dt) + 1))
    samples = []
    for _ in range(batches):
        gc.disable()
        s = time.perf_counter()
        for _ in range(reps):
            res = fn()
        e = time.perf_counter()
        gc.enable()
        samples.append((e - s) * 1000.0 / reps)
    return float(np.median(samples)), res


def _stats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return float(med), float(q25), float(q75)


def run_benchmark():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    seeds = [100, 200, 300, 400, 500]
    records = []

    # Same-tier pure-Python APSP algorithms for fair asymptotic scaling
    # Plus negative-edge-capable comparison in Panel C
    # Sweep 1: Sparse graph scaling (E ~ 3V)
    for n in [25, 45, 70, 95]:
        density = min(0.95, 3.0 / max(1, n - 1))
        for seed in seeds:
            edges, adj = make_directed_graph(n, density, seed, allow_negative=False)
            methods = [
                ("Floyd-Warshall (Py)", lambda: floyd_warshall_py(n, edges)),
                ("Johnson (BF+Heap)", lambda: johnson_apsp(n, edges)),
                ("Repeated Dijkstra", lambda: repeated_dijkstra(n, adj, check_negative=False)),
                ("Repeated Bellman-Ford", lambda: repeated_bellman_ford(n, edges)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            ref_D = None
            for idx in order:
                name, fn = methods[idx]
                ms, D = _time_fn(fn)
                if ref_D is None:
                    ref_D = D
                else:
                    assert np.allclose(D, ref_D, atol=1e-9), f"Mismatch in {name} at V={n}, seed={seed}"
                finite_sum = float(np.sum(D[np.isfinite(D)]))
                records.append({"sweep": "sparse", "n": n, "density": round(density, 4), "edges": len(edges), "seed": seed, "method": name, "ms": round(ms, 4), "checksum": round(finite_sum, 4)})

    # Sweep 2: Density sweep at V=60 (non-negative)
    n_fixed = 60
    for dens in [0.06, 0.20, 0.50, 0.85]:
        for seed in seeds:
            edges, adj = make_directed_graph(n_fixed, dens, seed + 17, allow_negative=False)
            methods = [
                ("Floyd-Warshall (Py)", lambda: floyd_warshall_py(n_fixed, edges)),
                ("Johnson (BF+Heap)", lambda: johnson_apsp(n_fixed, edges)),
                ("Repeated Dijkstra", lambda: repeated_dijkstra(n_fixed, adj, check_negative=False)),
                ("Repeated Bellman-Ford", lambda: repeated_bellman_ford(n_fixed, edges)),
            ]
            order = list(np.random.default_rng(seed + int(dens * 1000)).permutation(len(methods)))
            ref_D = None
            for idx in order:
                name, fn = methods[idx]
                ms, D = _time_fn(fn)
                if ref_D is None:
                    ref_D = D
                else:
                    assert np.allclose(D, ref_D, atol=1e-9), f"Mismatch in {name} at d={dens}, seed={seed}"
                finite_sum = float(np.sum(D[np.isfinite(D)]))
                records.append({"sweep": "density", "n": n_fixed, "density": dens, "edges": len(edges), "seed": seed, "method": name, "ms": round(ms, 4), "checksum": round(finite_sum, 4)})

    # Sweep 3: Negative-weight graphs (no cycles) at V=60, sparse (d=0.06)
    for seed in seeds:
        edges, adj = make_directed_graph(n_fixed, 0.06, seed + 99, allow_negative=True)
        methods = [
            ("Floyd-Warshall (Py)", lambda: floyd_warshall_py(n_fixed, edges)),
            ("Johnson (BF+Heap)", lambda: johnson_apsp(n_fixed, edges)),
            ("Repeated Bellman-Ford", lambda: repeated_bellman_ford(n_fixed, edges)),
        ]
        order = list(np.random.default_rng(seed + 555).permutation(len(methods)))
        ref_D = None
        for idx in order:
            name, fn = methods[idx]
            ms, D = _time_fn(fn)
            if ref_D is None:
                ref_D = D
            else:
                assert np.allclose(D, ref_D, atol=1e-9), f"Negative-edge mismatch in {name}"
            finite_sum = float(np.sum(D[np.isfinite(D)]))
            records.append({"sweep": "neg_sparse", "n": n_fixed, "density": 0.06, "edges": len(edges), "seed": seed, "method": name, "ms": round(ms, 4), "checksum": round(finite_sum, 4)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    # Plot 4-panel chart
    colors = {
        "Floyd-Warshall (Py)": "#1f77b4",
        "Johnson (BF+Heap)": "#ff7f0e",
        "Repeated Dijkstra": "#2ca02c",
        "Repeated Bellman-Ford": "#d62728",
    }
    markers = {
        "Floyd-Warshall (Py)": "o",
        "Johnson (BF+Heap)": "s",
        "Repeated Dijkstra": "^",
        "Repeated Bellman-Ford": "D",
    }
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("All-Pairs Shortest Paths (Same-Tier Pure Python): Median [Q25, Q75], 5 Seeds", fontsize=12.5, fontweight="bold", y=0.98)

    # Panel A: Sparse scaling
    ax = axes[0, 0]
    ns = [25, 45, 70, 95]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "sparse" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.yaxis.set_major_locator(FixedLocator([0.2, 0.5, 1, 2, 5, 10, 20, 40]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.2", "0.5", "1", "2", "5", "10", "20", "40"]))
    ax.set_title("A. Sparse Graph Scaling (E ~ 3V)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Density sweep
    ax = axes[0, 1]
    ds = [0.06, 0.20, 0.50, 0.85]
    for name in names:
        meds, lo, hi = [], [], []
        for d in ds:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == d and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ds, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ds)
    ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 40]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "2", "5", "10", "20", "40"]))
    ax.set_title("B. Edge Density Crossover (V = 60)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Edge Density (E / V(V-1))")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Regime comparison (Sparse V=95 vs Dense V=60 d=0.85 vs Negative-Edge Sparse V=60)
    ax = axes[1, 0]
    x = np.arange(len(names))
    w_bar = 0.26
    for idx_r, (label, sweep, filt_fn, col) in enumerate([
        ("Sparse V=95", "sparse", lambda r: r["n"] == 95, "#4c78a8"),
        ("Dense V=60 (d=0.85)", "density", lambda r: r["density"] == 0.85, "#e45756"),
        ("Neg-Edge V=60 (d=0.06)", "neg_sparse", lambda r: True, "#54a24b"),
    ]):
        meds, lo, hi = [], [], []
        for name in names:
            vals = [r["ms"] for r in records if r["sweep"] == sweep and r["method"] == name and filt_fn(r)]
            if vals:
                med, q25, q75 = _stats(vals)
            else:
                med, q25, q75 = np.nan, np.nan, np.nan
            meds.append(med); lo.append(med - q25 if np.isfinite(med) else 0.0); hi.append(q75 - med if np.isfinite(med) else 0.0)
        bars = ax.bar(x + (idx_r - 1) * w_bar, np.nan_to_num(meds, nan=0.0), w_bar, label=label, color=col)
        valid = [i for i, m in enumerate(meds) if np.isfinite(m)]
        ax.errorbar([x[i] + (idx_r - 1) * w_bar for i in valid], [meds[i] for i in valid], yerr=[[lo[i] for i in valid], [hi[i] for i in valid]], fmt="none", ecolor="black", capsize=2.5, lw=1.0)
        for i, m in enumerate(meds):
            if not np.isfinite(m):
                ax.text(x[i] + (idx_r - 1) * w_bar, 1.15, "N/A", ha="center", va="bottom", fontsize=7.5, color="#666666", fontweight="bold")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20, 40]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "2", "5", "10", "20", "40"]))
    ax.set_ylim(0.8, 65)
    ax.set_xticks(x)
    ax.set_xticklabels(["Floyd-W (Py)", "Johnson", "Dijkstra×V", "Bellman-F×V"], fontsize=8.5)
    ax.set_title("C. Sparse vs Dense vs Negative-Edge Regimes", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=7.6, loc="upper left")

    # Panel D: Sparse vs Dense tradeoff scatter
    ax = axes[1, 1]
    offsets = {
        "Floyd-Warshall (Py)": (-12, -16, "right"),
        "Johnson (BF+Heap)": (12, -14, "left"),
        "Repeated Dijkstra": (-12, 12, "right"),
        "Repeated Bellman-Ford": (-12, -16, "right"),
    }
    for name in names:
        sx = [r["ms"] for r in records if r["sweep"] == "sparse" and r["n"] == 95 and r["method"] == name]
        dy = [r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.85 and r["method"] == name]
        ax.scatter(sx, dy, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(sx)), float(np.median(dy))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1.5, 45)
    ax.set_ylim(2.5, 65)
    ax.xaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 40]))
    ax.xaxis.set_major_formatter(FixedFormatter(["2", "5", "10", "20", "40"]))
    ax.yaxis.set_major_locator(FixedLocator([3, 5, 10, 20, 40]))
    ax.yaxis.set_major_formatter(FixedFormatter(["3", "5", "10", "20", "40"]))
    ax.set_title("D. Sparse (V=95) vs Dense (V=60, d=0.85) Tradeoff", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Sparse V=95 Runtime (ms, Log Scale)")
    ax.set_ylabel("Dense V=60 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
