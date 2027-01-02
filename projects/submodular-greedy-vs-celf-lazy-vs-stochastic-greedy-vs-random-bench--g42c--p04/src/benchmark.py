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
from submodular import (
    celf_lazy_greedy,
    make_facility_location_matrix,
    random_subset,
    standard_greedy,
    stochastic_greedy,
)

COLORS = {
    "Standard Greedy": "#CC79A7",
    "CELF Lazy Greedy": "#0072B2",
    "Stochastic (eps=0.05)": "#009E73",
    "Random Baseline": "#E69F00",
}
MARKERS = {
    "Standard Greedy": "D",
    "CELF Lazy Greedy": "o",
    "Stochastic (eps=0.05)": "^",
    "Random Baseline": "s",
}


def _time_fn(fn, min_batch_s=0.03, batches=7):
    for _ in range(2):
        res = fn()
    t0 = time.perf_counter()
    fn()
    dt = max(time.perf_counter() - t0, 1e-6)
    reps = max(1, min(80, int(min_batch_s / dt)))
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

    seeds = [3, 17, 29, 41, 59]
    records = []

    ns = [80, 160, 280, 420]
    for n in ns:
        for seed in seeds:
            S = make_facility_location_matrix(n, seed=seed + n)
            k = 15
            methods = [
                ("Standard Greedy", lambda M=S, kk=k: standard_greedy(M, kk)),
                ("CELF Lazy Greedy", lambda M=S, kk=k: celf_lazy_greedy(M, kk)),
                ("Stochastic (eps=0.05)", lambda M=S, kk=k, sd=seed: stochastic_greedy(M, kk, eps=0.05, seed=sd)),
                ("Random Baseline", lambda M=S, kk=k, sd=seed: random_subset(M, kk, seed=sd)),
            ]
            order = np.random.default_rng(seed + n * 19).permutation(len(methods))
            res_map = {}
            for idx in order:
                name, fn = methods[idx]
                ms, (_, val, evals) = _time_fn(fn)
                res_map[name] = val
                records.append({
                    "sweep": "n_scale", "n": n, "k": k, "seed": seed, "method": name,
                    "ms": round(ms, 4), "obj": round(float(val), 4), "evals": int(evals),
                })
            assert abs(res_map["Standard Greedy"] - res_map["CELF Lazy Greedy"]) < 1e-6

    ks = [5, 12, 24, 40]
    for k in ks:
        n = 240
        for seed in seeds:
            S = make_facility_location_matrix(n, seed=seed + 31)
            methods = [
                ("Standard Greedy", lambda M=S, kk=k: standard_greedy(M, kk)),
                ("CELF Lazy Greedy", lambda M=S, kk=k: celf_lazy_greedy(M, kk)),
                ("Stochastic (eps=0.05)", lambda M=S, kk=k, sd=seed: stochastic_greedy(M, kk, eps=0.05, seed=sd)),
                ("Random Baseline", lambda M=S, kk=k, sd=seed: random_subset(M, kk, seed=sd)),
            ]
            order = np.random.default_rng(seed + k * 23).permutation(len(methods))
            res_map = {}
            for idx in order:
                name, fn = methods[idx]
                ms, (_, val, evals) = _time_fn(fn)
                res_map[name] = val
                records.append({
                    "sweep": "k_scale", "n": n, "k": k, "seed": seed, "method": name,
                    "ms": round(ms, 4), "obj": round(float(val), 4), "evals": int(evals),
                })
            assert abs(res_map["Standard Greedy"] - res_map["CELF Lazy Greedy"]) < 1e-6

    greedy_ref = {(r["sweep"], r["n"], r["k"], r["seed"]): r["obj"] for r in records if r["method"] == "Standard Greedy"}
    for r in records:
        ref = greedy_ref[(r["sweep"], r["n"], r["k"], r["seed"])]
        r["quality_ratio"] = round(r["obj"] / max(ref, 1e-9), 5)

    (root / "data" / "benchmark_results.json").write_text(json.dumps({"records": records}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.5), dpi=180)
    names = ["Standard Greedy", "CELF Lazy Greedy", "Stochastic (eps=0.05)", "Random Baseline"]

    ax = axes[0, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for n in ns:
            vals = [r["ms"] for r in records if r["sweep"] == "n_scale" and r["n"] == n and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(ns, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("A. Runtime Scaling vs Ground Set Size (k = 15)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Ground Set Size (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.set_xticks(ns)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[0, 1]
    for name in names[:3]:
        meds, q25s, q75s = [], [], []
        for k in ks:
            vals = [r["evals"] for r in records if r["sweep"] == "k_scale" and r["k"] == k and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(ks, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("B. Marginal-Gain Oracle Calls vs Cardinality k (N = 240)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Cardinality Budget (k)")
    ax.set_ylabel("Oracle Evaluations (Log Scale)")
    ax.set_xticks(ks)
    ax.text(14, 590, "Stochastic ~ N*ln(1/eps) = 720", fontsize=8, color=COLORS["Stochastic (eps=0.05)"], fontweight="bold")
    ax.text(0.03, 0.92, "Note: Random Baseline = 1 eval (omitted)", transform=ax.transAxes, fontsize=8, color="#334155")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for k in ks:
            vals = [r["quality_ratio"] for r in records if r["sweep"] == "k_scale" and r["k"] == k and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ls = "--" if name == "CELF Lazy Greedy" else "-"
        mfc = "white" if name == "CELF Lazy Greedy" else COLORS[name]
        ax.errorbar(ks, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], mfc=mfc, ls=ls, lw=2.0, capsize=3)
    ax.set_title("C. Solution Quality Ratio vs Standard Greedy (N = 240)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Cardinality Budget (k)")
    ax.set_ylabel("Objective / Greedy Objective")
    ax.set_xticks(ks)
    ax.set_ylim(0.91, 1.006)
    ax.text(0.03, 0.12, "CELF & Greedy match identically (1.0000)", transform=ax.transAxes, fontsize=8, color="#334155")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Standard Greedy": (12, 10, "left"),
        "CELF Lazy Greedy": (-12, 14, "right"),
        "Stochastic (eps=0.05)": (-12, -18, "right"),
        "Random Baseline": (12, 10, "left"),
    }
    xs_all, ys_all = [], []
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "k_scale" and r["k"] == 24 and r["method"] == name]
        ys = [r["quality_ratio"] for r in records if r["sweep"] == "k_scale" and r["k"] == 24 and r["method"] == name]
        xs_all.extend(xs); ys_all.extend(ys)
        ax.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], alpha=0.45, s=42)
        xm, ym = float(np.median(xs)), float(np.median(ys))
        ax.scatter([xm], [ym], color=COLORS[name], marker=MARKERS[name], edgecolors="black", s=115, lw=1.2, zorder=5)
        dx, dy, ha = offsets[name]
        ax.annotate(name, (xm, ym), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.5, fontweight="bold",
                    color=COLORS[name], arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8))
    ax.set_xscale("log")
    ax.set_xlim(min(xs_all) * 0.25, max(xs_all) * 5.0)
    ax.set_ylim(min(ys_all) - 0.006, 1.006)
    ax.set_title("D. Quality-Latency Pareto (N=240, k=24)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Objective / Greedy Objective")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("Monotone Submodular Maximization (Facility Location): Median [Q25, Q75], 5 Seeds", fontsize=12.0, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(root / "assets" / "benchmark.png", dpi=180)
    plt.close(fig)
    print("P04 V2 benchmark complete:", len(records), "records")


if __name__ == "__main__":
    main()
