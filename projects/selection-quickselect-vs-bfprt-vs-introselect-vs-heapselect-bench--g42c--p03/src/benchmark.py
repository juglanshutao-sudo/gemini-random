import gc
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from selection import bfprt_select, heapselect, introselect, make_selection_array, quickselect

COLORS = {
    "Quickselect (3-Way)": "#0072B2",
    "BFPRT (Med-of-5)": "#CC79A7",
    "Introselect": "#009E73",
    "Pure-Py Heapselect": "#E69F00",
}
MARKERS = {
    "Quickselect (3-Way)": "o",
    "BFPRT (Med-of-5)": "D",
    "Introselect": "^",
    "Pure-Py Heapselect": "s",
}


def _time_fn(fn, min_batch_s=0.03, batches=7):
    for _ in range(2):
        res = fn()
    t0 = time.perf_counter()
    fn()
    dt = max(time.perf_counter() - t0, 1e-6)
    reps = max(1, min(120, int(min_batch_s / dt)))
    samples = []
    for _ in range(batches):
        gc.collect()
        was = gc.isenabled()
        gc.disable()
        try:
            s = time.perf_counter()
            for _ in range(reps):
                res = fn()
            e = time.perf_counter()
        finally:
            if was:
                gc.enable()
        samples.append(((e - s) / reps) * 1000.0)
    return float(np.median(samples)), res


def _stats(vals):
    arr = np.asarray(vals, dtype=np.float64)
    return float(np.median(arr)), float(np.percentile(arr, 25)), float(np.percentile(arr, 75))


def main():
    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)

    methods = [
        ("Quickselect (3-Way)", quickselect),
        ("BFPRT (Med-of-5)", bfprt_select),
        ("Introselect", introselect),
        ("Pure-Py Heapselect", heapselect),
    ]
    seeds = [101, 202, 303, 404, 505]
    records = []

    sizes = [1000, 3000, 8000, 16000]
    for n in sizes:
        for seed in seeds:
            arr = make_selection_array(n, "random", seed=seed + n)
            k = n // 2
            order = np.random.default_rng(seed + n * 11).permutation(len(methods))
            vals_chk = set()
            for idx in order:
                name, fn = methods[idx]
                ms, val = _time_fn(lambda f=fn, a=arr, kk=k: f(a, kk))
                vals_chk.add(val)
                records.append({
                    "sweep": "size_median",
                    "n": n,
                    "k": k,
                    "k_ratio": 0.5,
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "ns_per_item": round((ms * 1e6) / n, 2),
                })
            assert len(vals_chk) == 1

    ratios = [0.005, 0.05, 0.25, 0.50]
    for ratio in ratios:
        n = 10000
        k = int(n * ratio)
        for seed in seeds:
            arr = make_selection_array(n, "random", seed=seed + 71)
            order = np.random.default_rng(seed + int(ratio * 10000)).permutation(len(methods))
            vals_chk = set()
            for idx in order:
                name, fn = methods[idx]
                ms, val = _time_fn(lambda f=fn, a=arr, kk=k: f(a, kk))
                vals_chk.add(val)
                records.append({
                    "sweep": "quantile",
                    "n": n,
                    "k": k,
                    "k_ratio": ratio,
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "ns_per_item": round((ms * 1e6) / n, 2),
                })
            assert len(vals_chk) == 1

    (root / "data" / "benchmark_results.json").write_text(json.dumps({"records": records}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.5), dpi=180)
    names = [m[0] for m in methods]

    ax = axes[0, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for n in sizes:
            vals = [r["ms"] for r in records if r["sweep"] == "size_median" and r["n"] == n and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(sizes, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("A. Median (k = N/2) Runtime Scaling (Pure Python)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.set_xticks(sizes)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[0, 1]
    for name in names:
        meds, q25s, q75s = [], [], []
        for ratio in ratios:
            vals = [r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == ratio and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(ratios, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xticks(ratios)
    ax.set_xticklabels(["0.5%", "5%", "25%", "50%"])
    ax.set_title("B. Quantile Position Crossover (N = 10000, Log X)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Target Rank Ratio (k / N, Log Scale)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for n in sizes:
            vals = [r["ns_per_item"] for r in records if r["sweep"] == "size_median" and r["n"] == n and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(sizes, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_title("C. Amortized Cost per Element (ns / item, Median)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Time per Element (ns)")
    ax.set_xticks(sizes)
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Quickselect (3-Way)": (-14, -18, "right"),
        "BFPRT (Med-of-5)": (-14, 14, "right"),
        "Introselect": (14, -16, "left"),
        "Pure-Py Heapselect": (14, 12, "left"),
    }
    xs_all, ys_all = [], []
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == 0.005 and r["method"] == name]
        ys = [r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == 0.50 and r["method"] == name]
        xs_all.extend(xs); ys_all.extend(ys)
        ax.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], alpha=0.45, s=42)
        xm, ym = float(np.median(xs)), float(np.median(ys))
        ax.scatter([xm], [ym], color=COLORS[name], marker=MARKERS[name], edgecolors="black", s=115, lw=1.2, zorder=5)
        dx, dy, ha = offsets[name]
        ax.annotate(name, (xm, ym), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.5, fontweight="bold",
                    color=COLORS[name], arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(min(xs_all) * 0.45, max(xs_all) * 2.5)
    ax.set_ylim(min(ys_all) * 0.55, max(ys_all) * 1.9)
    ax.set_title("D. Extreme Tail (0.5%) vs Median (50%) Tradeoff (N=10000)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Tail k=50 Runtime (ms, Log Scale)")
    ax.set_ylabel("Median k=5000 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("Order-Statistic k-th Selection: Quickselect vs BFPRT vs Introselect vs Pure-Py Heapselect (Median [Q25, Q75], 5 Seeds)", fontsize=11.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(root / "assets" / "benchmark.png", dpi=180)
    plt.close(fig)
    print("P03 V2 benchmark complete:", len(records), "records")


if __name__ == "__main__":
    main()
