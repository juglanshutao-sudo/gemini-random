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
from eigen_solvers import (
    make_spd_matrix, power_iteration, shifted_inverse_iteration,
    rayleigh_quotient_iteration, qr_iteration_wilkinson,
)

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Power Iteration", "Inverse Iter (Shift)", "Rayleigh Quotient", "QR Iter (Wilkinson)"]
COLORS = {
    "Power Iteration": "#1f77b4",
    "Inverse Iter (Shift)": "#ff7f0e",
    "Rayleigh Quotient": "#2ca02c",
    "QR Iter (Wilkinson)": "#d62728",
}
MARKERS = {"Power Iteration": "o", "Inverse Iter (Shift)": "s", "Rayleigh Quotient": "^", "QR Iter (Wilkinson)": "D"}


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
            reps = max(1, min(15, int(0.012 / max(dt, 1e-6))))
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
    # Sweep 1: Spectral gap sweep at N=40
    for gap in [0.02, 0.05, 0.15, 0.35]:
        for seed in range(5):
            A, lam_true = make_spd_matrix(40, gap=gap, seed=100 + seed)
            runners = [
                ("Power Iteration", lambda: power_iteration(A, max_iter=500, tol=1e-9, seed=seed)),
                ("Inverse Iter (Shift)", lambda: shifted_inverse_iteration(A, shift=10.2, max_iter=150, tol=1e-9, seed=seed)),
                ("Rayleigh Quotient", lambda: rayleigh_quotient_iteration(A, max_iter=80, tol=1e-9, seed=seed)),
                ("QR Iter (Wilkinson)", lambda: qr_iteration_wilkinson(A, max_iter=200, tol=1e-9)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                res, ms = _time_fn(fn)
                lam = res[0]
                iters = res[-1]
                records.append({
                    "sweep": "gap", "n": 40, "gap": gap, "seed": seed, "method": name,
                    "err": max(1e-16, abs(lam - lam_true)), "iters": int(iters), "ms": ms,
                })

    # Sweep 2: Dimension scaling at gap=0.15
    for n in [15, 30, 50, 80]:
        for seed in range(5):
            A, lam_true = make_spd_matrix(n, gap=0.15, seed=200 + seed)
            runners = [
                ("Power Iteration", lambda: power_iteration(A, max_iter=500, tol=1e-9, seed=seed)),
                ("Inverse Iter (Shift)", lambda: shifted_inverse_iteration(A, shift=10.2, max_iter=150, tol=1e-9, seed=seed)),
                ("Rayleigh Quotient", lambda: rayleigh_quotient_iteration(A, max_iter=80, tol=1e-9, seed=seed)),
                ("QR Iter (Wilkinson)", lambda: qr_iteration_wilkinson(A, max_iter=200, tol=1e-9)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                res, ms = _time_fn(fn)
                lam = res[0]
                iters = res[-1]
                records.append({
                    "sweep": "dim", "n": n, "gap": 0.15, "seed": seed, "method": name,
                    "err": max(1e-16, abs(lam - lam_true)), "iters": int(iters), "ms": ms,
                })

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("Symmetric Eigenvalue Solvers: Power vs Inverse vs Rayleigh Quotient vs QR Iteration (Median [Q25, Q75], 5 Seeds)",
                 fontsize=11.8, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    gaps = [0.02, 0.05, 0.15, 0.35]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for g in gaps:
            med, l, h = _stats([r["iters"] for r in records if r["sweep"] == "gap" and r["gap"] == g and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(gaps, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("A. Iterations to Convergence vs Spectral Gap (N=40)", fontweight="bold")
    ax.set_xlabel("Relative Spectral Gap (1 - lam2/lam1)")
    ax.set_ylabel("Iterations (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.0, loc="upper right")

    ax = axes[0, 1]
    ns = [15, 30, 50, 80]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "dim" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("B. Runtime Scaling vs Matrix Dimension (gap=0.15)", fontweight="bold")
    ax.set_xlabel("Matrix Dimension (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for g in gaps:
            med, l, h = _stats([r["err"] for r in records if r["sweep"] == "gap" and r["gap"] == g and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(gaps, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("C. Eigenvalue Absolute Error vs Spectral Gap (N=40)", fontweight="bold")
    ax.set_xlabel("Relative Spectral Gap")
    ax.set_ylabel("|lam - lam_true| (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Power Iteration": (14, 18, "left"),
        "Inverse Iter (Shift)": (14, -20, "left"),
        "Rayleigh Quotient": (14, 16, "left"),
        "QR Iter (Wilkinson)": (-14, -20, "right"),
    }
    for m in METHODS:
        sub = [r for r in records if r["sweep"] == "gap" and r["gap"] == 0.05 and r["method"] == m]
        xs = [r["ms"] for r in sub]
        ys = [r["err"] for r in sub]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.2,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.35, y=0.32)
    ax.set_title("D. Accuracy-Latency Pareto (N=40, gap=0.05)", fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("|lam - lam_true| (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
