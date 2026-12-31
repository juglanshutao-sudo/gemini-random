import gc
import json
import math
import os
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from quadrature import composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["Composite Simpson", "Romberg", "Gauss-Legendre", "Clenshaw-Curtis (FFT)"]
COLORS = {
    "Composite Simpson": "#1f77b4",
    "Romberg": "#ff7f0e",
    "Gauss-Legendre": "#2ca02c",
    "Clenshaw-Curtis (FFT)": "#d62728",
}
MARKERS = {"Composite Simpson": "o", "Romberg": "s", "Gauss-Legendre": "^", "Clenshaw-Curtis (FFT)": "D"}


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
            reps = max(10, min(80, int(0.008 / max(dt, 1e-6))))
            t1 = time.perf_counter()
            for _ in range(reps):
                out = fn()
            batch_times.append((time.perf_counter() - t1) * 1000.0 / reps)
        return out, float(np.median(batch_times))
    finally:
        gc.enable()


def run_benchmark():
    records = []
    n_vals = [9, 17, 33, 65]
    rng_order = random.Random(40)
    # Sweep 1: Shifted Runge function 1 / (1 + 25*(x - s)^2) on [-1, 1]
    for n in n_vals:
        for seed in range(5):
            shift = -0.15 + 0.075 * seed
            f = lambda x, s=shift: 1.0 / (1.0 + 25.0 * (x - s) ** 2)
            exact = (math.atan(5.0 * (1.0 - shift)) - math.atan(5.0 * (-1.0 - shift))) / 5.0
            runners = [
                ("Composite Simpson", lambda: composite_simpson(f, -1.0, 1.0, n)),
                ("Romberg", lambda: romberg_quad(f, -1.0, 1.0, n)),
                ("Gauss-Legendre", lambda: gauss_legendre_quad(f, -1.0, 1.0, n, use_cache=True)),
                ("Clenshaw-Curtis (FFT)", lambda: clenshaw_curtis_quad(f, -1.0, 1.0, n)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                val, ms = _time_fn(fn)
                records.append({
                    "sweep": "runge", "n": n, "actual_n_evals": n, "seed": seed,
                    "method": name, "abs_err": max(1e-16, abs(val - exact)), "ms": ms,
                })

    # Sweep 2: Oscillatory exp(x)*cos(k*x) on [-1, 1]
    for n in n_vals:
        for seed in range(5):
            k = 8.0 + 1.5 * seed
            f = lambda x, kk=k: np.exp(x) * np.cos(kk * x)
            F = lambda x, kk=k: math.exp(x) * (math.cos(kk * x) + kk * math.sin(kk * x)) / (1.0 + kk * kk)
            exact = F(1.0) - F(-1.0)
            runners = [
                ("Composite Simpson", lambda: composite_simpson(f, -1.0, 1.0, n)),
                ("Romberg", lambda: romberg_quad(f, -1.0, 1.0, n)),
                ("Gauss-Legendre", lambda: gauss_legendre_quad(f, -1.0, 1.0, n, use_cache=True)),
                ("Clenshaw-Curtis (FFT)", lambda: clenshaw_curtis_quad(f, -1.0, 1.0, n)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                val, ms = _time_fn(fn)
                records.append({
                    "sweep": "osc", "n": n, "actual_n_evals": n, "seed": seed,
                    "method": name, "abs_err": max(1e-16, abs(val - exact)), "ms": ms,
                })

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle("Numerical Quadrature: Simpson vs Romberg vs Gauss-Legendre (Cached) vs Clenshaw-Curtis (Median [Q25, Q75], 5 Param Values)",
                 fontsize=11.6, fontweight="bold", y=0.98)

    ns = [9, 17, 33, 65]
    # Panel A: Runge convergence
    ax = axes[0, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            med, l, h = _stats([r["abs_err"] for r in records if r["sweep"] == "runge" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.axhline(1e-15, ls=":", lw=1.0, color="0.45", label="float64 eps floor (~1e-15)")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("A. Runge Function Convergence (5 Shifts)", fontweight="bold")
    ax.set_xlabel("Function Evaluations (N)")
    ax.set_ylabel("Absolute Error (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.8, loc="lower left")

    # Panel B: Oscillatory convergence
    ax = axes[0, 1]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            med, l, h = _stats([r["abs_err"] for r in records if r["sweep"] == "osc" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.axhline(1e-15, ls=":", lw=1.0, color="0.45")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("B. Oscillatory exp(x)cos(kx) Convergence (5 Frequencies)", fontweight="bold")
    ax.set_xlabel("Function Evaluations (N)")
    ax.set_ylabel("Absolute Error (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Runtime vs N
    ax = axes[1, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for n in ns:
            med, l, h = _stats([r["ms"] for r in records if r["sweep"] == "runge" and r["n"] == n and r["method"] == m])
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("C. Evaluation Runtime vs Node Budget (ms, Log Scale)", fontweight="bold")
    ax.set_xlabel("Function Evaluations (N)")
    ax.set_ylabel("Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Accuracy-Speed Pareto (Runge, N=65)
    ax = axes[1, 1]
    offsets = {
        "Composite Simpson": (14, 18, "left"),
        "Romberg": (-14, 18, "right"),
        "Gauss-Legendre": (14, 18, "left"),
        "Clenshaw-Curtis (FFT)": (-14, -22, "right"),
    }
    for m in METHODS:
        sub = [r for r in records if r["sweep"] == "runge" and r["n"] == 65 and r["method"] == m]
        xs = [r["ms"] for r in sub]
        ys = [r["abs_err"] for r in sub]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", lw=0.9, zorder=5)
        ox, oy, ha = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m], ha=ha,
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.32, y=0.30)
    ax.set_title("D. Accuracy-Speed Pareto (Runge, N=65)", fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Absolute Error (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
