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
from simplex_opt import (
    away_step_frank_wolfe,
    frank_wolfe,
    make_simplex_qp,
    pairwise_frank_wolfe,
    projected_gradient_descent,
)

COLORS = {
    "Frank-Wolfe": "#0072B2",
    "Away-Step FW": "#009E73",
    "Pairwise FW": "#E69F00",
    "Projected GD": "#CC79A7",
}
MARKERS = {
    "Frank-Wolfe": "o",
    "Away-Step FW": "^",
    "Pairwise FW": "s",
    "Projected GD": "D",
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

    max_iter = 1500
    tol = 1e-7
    seeds = [7, 19, 31, 43, 61]
    records = []

    conds = [5.0, 25.0, 100.0, 400.0]
    for cond in conds:
        for seed in seeds:
            Q, c = make_simplex_qp(40, cond=cond, seed=seed + int(cond))
            L = float(np.linalg.norm(Q, 2))
            methods = [
                ("Frank-Wolfe", lambda Q=Q, c=c: frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Away-Step FW", lambda Q=Q, c=c: away_step_frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Pairwise FW", lambda Q=Q, c=c: pairwise_frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Projected GD", lambda Q=Q, c=c, L=L: projected_gradient_descent(Q, c, max_iter=max_iter, tol=tol, L=L)),
            ]
            order = np.random.default_rng(seed + int(cond) * 7).permutation(len(methods))
            for idx in order:
                name, fn = methods[idx]
                ms, (_, obj, iters, gap) = _time_fn(fn)
                records.append({
                    "sweep": "cond",
                    "n": 40,
                    "cond": cond,
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "obj": round(float(obj), 6),
                    "iters": int(iters),
                    "gap": max(1e-12, float(gap)),
                })

    dims = [20, 40, 80, 140]
    for n in dims:
        for seed in seeds:
            Q, c = make_simplex_qp(n, cond=50.0, seed=seed + n)
            L = float(np.linalg.norm(Q, 2))
            methods = [
                ("Frank-Wolfe", lambda Q=Q, c=c: frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Away-Step FW", lambda Q=Q, c=c: away_step_frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Pairwise FW", lambda Q=Q, c=c: pairwise_frank_wolfe(Q, c, max_iter=max_iter, tol=tol)),
                ("Projected GD", lambda Q=Q, c=c, L=L: projected_gradient_descent(Q, c, max_iter=max_iter, tol=tol, L=L)),
            ]
            order = np.random.default_rng(seed + n * 17).permutation(len(methods))
            for idx in order:
                name, fn = methods[idx]
                ms, (_, obj, iters, gap) = _time_fn(fn)
                records.append({
                    "sweep": "dim",
                    "n": n,
                    "cond": 50.0,
                    "seed": seed,
                    "method": name,
                    "ms": round(ms, 4),
                    "obj": round(float(obj), 6),
                    "iters": int(iters),
                    "gap": max(1e-12, float(gap)),
                })

    (root / "data" / "benchmark_results.json").write_text(json.dumps({"records": records}, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.5), dpi=180)
    names = ["Frank-Wolfe", "Away-Step FW", "Pairwise FW", "Projected GD"]

    ax = axes[0, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for cond in conds:
            vals = [r["gap"] for r in records if r["sweep"] == "cond" and r["cond"] == cond and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(conds, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.axhline(tol, color="#475569", ls=":", lw=1.2)
    ax.text(conds[0] * 1.05, tol * 1.55, r"$\mathrm{tol}=10^{-7}$", fontsize=8, color="#475569")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title(r"A. Final Duality Gap vs Condition Number ($\kappa$, N=40)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Condition Number ($\kappa$, Log Scale)")
    ax.set_ylabel("Duality Gap (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[0, 1]
    for name in names:
        meds, q25s, q75s = [], [], []
        for cond in conds:
            vals = [r["iters"] for r in records if r["sweep"] == "cond" and r["cond"] == cond and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(conds, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.axhline(max_iter, color="#475569", ls="--", lw=1.0)
    ax.text(conds[0] * 1.05, max_iter * 0.94, f"Cap = {max_iter} (FW censored)", fontsize=8, color="#475569")
    ax.set_xscale("log")
    ax.set_title(f"B. Iterations to tol=1e-7 (Cap = {max_iter})", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Condition Number ($\kappa$, Log Scale)")
    ax.set_ylabel("Iterations")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    for name in names:
        meds, q25s, q75s = [], [], []
        for n in dims:
            vals = [r["ms"] for r in records if r["sweep"] == "dim" and r["n"] == n and r["method"] == name]
            m, lo, hi = _stats(vals)
            meds.append(m); q25s.append(m - lo); q75s.append(hi - m)
        ax.errorbar(dims, meds, yerr=[q25s, q75s], label=name, color=COLORS[name], marker=MARKERS[name], lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title(r"C. Runtime Scaling vs Dimension ($\kappa=50$, Precomputed $L$)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Dimension (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.set_xticks(dims)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Frank-Wolfe": (-14, -14, "right"),
        "Away-Step FW": (12, 16, "left"),
        "Pairwise FW": (-12, 16, "right"),
        "Projected GD": (12, -16, "left"),
    }
    xs_all, ys_all = [], []
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "cond" and r["cond"] == 100.0 and r["method"] == name]
        ys = [r["gap"] for r in records if r["sweep"] == "cond" and r["cond"] == 100.0 and r["method"] == name]
        xs_all.extend(xs); ys_all.extend(ys)
        ax.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], alpha=0.45, s=42)
        xm, ym = float(np.median(xs)), float(np.median(ys))
        ax.scatter([xm], [ym], color=COLORS[name], marker=MARKERS[name], edgecolors="black", s=115, lw=1.2, zorder=5)
        dx, dy, ha = offsets[name]
        ax.annotate(name, (xm, ym), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.5, fontweight="bold",
                    color=COLORS[name], arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8))
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(min(xs_all) * 0.45, max(xs_all) * 2.5)
    ax.set_ylim(min(ys_all) * 0.08, max(ys_all) * 20.0)
    ax.set_title(r"D. Duality Gap vs Runtime Pareto (N=40, $\kappa=100$)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Final Duality Gap (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.945), fontsize=9.5)
    fig.suptitle("Simplex-Constrained QP Optimization: FW vs Away-Step vs Pairwise vs PGD (Median [Q25, Q75], 5 Seeds)", fontsize=12.0, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(root / "assets" / "benchmark.png", dpi=180)
    plt.close(fig)
    print("P02 V2 benchmark complete:", len(records), "records")


if __name__ == "__main__":
    main()
