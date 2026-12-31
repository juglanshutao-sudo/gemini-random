"""Single-threaded benchmark for P04 High-Order Numerical Quadrature."""
from __future__ import annotations
import gc, json, math, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from quadrature import composite_simpson, romberg_quad, gauss_legendre_quad, clenshaw_curtis_quad

METHODS = [
    ("Composite Simpson", "#1f77b4", "o", composite_simpson),
    ("Romberg", "#ff7f0e", "s", romberg_quad),
    ("Gauss-Legendre", "#2ca02c", "^", gauss_legendre_quad),
    ("Clenshaw-Curtis (FFT)", "#d62728", "D", clenshaw_curtis_quad),
]


def _timed(fn, f, a, b, n):
    val = fn(f, a, b, n)
    gc.collect(); gc.disable()
    try:
        t0 = time.perf_counter()
        val = fn(f, a, b, n)
        dt = time.perf_counter() - t0
        reps = max(5, min(60, int(0.005 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            val = fn(f, a, b, n)
        ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return val, ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []
    # Sweep 1: Runge peak 1 / (1 + 25*(x - shift)^2) on [-1, 1]
    for n in [9, 17, 33, 65]:
        for seed in seeds:
            shift = -0.15 + 0.075 * seed
            f = lambda x, s=shift: 1.0 / (1.0 + 25.0 * (x - s) ** 2)
            exact = (math.atan(5.0 * (1.0 - shift)) - math.atan(5.0 * (-1.0 - shift))) / 5.0
            for name, _, _, fn in METHODS:
                val, ms = _timed(fn, f, -1.0, 1.0, n)
                err = max(1e-16, abs(val - exact))
                records.append({"sweep": "runge", "param": n, "seed": seed, "method": name, "abs_err": err, "time_ms": ms})
    # Sweep 2: Oscillatory cos(k*x)*exp(0.3*x) on [-1, 1]
    for n in [9, 17, 33, 65]:
        for seed in seeds:
            k = 8.0 + 1.5 * seed
            f = lambda x, kk=k: np.cos(kk * x) * np.exp(0.3 * x)
            # Analytic integral of exp(c*x)*cos(k*x) = exp(c*x)*(c*cos(k*x)+k*sin(k*x))/(c^2+k^2)
            c = 0.3
            F = lambda x: math.exp(c * x) * (c * math.cos(k * x) + k * math.sin(k * x)) / (c * c + k * k)
            exact = F(1.0) - F(-1.0)
            for name, _, _, fn in METHODS:
                val, ms = _timed(fn, f, -1.0, 1.0, n)
                err = max(1e-16, abs(val - exact))
                records.append({"sweep": "osc", "param": n, "seed": seed, "method": name, "abs_err": err, "time_ms": ms})

    out_dir = Path(__file__).resolve().parent.parent
    payload = {"meta": {"seeds": seeds, "threads": os.environ.get("OPENBLAS_NUM_THREADS", "1")}, "records": records}
    (out_dir / "data/benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(records, out_dir / "assets/benchmark.png")
    return payload


def _agg(records, sweep, method, metric):
    params = sorted({r["param"] for r in records if r["sweep"] == sweep})
    med, lo, hi = [], [], []
    for p in params:
        vals = [r[metric] for r in records if r["sweep"] == sweep and r["method"] == method and r["param"] == p]
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        med.append(q50); lo.append(max(0.0, q50 - q25)); hi.append(max(0.0, q75 - q50))
    return params, np.array(med), np.array([lo, hi])


def plot_results(records, out_path: Path):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6), dpi=160)
    fig.suptitle("Numerical Quadrature: Simpson vs Romberg vs Gauss-Legendre vs Clenshaw-Curtis (Median [Q25, Q75], 5 Seeds)", fontsize=10.6, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "runge", name, "abs_err")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("A. Runge Peak Error vs Node Budget N")
    ax.set_xlabel("Function Evaluations N"); ax.set_ylabel("Absolute Error (log, lower is better)")
    ax.grid(alpha=0.25, which="both"); ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "osc", name, "abs_err")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("B. Oscillatory Integrand Error vs Node Budget N")
    ax.set_xlabel("Function Evaluations N"); ax.set_ylabel("Absolute Error (log)")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1, 0]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "runge", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("C. Quadrature Runtime vs Node Budget N")
    ax.set_xlabel("Function Evaluations N"); ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1, 1]
    offsets = {"Composite Simpson": (14, -18), "Romberg": (14, 14), "Gauss-Legendre": (-108, 16), "Clenshaw-Curtis (FFT)": (-124, -18)}
    for name, col, mk, _ in METHODS:
        sub = [r for r in records if r["sweep"] == "runge" and r["param"] == 33 and r["method"] == name]
        ts, es = [r["time_ms"] for r in sub], [r["abs_err"] for r in sub]
        ax.scatter(ts, es, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(ts)), float(np.median(es))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.margins(x=0.28, y=0.25)
    ax.set_title("D. Accuracy-Speed Pareto (Runge Peak, N=33)")
    ax.set_xlabel("Runtime (ms, log scale)"); ax.set_ylabel("Absolute Error (log)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160); plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
