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

from simplex_opt import (
    away_step_frank_wolfe,
    frank_wolfe,
    make_simplex_qp,
    pairwise_frank_wolfe,
    projected_gradient_descent,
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
    seeds = [101, 202, 303, 404, 505]
    records = []

    # Sweep 1: Condition number sensitivity at N=40
    for cond in [5.0, 25.0, 100.0, 400.0]:
        for seed in seeds:
            Q, c = make_simplex_qp(40, cond, seed)
            methods = [
                ("Frank-Wolfe", lambda: frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Away-Step FW", lambda: away_step_frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Pairwise FW", lambda: pairwise_frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Projected GD", lambda: projected_gradient_descent(Q, c, max_iter=500, tol=1e-7)),
            ]
            order = list(np.random.default_rng(seed + int(cond)).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, (x, obj, iters, gap) = _time_fn(fn)
                nnz = int(np.sum(x > 1e-6))
                records.append({"sweep": "cond", "n": 40, "cond": cond, "seed": seed, "method": name, "ms": round(ms, 4), "iters": iters, "gap": max(1e-12, float(gap)), "nnz": nnz})

    # Sweep 2: Dimension scaling at cond=50
    for n in [20, 40, 80, 140]:
        for seed in seeds:
            Q, c = make_simplex_qp(n, 50.0, seed + 19)
            methods = [
                ("Frank-Wolfe", lambda: frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Away-Step FW", lambda: away_step_frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Pairwise FW", lambda: pairwise_frank_wolfe(Q, c, max_iter=500, tol=1e-7)),
                ("Projected GD", lambda: projected_gradient_descent(Q, c, max_iter=500, tol=1e-7)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, (x, obj, iters, gap) = _time_fn(fn)
                nnz = int(np.sum(x > 1e-6))
                records.append({"sweep": "dim", "n": n, "cond": 50.0, "seed": seed, "method": name, "ms": round(ms, 4), "iters": iters, "gap": max(1e-12, float(gap)), "nnz": nnz})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {"Frank-Wolfe": "#1f77b4", "Away-Step FW": "#2ca02c", "Pairwise FW": "#ff7f0e", "Projected GD": "#d62728"}
    markers = {"Frank-Wolfe": "o", "Away-Step FW": "^", "Pairwise FW": "s", "Projected GD": "D"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Simplex-Constrained QP Optimization: FW vs Away-Step vs Pairwise vs PGD (Median [Q25, Q75], 5 Seeds)", fontsize=11.8, fontweight="bold", y=0.98)

    # Panel A: Duality gap vs Condition number
    ax = axes[0, 0]
    conds = [5.0, 25.0, 100.0, 400.0]
    for name in names:
        meds, lo, hi = [], [], []
        for cd in conds:
            med, q25, q75 = _stats([r["gap"] for r in records if r["sweep"] == "cond" and r["cond"] == cd and r["method"] == name])
            meds.append(med); lo.append(max(0.0, med - q25)); hi.append(max(0.0, q75 - med))
        ax.errorbar(conds, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("A. Final Duality Gap vs Condition Number (N=40)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Condition Number (kappa, Log Scale)")
    ax.set_ylabel("Duality Gap (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper left")

    # Panel B: Iterations vs Condition number
    ax = axes[0, 1]
    for name in names:
        meds, lo, hi = [], [], []
        for cd in conds:
            med, q25, q75 = _stats([r["iters"] for r in records if r["sweep"] == "cond" and r["cond"] == cd and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(conds, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_xscale("log")
    ax.set_title("B. Iterations to tol=1e-7 (Cap = 500)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Condition Number (kappa, Log Scale)")
    ax.set_ylabel("Iterations")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Runtime vs Dimension
    ax = axes[1, 0]
    ns = [20, 40, 80, 140]
    for name in names:
        meds, lo, hi = [], [], []
        for n in ns:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "dim" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(ns, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("C. Runtime Scaling vs Dimension (kappa=50)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Dimension (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Gap vs Runtime Pareto at N=40, cond=100
    ax = axes[1, 1]
    offsets = {
        "Frank-Wolfe": (-12, 14, "right"),
        "Away-Step FW": (12, -16, "left"),
        "Pairwise FW": (12, 14, "left"),
        "Projected GD": (-12, -16, "right"),
    }
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "cond" and r["cond"] == 100.0 and r["method"] == name]
        ys = [r["gap"] for r in records if r["sweep"] == "cond" and r["cond"] == 100.0 and r["method"] == name]
        ax.scatter(xs, ys, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.35)
    ax.set_title("D. Duality Gap vs Runtime Pareto (N=40, kappa=100)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Final Duality Gap (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P02 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
