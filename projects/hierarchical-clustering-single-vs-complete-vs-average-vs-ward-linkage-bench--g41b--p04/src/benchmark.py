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
from linkage import make_dataset, agglomerative_cluster, adjusted_rand_index

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Single", "Complete", "Average (UPGMA)", "Ward"]
MAP_M = {"Single": "single", "Complete": "complete", "Average (UPGMA)": "average", "Ward": "ward"}
COLORS = {"Single": "#1f77b4", "Complete": "#ff7f0e", "Average (UPGMA)": "#2ca02c", "Ward": "#d62728"}
MARKERS = {"Single": "o", "Complete": "s", "Average (UPGMA)": "^", "Ward": "D"}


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
            reps = max(1, min(6, int(0.012 / max(dt, 1e-6))))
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
    # Sweep 1: Scaling N on 3 Gaussian blobs
    for n in [45, 75, 105, 135]:
        for seed in range(5):
            X, y = make_dataset(n=n, kind="blobs", seed=100 + seed)
            runners = [(m, lambda lk=MAP_M[m]: agglomerative_cluster(X, n_clusters=3, linkage=lk)) for m in METHODS]
            rng_order.shuffle(runners)
            for name, fn in runners:
                pred, ms = _time_fn(fn)
                records.append({"sweep": "blobs", "n": n, "seed": seed, "method": name, "ari": adjusted_rand_index(y, pred), "ms": ms})

    # Sweep 2: Concentric rings at N=100 (k=2)
    for n in [60, 90, 120]:
        for seed in range(5):
            X, y = make_dataset(n=n, kind="rings", seed=200 + seed)
            runners = [(m, lambda lk=MAP_M[m]: agglomerative_cluster(X, n_clusters=2, linkage=lk)) for m in METHODS]
            rng_order.shuffle(runners)
            for name, fn in runners:
                pred, ms = _time_fn(fn)
                records.append({"sweep": "rings", "n": n, "seed": seed, "method": name, "ari": adjusted_rand_index(y, pred), "ms": ms})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("Agglomerative Clustering: Single vs Complete vs Average vs Ward Linkage (Median [Q25, Q75], 5 Seeds)",
                 fontsize=12.0, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    ns_b = [45, 75, 105, 135]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns_b:
            med, l, h = _stats([r["ari"] for r in records if r["sweep"] == "blobs" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns_b, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_xticks(ns_b)
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("A. Gaussian Blobs Accuracy (ARI vs N)", fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Adjusted Rand Index (ARI)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.2, loc="lower left")

    ax = axes[0, 1]
    ns_r = [60, 90, 120]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns_r:
            med, l, h = _stats([r["ari"] for r in records if r["sweep"] == "rings" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns_r, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_xticks(ns_r)
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("B. Concentric Rings Accuracy (Non-Convex, ARI vs N)", fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Adjusted Rand Index (ARI)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns_b:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "blobs" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns_b, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_xticks(ns_b)
    ax.set_title("C. Runtime Scaling vs Sample Size (ms, Log Scale)", fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Single": (14, -18, "left"),
        "Complete": (-14, -20, "right"),
        "Average (UPGMA)": (-14, 16, "right"),
        "Ward": (-14, 18, "right"),
    }
    for m in METHODS:
        xb = [r["ari"] for r in records if r["sweep"] == "blobs" and r["n"] == 105 and r["method"] == m]
        yr = [r["ari"] for r in records if r["sweep"] == "rings" and r["n"] == 120 and r["method"] == m]
        ax.scatter(xb, yr, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xb)), float(np.median(yr))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xlim(-0.08, 1.12)
    ax.set_ylim(-0.10, 1.14)
    ax.set_title("D. Convex (Blobs) vs Non-Convex (Rings) ARI Tradeoff", fontweight="bold")
    ax.set_xlabel("Blobs N=105 ARI")
    ax.set_ylabel("Rings N=120 ARI")
    ax.grid(True, alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
