import gc
import json
import os
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator
import numpy as np

from cliques import (
    bk_bitmask_chiba_order,
    bk_degeneracy_pivot,
    bk_naive,
    bk_tomita_pivot,
    make_clustered_graph,
    make_undirected_graph,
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
    seeds = [10, 20, 30, 40, 50]
    records = []

    # Sweep 1: Erdos-Renyi density sweep at V=36
    for dens in [0.15, 0.30, 0.45, 0.55]:
        for seed in seeds:
            adj = make_undirected_graph(36, dens, seed)
            methods = [
                ("BK Naive", lambda: bk_naive(adj)),
                ("BK Tomita Pivot", lambda: bk_tomita_pivot(adj)),
                ("BK Degeneracy", lambda: bk_degeneracy_pivot(adj)),
                ("BK Bitset-Degen", lambda: bk_bitmask_chiba_order(adj)),
            ]
            order = list(np.random.default_rng(seed + int(dens * 1000)).permutation(len(methods)))
            ref_c = None
            for idx in order:
                name, fn = methods[idx]
                ms, (cliques, calls) = _time_fn(fn)
                if ref_c is None:
                    ref_c = cliques
                else:
                    assert cliques == ref_c, f"Clique count mismatch in {name}"
                records.append({"sweep": "density", "n": 36, "density": dens, "seed": seed, "method": name, "ms": round(ms, 4), "cliques": cliques, "calls": calls})

    # Sweep 2: Sparse clustered graph scaling (V in [40, 70, 100, 130])
    for n in [40, 70, 100, 130]:
        for seed in seeds:
            adj = make_clustered_graph(n, k_clusters=max(4, n // 10), p_in=0.65, p_out=0.03, seed=seed + 77)
            methods = [
                ("BK Naive", lambda: bk_naive(adj)),
                ("BK Tomita Pivot", lambda: bk_tomita_pivot(adj)),
                ("BK Degeneracy", lambda: bk_degeneracy_pivot(adj)),
                ("BK Bitset-Degen", lambda: bk_bitmask_chiba_order(adj)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            ref_c = None
            for idx in order:
                name, fn = methods[idx]
                ms, (cliques, calls) = _time_fn(fn)
                if ref_c is None:
                    ref_c = cliques
                else:
                    assert cliques == ref_c, f"Clustered mismatch in {name}"
                records.append({"sweep": "clustered", "n": n, "density": 0.0, "seed": seed, "method": name, "ms": round(ms, 4), "cliques": cliques, "calls": calls})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {"BK Naive": "#d62728", "BK Tomita Pivot": "#ff7f0e", "BK Degeneracy": "#2ca02c", "BK Bitset-Degen": "#1f77b4"}
    markers = {"BK Naive": "D", "BK Tomita Pivot": "s", "BK Degeneracy": "^", "BK Bitset-Degen": "o"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Maximal Clique Enumeration: Bron-Kerbosch Variants (Median [Q25, Q75], 5 Seeds)", fontsize=12.5, fontweight="bold", y=0.98)

    # Panel A: Density sweep runtime
    ax = axes[0, 0]
    ds = [0.15, 0.30, 0.45, 0.55]
    for name in names:
        meds, lo, hi = [], [], []
        for d in ds:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "density" and r["density"] == d and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ds, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ds)
    ax.set_title("A. Erdos-Renyi Density Sweep (V = 36)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Edge Density (p)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Sparse clustered scaling
    ax = axes[0, 1]
    ns = [40, 70, 100, 130]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "clustered" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("B. Sparse Clustered Graph Scaling (p_in=0.65, p_out=0.03)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Vertices (V)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Recursive calls vs density
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for d in ds:
            med, q25, q75 = _stats([r["calls"] for r in records if r["sweep"] == "density" and r["density"] == d and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ds, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ds)
    ax.set_title("C. Search Tree Pruning: Recursive Calls (V = 36)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Edge Density (p)")
    ax.set_ylabel("Recursive Calls (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Dense vs Clustered tradeoff
    ax = axes[1, 1]
    offsets = {
        "BK Naive": (-14, -14, "right"),
        "BK Tomita Pivot": (12, 12, "left"),
        "BK Degeneracy": (-14, 14, "right"),
        "BK Bitset-Degen": (14, -14, "left"),
    }
    for name in names:
        dx = [r["ms"] for r in records if r["sweep"] == "density" and r["density"] == 0.55 and r["method"] == name]
        cy = [r["ms"] for r in records if r["sweep"] == "clustered" and r["n"] == 130 and r["method"] == name]
        ax.scatter(dx, cy, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(dx)), float(np.median(cy))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.35)
    ax.set_title("D. Dense (p=0.55) vs Clustered (V=130) Tradeoff", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Dense ER (V=36, p=0.55) Runtime (ms)")
    ax.set_ylabel("Clustered (V=130) Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
