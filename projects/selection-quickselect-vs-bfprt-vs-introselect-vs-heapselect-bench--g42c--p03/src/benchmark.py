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
import numpy as np

from selection import bfprt_select, heapselect, introselect, make_selection_array, quickselect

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
    records = []

    # Sweep 1: Median (k = N//2) scaling on random arrays
    for n in [1000, 3000, 8000, 16000]:
        k = n // 2
        for seed in seeds:
            arr = make_selection_array(n, "random", seed)
            expected = sorted(arr)[k]
            methods = [
                ("Quickselect (3-Way)", lambda: quickselect(arr, k)),
                ("BFPRT (Med-of-5)", lambda: bfprt_select(arr, k)),
                ("Introselect", lambda: introselect(arr, k)),
                ("Partial Heapselect", lambda: heapselect(arr, k)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, val = _time_fn(fn)
                assert val == expected, f"{name} wrong median at N={n}"
                records.append({"sweep": "median", "n": n, "k_ratio": 0.5, "seed": seed, "method": name, "ms": round(ms, 4)})

    # Sweep 2: Quantile k/N sweep at N=10000 (0.005, 0.05, 0.25, 0.50)
    n_q = 10000
    for kr in [0.005, 0.05, 0.25, 0.50]:
        k = int(n_q * kr)
        for seed in seeds:
            arr = make_selection_array(n_q, "random", seed + 71)
            expected = sorted(arr)[k]
            methods = [
                ("Quickselect (3-Way)", lambda: quickselect(arr, k)),
                ("BFPRT (Med-of-5)", lambda: bfprt_select(arr, k)),
                ("Introselect", lambda: introselect(arr, k)),
                ("Partial Heapselect", lambda: heapselect(arr, k)),
            ]
            order = list(np.random.default_rng(seed + k).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, val = _time_fn(fn)
                assert val == expected
                records.append({"sweep": "quantile", "n": n_q, "k_ratio": kr, "seed": seed, "method": name, "ms": round(ms, 4)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {"Quickselect (3-Way)": "#1f77b4", "BFPRT (Med-of-5)": "#d62728", "Introselect": "#2ca02c", "Partial Heapselect": "#ff7f0e"}
    markers = {"Quickselect (3-Way)": "o", "BFPRT (Med-of-5)": "D", "Introselect": "^", "Partial Heapselect": "s"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Order-Statistic k-th Selection: Quickselect vs BFPRT vs Introselect vs Heapselect (Median [Q25, Q75], 5 Seeds)", fontsize=11.5, fontweight="bold", y=0.98)

    # Panel A: Median scaling
    ax = axes[0, 0]
    ns = [1000, 3000, 8000, 16000]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "median" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("A. Median (k = N/2) Runtime Scaling", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Quantile sensitivity at N=10000
    ax = axes[0, 1]
    krs = [0.005, 0.05, 0.25, 0.50]
    for name in names:
        meds, lo, hi = [], [], []
        for kr in krs:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == kr and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(krs, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(krs)
    ax.set_title("B. Quantile Position Sensitivity (N = 10000)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Target Rank Ratio (k / N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Amortized ns/element at Median
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            vals = [r["ms"] * 1e6 / n for r in records if r["sweep"] == "median" and r["n"] == n and r["method"] == name]
            med, q25, q75 = _stats(vals)
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_xticks(ns)
    ax.set_title("C. Amortized Cost per Element (ns / item, Median)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Array Size (N)")
    ax.set_ylabel("Time per Element (ns)")
    ax.grid(True, alpha=0.25)

    # Panel D: Tail (k=0.5%) vs Median (k=50%) Tradeoff
    ax = axes[1, 1]
    offsets = {
        "Quickselect (3-Way)": (-12, -16, "right"),
        "BFPRT (Med-of-5)": (-12, 12, "right"),
        "Introselect": (12, 14, "left"),
        "Partial Heapselect": (12, -14, "left"),
    }
    for name in names:
        tx = [r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == 0.005 and r["method"] == name]
        my_list = [r["ms"] for r in records if r["sweep"] == "quantile" and r["k_ratio"] == 0.50 and r["method"] == name]
        ax.scatter(tx, my_list, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(tx)), float(np.median(my_list))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.35)
    ax.set_title("D. Extreme Tail (0.5%) vs Median (50%) Tradeoff (N=10000)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Tail k=50 Runtime (ms, Log Scale)")
    ax.set_ylabel("Median k=5000 Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P03 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
