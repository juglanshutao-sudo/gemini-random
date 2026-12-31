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
from sorting import make_array, mergesort, heapsort, introsort, lsd_radix_sort

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Mergesort", "Heapsort", "Introsort (3-Way)", "LSD Radix (256)"]
COLORS = {"Mergesort": "#1f77b4", "Heapsort": "#ff7f0e", "Introsort (3-Way)": "#2ca02c", "LSD Radix (256)": "#d62728"}
MARKERS = {"Mergesort": "o", "Heapsort": "s", "Introsort (3-Way)": "^", "LSD Radix (256)": "D"}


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
            reps = max(1, min(12, int(0.015 / max(dt, 1e-6))))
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
    # Sweep 1: Random scaling
    for n in [500, 1500, 4000, 8000]:
        for seed in range(5):
            arr = make_array(n, dist="random", seed=100 + seed)
            runners = [
                ("Mergesort", lambda: mergesort(arr)),
                ("Heapsort", lambda: heapsort(arr)),
                ("Introsort (3-Way)", lambda: introsort(arr)),
                ("LSD Radix (256)", lambda: lsd_radix_sort(arr)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                out, ms = _time_fn(fn)
                records.append({"sweep": "random", "n": n, "seed": seed, "method": name, "ms": ms})

    # Sweep 2: Distribution comparison at N=5000
    for dist in ["random", "nearly_sorted", "few_unique"]:
        for seed in range(5):
            arr = make_array(5000, dist=dist, seed=200 + seed)
            runners = [
                ("Mergesort", lambda: mergesort(arr)),
                ("Heapsort", lambda: heapsort(arr)),
                ("Introsort (3-Way)", lambda: introsort(arr)),
                ("LSD Radix (256)", lambda: lsd_radix_sort(arr)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                out, ms = _time_fn(fn)
                records.append({"sweep": "dist", "dist": dist, "n": 5000, "seed": seed, "method": name, "ms": ms})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("In-Memory Sorting Scaling: Mergesort vs Heapsort vs Introsort vs LSD Radix Sort (Median [Q25, Q75], 5 Seeds)",
                 fontsize=12.0, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    ns = [500, 1500, 4000, 8000]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "random" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("A. Uniform Random 20-Bit Integers Scaling", fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.2, loc="upper left")

    ax = axes[0, 1]
    dists = ["random", "nearly_sorted", "few_unique"]
    x = np.arange(len(dists))
    w = 0.18
    for idx, m in enumerate(METHODS):
        meds, lo, hi = [], [], []
        for d in dists:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == d and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.bar(x + (idx - 1.5) * w, meds, w, yerr=[lo, hi], capsize=2, label=m, color=COLORS[m])
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Random (2^20)", "Nearly Sorted", "Few Unique (32)"])
    ax.set_title("B. Distribution Sensitivity at N = 5000 (Median + IQR)", fontweight="bold")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.legend(fontsize=7.6)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    ax = axes[1, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            vals = [r["ms"] * 1000.0 / n for r in records if r["sweep"] == "random" and r["n"] == n and r["method"] == m]
            med, l, h = _stats(vals)
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_xticks(ns)
    ax.set_title("C. Amortized Cost per Element (us / item, Random)", fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Time per Element (us)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Mergesort": (-14, 16, "right"),
        "Heapsort": (-14, -20, "right"),
        "Introsort (3-Way)": (14, 16, "left"),
        "LSD Radix (256)": (14, -20, "left"),
    }
    for m in METHODS:
        xs = [r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == "random" and r["method"] == m]
        ys = [r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == "few_unique" and r["method"] == m]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.30)
    ax.set_title("D. Random vs Few-Unique Runtime Tradeoff (N = 5000)", fontweight="bold")
    ax.set_xlabel("Random Runtime (ms, Log Scale)")
    ax.set_ylabel("Few-Unique Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
