#!/usr/bin/env python3
"""Benchmark Equispaced Lagrange, Chebyshev Barycentric, Cubic Spline, and PCHIP across 4 regimes."""

import json
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from interp_methods import (
    chebyshev_barycentric,
    cubic_spline_not_a_knot,
    equispaced_nodes,
    get_regimes,
    lagrange_equispaced,
    pchip_monotone,
)


def run_all():
    regimes = get_regimes()
    ns = [8, 12, 16, 24, 32, 48]
    x_eval = np.linspace(-1.0, 1.0, 501)
    repeats = 15

    methods = {
        "Equispaced Lagrange": lambda f, n: lagrange_equispaced(f, n, x_eval),
        "Chebyshev Barycentric": lambda f, n: chebyshev_barycentric(f, n, x_eval),
        "Cubic Spline (NaK)": lambda f, n: cubic_spline_not_a_knot(equispaced_nodes(n), f(equispaced_nodes(n)), x_eval),
        "PCHIP (Monotone)": lambda f, n: pchip_monotone(equispaced_nodes(n), f(equispaced_nodes(n)), x_eval),
    }

    out = {
        "metadata": {"n_grid": ns, "n_eval": len(x_eval), "repeats": repeats, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")},
        "regimes": {},
    }

    # Warm-up
    f0 = regimes["runge"][1]
    for fn in methods.values():
        fn(f0, 12)

    for rname, (_, fn_true) in regimes.items():
        y_true = fn_true(x_eval)
        out["regimes"][rname] = {m: [] for m in methods}
        for n in ns:
            for mname, mfn in methods.items():
                t0 = time.perf_counter()
                yhat = None
                for _ in range(repeats):
                    yhat = mfn(fn_true, n)
                ms = (time.perf_counter() - t0) * 1000.0 / repeats
                linf = float(np.max(np.abs(yhat - y_true)))
                l2 = float(np.sqrt(np.mean((yhat - y_true) ** 2)))
                overshoot = float(max(0.0, np.max(yhat) - np.max(y_true), np.min(y_true) - np.min(yhat)))
                out["regimes"][rname][mname].append({
                    "n": n,
                    "linf_error": round(linf, 10) if linf < 1e6 else float(f"{linf:.4e}"),
                    "l2_error": round(l2, 10) if l2 < 1e6 else float(f"{l2:.4e}"),
                    "overshoot": round(overshoot, 6) if overshoot < 1e6 else float(f"{overshoot:.4e}"),
                    "ms": round(ms, 4),
                })

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "interp_metrics.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    # 3-panel publication chart
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "Equispaced Lagrange": "#e11d48",
        "Chebyshev Barycentric": "#10b981",
        "Cubic Spline (NaK)": "#0ea5e9",
        "PCHIP (Monotone)": "#f59e0b",
    }
    markers = {"Equispaced Lagrange": "x", "Chebyshev Barycentric": "D", "Cubic Spline (NaK)": "o", "PCHIP (Monotone)": "^"}

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.0), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.16, left=0.06, right=0.98, wspace=0.27)

    # Panel A: Runge L_inf Error vs N
    ax = axes[0]
    for m in methods:
        ys = [max(r["linf_error"], 1e-16) for r in out["regimes"]["runge"][m]]
        ax.semilogy(ns, ys, marker=markers[m], color=colors[m], linewidth=2.0, markersize=6, label=m)
    ax.set_title("A. Runge Function 1/(1+25x^2): L_inf Error", fontweight="bold", pad=10)
    ax.set_xlabel("Number of Nodes N")
    ax.set_ylabel("Max Error ||f - p||_inf (log)")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.32)

    # Panel B: Smooth Analytic vs C0 Kink at N=48 (grouped comparison across all 4 regimes)
    ax = axes[1]
    rkeys = ["runge", "smooth_analytic", "abs_kink", "step_sigmoid"]
    rlabels = ["Runge", "Smooth\nexp(sin 3x)", "C0 Kink\n|x-0.2|", "Steep\nSigmoid"]
    x = np.arange(len(rkeys))
    offsets = [-0.21, -0.07, 0.07, 0.21]
    for i, m in enumerate(methods):
        ys = [max(out["regimes"][rk][m][-1]["linf_error"], 1e-15) for rk in rkeys]
        ax.scatter(x + offsets[i], ys, marker=markers[m], color=colors[m], s=55, label=m, zorder=3)
    ax.set_yscale("log")
    ax.set_title("B. Max Error Across Regimes at N=48", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels, fontsize=8.3)
    ax.set_ylabel("Max Error ||f - p||_inf (log)")
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel C: Monotonicity Overshoot on Steep Sigmoid vs N
    ax = axes[2]
    for m in methods:
        ys = [max(r["overshoot"], 1e-8) for r in out["regimes"]["step_sigmoid"][m]]
        ax.semilogy(ns, ys, marker=markers[m], color=colors[m], linewidth=2.0, markersize=6, label=m)
    ax.set_title("C. Gibbs/Runge Overshoot on Steep Sigmoid", fontweight="bold", pad=10)
    ax.set_xlabel("Number of Nodes N")
    ax.set_ylabel("Range Overshoot (log, floor 1e-8)")
    ax.set_xticks(ns)
    ax.grid(True, linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Polynomial vs Spline Interpolation: Runge Phenomenon, Convergence & Monotonicity", fontsize=11.2, fontweight="bold", y=0.96)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.89), fontsize=9.2)
    fig.savefig(out_dir / "interp_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    run_all()
