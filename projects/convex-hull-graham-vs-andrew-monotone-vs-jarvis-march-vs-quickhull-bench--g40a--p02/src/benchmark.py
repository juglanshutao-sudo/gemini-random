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
from convex_hulls import make_point_cloud, andrew_monotone, graham_scan, jarvis_march, quickhull

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Andrew Monotone", "Graham Scan", "Quickhull", "Jarvis March"]
COLORS = {"Andrew Monotone": "#1f77b4", "Graham Scan": "#ff7f0e", "Quickhull": "#2ca02c", "Jarvis March": "#d62728"}
MARKERS = {"Andrew Monotone": "o", "Graham Scan": "s", "Quickhull": "^", "Jarvis March": "D"}
LINESTYLES = {"Andrew Monotone": "--", "Graham Scan": "-", "Quickhull": "-", "Jarvis March": "-."}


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
            reps = max(1, min(16, int(0.015 / max(dt, 1e-6))))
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
    for n in [300, 800, 1500, 3000]:
        for seed in range(n_seeds):
            pts = make_point_cloud(n, dist="disk", seed=100 + seed)
            runners = [
                ("Andrew Monotone", lambda: andrew_monotone(pts)),
                ("Graham Scan", lambda: graham_scan(pts)),
                ("Quickhull", lambda: quickhull(pts)),
                ("Jarvis March", lambda: jarvis_march(pts)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                hull, ms = _time_fn(fn)
                records.append({"sweep": "disk", "n": n, "seed": seed, "method": name, "h_size": len(hull), "ms": ms})

    for n in [150, 350, 600, 900]:
        for seed in range(n_seeds):
            pts = make_point_cloud(n, dist="circle", seed=200 + seed)
            runners = [
                ("Andrew Monotone", lambda: andrew_monotone(pts)),
                ("Graham Scan", lambda: graham_scan(pts)),
                ("Quickhull", lambda: quickhull(pts)),
                ("Jarvis March", lambda: jarvis_march(pts)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                hull, ms = _time_fn(fn)
                records.append({"sweep": "circle", "n": n, "seed": seed, "method": name, "h_size": len(hull), "ms": ms})

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("2D Convex Hull Scaling: Andrew Monotone vs Graham Scan vs Quickhull vs Jarvis March (Median [Q25, Q75], 5 Seeds)",
                 fontsize=12.2, fontweight="bold", y=0.98)

    # Panel A: Uniform Disk
    ax = axes[0, 0]
    ns_d = [300, 800, 1500, 3000]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns_d:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "disk" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns_d, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m],
                    ls=LINESTYLES[m], capsize=3, lw=1.8, zorder=4 if m == "Andrew Monotone" else 3)
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([0.1, 0.2, 0.5, 1, 2, 5, 10, 20]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.1", "0.2", "0.5", "1", "2", "5", "10", "20"]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title("A. Uniform Disk (Small Hull h ~ N^(1/3))", fontweight="bold")
    ax.set_xlabel("Input Points (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.2, loc="upper left")

    # Panel B: Circle Boundary
    ax = axes[0, 1]
    ns_c = [150, 350, 600, 900]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns_c:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "circle" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns_c, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m],
                    ls=LINESTYLES[m], capsize=3, lw=1.8, zorder=4 if m == "Andrew Monotone" else 3)
    ax.set_yscale("log")
    ax.set_title("B. Circle Boundary (All Points on Hull, h = N)", fontweight="bold")
    ax.set_xlabel("Input Points (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Relative Speedup vs Andrew Monotone (Median)
    ax = axes[1, 0]
    x = np.arange(len(METHODS))
    w = 0.35
    base_d = float(np.median([r["ms"] for r in records if r["sweep"] == "disk" and r["n"] == 3000 and r["method"] == "Andrew Monotone"]))
    base_c = float(np.median([r["ms"] for r in records if r["sweep"] == "circle" and r["n"] == 900 and r["method"] == "Andrew Monotone"]))
    rd = [float(np.median([r["ms"] for r in records if r["sweep"] == "disk" and r["n"] == 3000 and r["method"] == m])) / base_d for m in METHODS]
    rc = [float(np.median([r["ms"] for r in records if r["sweep"] == "circle" and r["n"] == 900 and r["method"] == m])) / base_c for m in METHODS]
    b1 = ax.bar(x - w/2, rd, w, label="Disk N=3000", color="#4e79a7")
    b2 = ax.bar(x + w/2, rc, w, label="Circle N=900", color="#e15759")
    ax.axhline(1.0, ls="--", lw=0.9, color="0.45", zorder=0)
    ax.set_yscale("log")
    ax.set_ylim(0.5, 350)
    ax.bar_label(b1, fmt="%.1fx", fontsize=7.5, padding=2)
    ax.bar_label(b2, fmt="%.1fx", fontsize=7.5, padding=2)
    ax.set_xticks(x)
    ax.set_xticklabels(["Andrew", "Graham", "Quickhull", "Jarvis"])
    ax.set_title("C. Median Slowdown Ratio vs Andrew Monotone (Lower Better)", fontweight="bold")
    ax.set_ylabel("Relative Runtime (x, Log Scale)")
    ax.legend(fontsize=8.2)
    ax.grid(True, axis="y", which="both", alpha=0.25)

    # Panel D: Disk vs Circle Runtime Tradeoff
    ax = axes[1, 1]
    offsets = {
        "Andrew Monotone": (14, -18),
        "Graham Scan": (14, 14),
        "Quickhull": (14, 14),
        "Jarvis March": (-96, -18),
    }
    for m in METHODS:
        xd = [r["ms"] for r in records if r["sweep"] == "disk" and r["n"] == 3000 and r["method"] == m]
        yc = [r["ms"] for r in records if r["sweep"] == "circle" and r["n"] == 900 and r["method"] == m]
        ax.scatter(xd, yc, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xd)), float(np.median(yc))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m],
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_locator(FixedLocator([1, 2, 3, 5, 10, 20]))
    ax.xaxis.set_major_formatter(FixedFormatter(["1", "2", "3", "5", "10", "20"]))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.margins(x=0.30, y=0.28)
    ax.set_title("D. Disk (N=3000) vs Circle (N=900) Runtime Tradeoff", fontweight="bold")
    ax.set_xlabel("Disk N=3000 Runtime (ms, Log Scale)")
    ax.set_ylabel("Circle N=900 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
