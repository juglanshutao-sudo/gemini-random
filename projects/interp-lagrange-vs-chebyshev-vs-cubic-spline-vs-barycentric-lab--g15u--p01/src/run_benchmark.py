"""Run P01 V2 interpolation benchmark and produce 4-panel chart + full-precision metrics JSON."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from interp_methods import (
    equispaced_nodes,
    chebyshev_second_kind_nodes,
    lagrange_equispaced,
    chebyshev_barycentric,
    cubic_spline_not_a_knot,
    pchip_monotone,
    get_regimes,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    x_eval = np.linspace(-1.0, 1.0, 501)
    ns = [8, 12, 16, 24, 32, 48]
    regimes = get_regimes()
    method_names = ["Equispaced Lagrange", "Chebyshev Barycentric", "Cubic Spline (NaK)", "PCHIP (Monotone)"]

    results = {
        "metadata": {
            "eval_points": len(x_eval),
            "node_counts": ns,
            "repeats": 25,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
            "timing_scope": "precomputed_nodes_shuffled_order_median_iqr",
        },
        "regimes": {},
    }

    # Warm-up
    f0 = regimes["runge"][1]
    x_eq0, x_ch0 = equispaced_nodes(16), chebyshev_second_kind_nodes(16)
    y_eq0, y_ch0 = f0(x_eq0), f0(x_ch0)
    lagrange_equispaced(f0, 16, x_eval, x_eq0, y_eq0)
    chebyshev_barycentric(f0, 16, x_eval, x_ch0, y_ch0)
    cubic_spline_not_a_knot(x_eq0, y_eq0, x_eval)
    pchip_monotone(x_eq0, y_eq0, x_eval)

    rng = random.Random(42)
    for rkey, (rlabel, fn) in regimes.items():
        y_true = fn(x_eval)
        y_min, y_max = float(np.min(y_true)), float(np.max(y_true))
        reg_out = {m: [] for m in method_names}
        for n in ns:
            x_eq = equispaced_nodes(n)
            y_eq = fn(x_eq)
            x_ch = chebyshev_second_kind_nodes(n)
            y_ch = fn(x_ch)
            runners = {
                "Equispaced Lagrange": lambda: lagrange_equispaced(fn, n, x_eval, x_eq, y_eq),
                "Chebyshev Barycentric": lambda: chebyshev_barycentric(fn, n, x_eval, x_ch, y_ch),
                "Cubic Spline (NaK)": lambda: cubic_spline_not_a_knot(x_eq, y_eq, x_eval),
                "PCHIP (Monotone)": lambda: pchip_monotone(x_eq, y_eq, x_eval),
            }
            timings = {m: [] for m in method_names}
            preds = {}
            for _ in range(25):
                order = list(method_names)
                rng.shuffle(order)
                for m in order:
                    t0 = time.perf_counter()
                    y_hat = runners[m]()
                    timings[m].append((time.perf_counter() - t0) * 1000.0)
                    preds[m] = y_hat
            for m in method_names:
                y_hat = preds[m]
                err = np.abs(y_hat - y_true)
                linf = float(np.max(err))
                l2 = float(np.sqrt(np.mean(err**2)))
                overshoot = float(max(0.0, np.max(y_hat) - y_max, y_min - np.min(y_hat)))
                arr_t = np.array(timings[m])
                reg_out[m].append({
                    "n": n,
                    "linf_error": float(f"{linf:.15e}"),
                    "l2_error": float(f"{l2:.15e}"),
                    "overshoot": float(f"{overshoot:.15e}"),
                    "ms_median": round(float(np.median(arr_t)), 4),
                    "ms_p25": round(float(np.percentile(arr_t, 25)), 4),
                    "ms_p75": round(float(np.percentile(arr_t, 75)), 4),
                })
        results["regimes"][rkey] = reg_out

    (out_dir / "interp_metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    # 4-panel V2 visualization (2x2)
    colors = {
        "Equispaced Lagrange": "#c0392b",
        "Chebyshev Barycentric": "#1f7a5c",
        "Cubic Spline (NaK)": "#2980b9",
        "PCHIP (Monotone)": "#d68910",
    }
    markers = {
        "Equispaced Lagrange": "o",
        "Chebyshev Barycentric": "D",
        "Cubic Spline (NaK)": "s",
        "PCHIP (Monotone)": "^",
    }
    linestyles = {
        "Equispaced Lagrange": "-",
        "Chebyshev Barycentric": "-",
        "Cubic Spline (NaK)": "--",
        "PCHIP (Monotone)": "-.",
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    ax0, ax1, ax2, ax3 = axes.flatten()

    # Panel A: Runge L_inf vs N
    for m in method_names:
        ys = [max(row["linf_error"], 1e-16) for row in results["regimes"]["runge"][m]]
        ax0.plot(ns, ys, marker=markers[m], linestyle=linestyles[m], color=colors[m], lw=2.1, ms=6.5, alpha=0.92, label=m)
    ax0.set_yscale("log")
    ax0.set_title("A. Runge Phenomenon: $L_\infty$ Error vs Nodes $N$", fontsize=11, fontweight="bold")
    ax0.set_xlabel("Number of Nodes $N$")
    ax0.set_ylabel("$\|f - p\|_\infty$ (log)")
    ax0.grid(True, which="both", alpha=0.25)
    ax0.legend(fontsize=8.5, loc="upper left")

    # Panel B: Max Error at N=48 across regimes (explicit floor 1e-15)
    rkeys = ["runge", "abs_kink", "step_sigmoid", "smooth_analytic"]
    rlabels = ["Runge", "|x| Kink", "Sharp\nSigmoid", "Smooth\nexp(sin 3x)"]
    x_pos = np.arange(len(rkeys))
    offsets = [-0.21, -0.07, 0.07, 0.21]
    for off, m in zip(offsets, method_names):
        vals = [max(results["regimes"][rk][m][-1]["linf_error"], 1e-15) for rk in rkeys]
        ax1.plot(x_pos + off, vals, marker=markers[m], linestyle="None", color=colors[m], ms=8, alpha=0.92, label=m)
    ax1.axhline(1e-15, color="#555555", linestyle=":", lw=1.2, label="Plot floor ($10^{-15}$)")
    ax1.set_yscale("log")
    ax1.set_ylim(3e-16, 2e4)
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(rlabels, fontsize=9)
    ax1.set_title("B. Max Error at $N=48$ Across Regimes (Floor $10^{-15}$)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("$L_\infty$ Error (log, floor $10^{-15}$)")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(fontsize=8, loc="upper right", ncol=2)

    # Panel C: Monotonicity Overshoot on Sharp Sigmoid (explicit floor 1e-8)
    for m in method_names:
        ov = [max(row["overshoot"], 1e-8) for row in results["regimes"]["step_sigmoid"][m]]
        ax2.plot(ns, ov, marker=markers[m], linestyle=linestyles[m], color=colors[m], lw=2.1, ms=6.5, alpha=0.92, label=m)
    ax2.axhline(1e-8, color="#555555", linestyle=":", lw=1.2, label="Zero-overshoot floor ($10^{-8}$)")
    ax2.set_yscale("log")
    ax2.set_ylim(4e-9, 1e3)
    ax2.set_title("C. Overshoot on Sharp Sigmoid (PCHIP = 0)", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Number of Nodes $N$")
    ax2.set_ylabel("Max Overshoot (log, floor $10^{-8}$)")
    ax2.grid(True, which="both", alpha=0.25)
    ax2.legend(fontsize=8, loc="upper left")

    # Panel D: Single-Thread Eval Runtime (Median & IQR, precomputed nodes)
    for m in method_names:
        med = [row["ms_median"] for row in results["regimes"]["runge"][m]]
        p25 = [row["ms_p25"] for row in results["regimes"]["runge"][m]]
        p75 = [row["ms_p75"] for row in results["regimes"]["runge"][m]]
        ax3.plot(ns, med, marker=markers[m], linestyle=linestyles[m], color=colors[m], lw=2.1, ms=6.5, label=m)
        ax3.fill_between(ns, p25, p75, color=colors[m], alpha=0.14)
    ax3.set_ylim(bottom=0.0)
    ax3.set_title("D. Single-Thread Runtime on Runge (Median & IQR, 25x)", fontsize=11, fontweight="bold")
    ax3.set_xlabel("Number of Nodes $N$")
    ax3.set_ylabel("Evaluation Time (ms, precomputed nodes)")
    ax3.grid(True, alpha=0.25)
    ax3.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Interpolation Methods Benchmark V2: Stability, Overshoot & O(n) Thomas Spline", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "interp_benchmark.png")
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    main()
