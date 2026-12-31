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

from sorting import generate_array, heapsort, introsort, lsd_radix_sort, mergesort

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
    seeds = [101, 202, 303, 404, 505]
    records = []

    # Sweep 1: Random 30-bit integer scaling
    for n in [500, 1500, 4000, 8000]:
        for seed in seeds:
            arr = generate_array(n, "random", seed)
            expected = sorted(arr)
            methods = [
                ("Mergesort", lambda: mergesort(arr)),
                ("Heapsort", lambda: heapsort(arr)),
                ("Introsort (3-Way)", lambda: introsort(arr)),
                ("LSD Radix (256)", lambda: lsd_radix_sort(arr)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, out = _time_fn(fn)
                assert out == expected, f"{name} failed sorting at N={n}"
                records.append({"sweep": "scaling", "n": n, "dist": "random", "seed": seed, "method": name, "ms": round(ms, 4)})

    # Sweep 2: Distribution sensitivity at N=5000
    n_dist = 5000
    for dist in ["random", "nearly_sorted", "few_unique"]:
        for seed in seeds:
            arr = generate_array(n_dist, dist, seed + 33)
            expected = sorted(arr)
            methods = [
                ("Mergesort", lambda: mergesort(arr)),
                ("Heapsort", lambda: heapsort(arr)),
                ("Introsort (3-Way)", lambda: introsort(arr)),
                ("LSD Radix (256)", lambda: lsd_radix_sort(arr)),
            ]
            order = list(np.random.default_rng(seed + hash(dist) % 997).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, out = _time_fn(fn)
                assert out == expected, f"{name} failed on {dist}"
                records.append({"sweep": "dist", "n": n_dist, "dist": dist, "seed": seed, "method": name, "ms": round(ms, 4)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {
        "Mergesort": "#1f77b4",
        "Heapsort": "#ff7f0e",
        "Introsort (3-Way)": "#2ca02c",
        "LSD Radix (256)": "#d62728",
    }
    markers = {"Mergesort": "o", "Heapsort": "s", "Introsort (3-Way)": "^", "LSD Radix (256)": "D"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("In-Memory Sorting Scaling: Mergesort vs Heapsort vs Introsort vs LSD Radix Sort (Median [Q25, Q75], 5 Seeds)", fontsize=12.0, fontweight="bold", y=0.98)

    # Panel A
    ax = axes[0, 0]
    ns = [500, 1500, 4000, 8000]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "scaling" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.yaxis.set_major_locator(FixedLocator([0.2, 0.5, 1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.2", "0.5", "1", "2", "5", "10"]))
    ax.set_title("A. Uniform Random 30-Bit Integers Scaling", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Distribution sensitivity (legend placed cleanly at top without overlapping bars)
    ax = axes[0, 1]
    dists = ["random", "nearly_sorted", "few_unique"]
    dlabels = ["Random (30-bit)", "Nearly Sorted", "Few Unique (32)"]
    x = np.arange(len(dists))
    w_bar = 0.19
    for idx_m, name in enumerate(names):
        meds, lo, hi = [], [], []
        for dist in dists:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == dist and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.bar(x + (idx_m - 1.5) * w_bar, meds, w_bar, yerr=[lo, hi], capsize=2.5, color=colors[name], label=name)
    ax.set_yscale("log")
    ax.set_ylim(0.25, 28.0)
    ax.yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "5", "10", "20"]))
    ax.set_xticks(x)
    ax.set_xticklabels(dlabels)
    ax.set_title("B. Distribution Sensitivity at N = 5000 (Median + IQR)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, axis="y", which="both", alpha=0.25)
    ax.legend(fontsize=7.6, loc="upper right", ncol=2, framealpha=0.92)

    # Panel C: Amortized us/item
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            vals = [r["ms"] * 1000.0 / n for r in records if r["sweep"] == "scaling" and r["n"] == n and r["method"] == name]
            med, q25, q75 = _stats(vals)
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_xticks(ns)
    ax.set_title("C. Amortized Cost per Element (us / item, Random 30-Bit)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Time per Element (us)")
    ax.grid(True, alpha=0.25)

    # Panel D: Tradeoff scatter with non-overlapping labels & explicit ticks
    ax = axes[1, 1]
    offsets = {
        "Mergesort": (-14, 14, "right"),
        "Heapsort": (-12, 14, "right"),
        "Introsort (3-Way)": (12, 14, "left"),
        "LSD Radix (256)": (-12, -16, "right"),
    }
    for name in names:
        rx = [r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == "random" and r["method"] == name]
        fy = [r["ms"] for r in records if r["sweep"] == "dist" and r["dist"] == "few_unique" and r["method"] == name]
        ax.scatter(rx, fy, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(rx)), float(np.median(fy))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1.5, 18.0)
    ax.set_ylim(0.4, 12.0)
    ax.xaxis.set_major_locator(FixedLocator([2, 4, 8, 16]))
    ax.xaxis.set_major_formatter(FixedFormatter(["2", "4", "8", "16"]))
    ax.yaxis.set_major_locator(FixedLocator([0.3, 0.5, 1, 2, 4, 8]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.3", "0.5", "1", "2", "4", "8"]))
    ax.set_title("D. Random vs Few-Unique Runtime Tradeoff (N = 5000)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Random Runtime (ms, Log Scale)")
    ax.set_ylabel("Few-Unique Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P02 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
