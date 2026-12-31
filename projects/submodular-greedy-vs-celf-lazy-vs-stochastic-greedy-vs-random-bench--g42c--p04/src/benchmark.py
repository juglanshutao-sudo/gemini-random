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

from submodular import (
    celf_lazy_greedy,
    make_facility_location,
    random_subset,
    standard_greedy,
    stochastic_greedy,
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
    reps = max(1, min(60, int(min_batch_s / dt) + 1))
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

    # Sweep 1: Ground set size N scaling at k=15
    for n in [80, 160, 280, 420]:
        k = 15
        for seed in seeds:
            S = make_facility_location(n, dim=4, seed=seed)
            methods = [
                ("Standard Greedy", lambda: standard_greedy(S, k)),
                ("CELF Lazy Greedy", lambda: celf_lazy_greedy(S, k)),
                ("Stochastic (eps=0.05)", lambda: stochastic_greedy(S, k, eps=0.05, seed=seed)),
                ("Random Baseline", lambda: random_subset(S, k, seed=seed)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            res_map = {}
            for idx in order:
                name, fn = methods[idx]
                ms, (_, val, evals) = _time_fn(fn)
                res_map[name] = val
                records.append({"sweep": "n_scale", "n": n, "k": k, "seed": seed, "method": name, "ms": round(ms, 4), "val": round(val, 4), "evals": int(evals)})
            assert abs(res_map["Standard Greedy"] - res_map["CELF Lazy Greedy"]) < 1e-6

    # Sweep 2: Cardinality k sweep at N=240
    n_k = 240
    for k in [5, 12, 24, 40]:
        for seed in seeds:
            S = make_facility_location(n_k, dim=4, seed=seed + 31)
            methods = [
                ("Standard Greedy", lambda: standard_greedy(S, k)),
                ("CELF Lazy Greedy", lambda: celf_lazy_greedy(S, k)),
                ("Stochastic (eps=0.05)", lambda: stochastic_greedy(S, k, eps=0.05, seed=seed)),
                ("Random Baseline", lambda: random_subset(S, k, seed=seed)),
            ]
            order = list(np.random.default_rng(seed + k).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, (_, val, evals) = _time_fn(fn)
                records.append({"sweep": "k_scale", "n": n_k, "k": k, "seed": seed, "method": name, "ms": round(ms, 4), "val": round(val, 4), "evals": int(evals)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {"Standard Greedy": "#d62728", "CELF Lazy Greedy": "#1f77b4", "Stochastic (eps=0.05)": "#2ca02c", "Random Baseline": "#ff7f0e"}
    markers = {"Standard Greedy": "D", "CELF Lazy Greedy": "o", "Stochastic (eps=0.05)": "^", "Random Baseline": "s"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Monotone Submodular Maximization (Facility Location): Median [Q25, Q75], 5 Seeds", fontsize=12.0, fontweight="bold", y=0.98)

    # Panel A: Runtime vs N
    ax = axes[0, 0]
    ns = [80, 160, 280, 420]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "n_scale" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("A. Runtime Scaling vs Ground Set Size (k = 15)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Ground Set Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.8, loc="upper left")

    # Panel B: Oracle evaluations vs k at N=240
    ax = axes[0, 1]
    ks = [5, 12, 24, 40]
    for name in names[:3]:
        meds, lo, hi = [], [], []
        for k in ks:
            med, q25, q75 = _stats([r["evals"] for r in records if r["sweep"] == "k_scale" and r["k"] == k and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ks, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ks)
    ax.set_title("B. Marginal-Gain Oracle Calls vs Cardinality k (N = 240)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Cardinality Budget (k)")
    ax.set_ylabel("Oracle Evaluations (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Objective value ratio vs Standard Greedy at N=240
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for k in ks:
            ratios = []
            for s in seeds:
                ref = [r["val"] for r in records if r["sweep"] == "k_scale" and r["k"] == k and r["seed"] == s and r["method"] == "Standard Greedy"][0]
                v = [r["val"] for r in records if r["sweep"] == "k_scale" and r["k"] == k and r["seed"] == s and r["method"] == name][0]
                ratios.append(v / ref)
            med, q25, q75 = _stats(ratios)
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ks, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_xticks(ks)
    ax.set_ylim(0.84, 1.015)
    ax.set_title("C. Solution Quality Ratio vs Standard Greedy (N = 240)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Cardinality Budget (k)")
    ax.set_ylabel("Objective / Greedy Objective")
    ax.grid(True, alpha=0.25)

    # Panel D: Quality-Latency Pareto at N=240, k=24
    ax = axes[1, 1]
    offsets = {
        "Standard Greedy": (-12, -16, "right"),
        "CELF Lazy Greedy": (-12, 12, "right"),
        "Stochastic (eps=0.05)": (12, -16, "left"),
        "Random Baseline": (12, 12, "left"),
    }
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "k_scale" and r["k"] == 24 and r["method"] == name]
        ys = []
        for s in seeds:
            ref = [r["val"] for r in records if r["sweep"] == "k_scale" and r["k"] == 24 and r["seed"] == s and r["method"] == "Standard Greedy"][0]
            v = [r["val"] for r in records if r["sweep"] == "k_scale" and r["k"] == 24 and r["seed"] == s and r["method"] == name][0]
            ys.append(v / ref)
        ax.scatter(xs, ys, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.margins(x=0.35, y=0.2)
    ax.set_title("D. Quality-Latency Pareto (N=240, k=24)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Objective / Greedy Objective")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P04 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
