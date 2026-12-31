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

from linkage import adjusted_rand_index, agglomerative_cluster, make_blobs, make_concentric_rings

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
    seeds = [11, 22, 33, 44, 55]
    methods = [("Single", "single"), ("Complete", "complete"), ("Average (UPGMA)", "average"), ("Ward", "ward")]
    records = []

    # Sweep 1: Moderately overlapping Gaussian blobs scaling (k=3)
    for n in [45, 75, 105, 135]:
        for seed in seeds:
            X, y = make_blobs(n, seed, std=1.15)
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            for idx in order:
                label, m = methods[idx]
                ms, pred = _time_fn(lambda: agglomerative_cluster(X, 3, method=m))
                ari = adjusted_rand_index(y, pred)
                records.append({"dataset": "blobs", "n": n, "seed": seed, "method": label, "ms": round(ms, 4), "ari": round(ari, 4)})

    # Sweep 2: Well-sampled concentric rings (k=2, N in [90, 120, 150])
    for n in [90, 120, 150]:
        for seed in seeds:
            X, y = make_concentric_rings(n, seed + 77, noise=0.14)
            order = list(np.random.default_rng(seed + n + 9).permutation(len(methods)))
            for idx in order:
                label, m = methods[idx]
                ms, pred = _time_fn(lambda: agglomerative_cluster(X, 2, method=m))
                ari = adjusted_rand_index(y, pred)
                records.append({"dataset": "rings", "n": n, "seed": seed, "method": label, "ms": round(ms, 4), "ari": round(ari, 4)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {"Single": "#1f77b4", "Complete": "#ff7f0e", "Average (UPGMA)": "#2ca02c", "Ward": "#d62728"}
    markers = {"Single": "o", "Complete": "s", "Average (UPGMA)": "^", "Ward": "D"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Agglomerative Clustering (Vectorized Lance-Williams): Median [Q25, Q75], 5 Seeds", fontsize=12.0, fontweight="bold", y=0.98)

    # Panel A: Blobs ARI
    ax = axes[0, 0]
    ns_b = [45, 75, 105, 135]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns_b:
            med, q25, q75 = _stats([r["ari"] for r in records if r["dataset"] == "blobs" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns_b, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_ylim(-0.05, 1.05)
    ax.set_xticks(ns_b)
    ax.set_title("A. Overlapping Gaussian Blobs Accuracy (std=1.15)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Adjusted Rand Index (ARI)")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8.0, loc="lower left")

    # Panel B: Concentric Rings ARI
    ax = axes[0, 1]
    ns_r = [90, 120, 150]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns_r:
            med, q25, q75 = _stats([r["ari"] for r in records if r["dataset"] == "rings" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns_r, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_ylim(-0.05, 1.08)
    ax.set_xticks(ns_r)
    ax.set_title("B. Concentric Rings Accuracy (Non-Convex Manifold)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Adjusted Rand Index (ARI)")
    ax.grid(True, alpha=0.25)

    # Panel C: Runtime Scaling with explicit log ticks
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns_b:
            med, q25, q75 = _stats([r["ms"] for r in records if r["dataset"] == "blobs" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns_b, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns_b)
    ax.yaxis.set_major_locator(FixedLocator([0.2, 0.5, 1, 2, 5]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.2", "0.5", "1", "2", "5"]))
    ax.set_title("C. Runtime Scaling vs Sample Size (Vectorized)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Samples (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Convex vs Non-Convex ARI Tradeoff (monotonically ordered labels, zero clipping)
    ax = axes[1, 1]
    medians = {}
    for name in names:
        bx = [r["ari"] for r in records if r["dataset"] == "blobs" and r["n"] == 135 and r["method"] == name]
        ry = [r["ari"] for r in records if r["dataset"] == "rings" and r["n"] == 150 and r["method"] == name]
        ax.scatter(bx, ry, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(bx)), float(np.median(ry))
        medians[name] = (mx, my)
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)

    # Sort non-Single methods by y descending so stacked annotations never cross
    non_single = sorted([n for n in names if n != "Single"], key=lambda k: medians[k][1], reverse=True)
    y_slots = [0.46, 0.28, 0.10]
    for name, ty in zip(non_single, y_slots):
        mx, my = medians[name]
        ax.annotate(name, (mx, my), xytext=(0.42, ty), textcoords="data", ha="right", va="center", fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.9, alpha=0.75))
    sx, sy = medians["Single"]
    ax.annotate("Single", (sx, sy), xytext=(min(sx + 0.14, 0.85), max(sy - 0.10, 0.80)), textcoords="data", ha="left", va="center", fontsize=8.2, fontweight="bold", color=colors["Single"], arrowprops=dict(arrowstyle="-", color=colors["Single"], lw=0.9, alpha=0.75))

    ax.set_xlim(-0.08, 1.08)
    ax.set_ylim(-0.08, 1.12)
    ax.set_title("D. Convex (Blobs N=135) vs Non-Convex (Rings N=150) ARI", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Blobs N=135 ARI")
    ax.set_ylabel("Rings N=150 ARI")
    ax.grid(True, alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P04 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
