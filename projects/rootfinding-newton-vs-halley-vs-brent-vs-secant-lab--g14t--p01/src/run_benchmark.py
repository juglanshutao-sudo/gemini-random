#!/usr/bin/env python3
"""Run 1D root-finding benchmark across 4 regimes and generate publication chart (V2)."""

import json
import math
import os
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from root_solvers import bisection, brent, estimate_convergence_order, halley, newton, secant


def get_regimes():
    return {
        "smooth_transcendental": {
            "label": "Smooth\ncos(x)-x",
            "f": lambda x: math.cos(x) - x,
            "df": lambda x: -math.sin(x) - 1.0,
            "d2f": lambda x: -math.cos(x),
            "brackets": [(0.0, 1.4), (0.1, 1.8), (0.0, 2.0), (-0.4, 2.2), (0.2, 2.6), (-0.8, 3.0)],
            "x0_grid": [0.1, 0.3, 0.5, 1.2, 1.5, 1.8],
            "exact": 0.7390851332151607,
        },
        "triple_root": {
            "label": "Triple Root\n(x-1)^3",
            "f": lambda x: (x - 1.0) ** 3,
            "df": lambda x: 3.0 * (x - 1.0) ** 2,
            "d2f": lambda x: 6.0 * (x - 1.0),
            "brackets": [(0.2, 1.8), (0.0, 2.2), (0.1, 2.5), (-0.3, 2.6), (0.4, 3.0), (-0.5, 3.2)],
            "x0_grid": [0.2, 0.5, 1.4, 1.7, 2.0, 2.3],
            "exact": 1.0,
        },
        "inflection_trap": {
            "label": "Inflection\narctan(5(x-0.3))",
            "f": lambda x: math.atan(5.0 * (x - 0.3)),
            "df": lambda x: 5.0 / (1.0 + 25.0 * (x - 0.3) ** 2),
            "d2f": lambda x: -250.0 * (x - 0.3) / ((1.0 + 25.0 * (x - 0.3) ** 2) ** 2),
            "brackets": [(-0.8, 1.4), (-1.2, 1.8), (-1.5, 2.0), (-2.0, 2.4), (-0.6, 2.6), (-2.2, 1.6)],
            "x0_grid": [-0.5, -0.1, 0.05, 0.55, 0.8, 1.2],
            "exact": 0.3,
        },
        "steep_poly": {
            "label": "Poly-5\nx^5-x-1",
            "f": lambda x: x ** 5 - x - 1.0,
            "df": lambda x: 5.0 * x ** 4 - 1.0,
            "d2f": lambda x: 20.0 * x ** 3,
            "brackets": [(0.5, 1.8), (0.2, 2.2), (0.0, 2.5), (0.3, 2.8), (-0.2, 3.0), (0.6, 3.2)],
            "x0_grid": [0.8, 1.0, 1.5, 1.8, 2.1, 2.4],
            "exact": 1.1673039782614187,
        },
    }


def run_all():
    regimes = get_regimes()
    solvers = ["Bisection", "Secant", "Brent", "Newton", "Halley"]
    tol = 1e-12
    repeats = 200
    results = {
        "metadata": {
            "xtol": tol,
            "ftol": tol,
            "max_iter": 200,
            "timing_repeats": repeats,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
            "fair_init": "6 varied brackets per regime; secant offset = 0.05*(b-a)",
        },
        "regimes": {},
        "smooth_trace": {},
    }

    # Warm-up
    sm0 = regimes["smooth_transcendental"]
    for _ in range(20):
        brent(sm0["f"], 0.0, 2.0, tol=tol)
        newton(sm0["f"], sm0["df"], 1.5, tol=tol)

    for rname, cfg in regimes.items():
        f, df, d2f = cfg["f"], cfg["df"], cfg["d2f"]
        exact = cfg["exact"]
        r_out = {}

        for sname in solvers:
            evals_list, fev_list, dfev_list, d2fev_list, us_list, conv_count, orders = [], [], [], [], [], 0, []
            for x0, (a, b) in zip(cfg["x0_grid"], cfg["brackets"]):
                sec_step = 0.05 * (b - a)
                t0 = time.perf_counter()
                res = None
                for _ in range(repeats):
                    if sname == "Bisection":
                        res = bisection(f, a, b, tol=tol)
                    elif sname == "Secant":
                        res = secant(f, x0, x0 + sec_step, tol=tol)
                    elif sname == "Brent":
                        res = brent(f, a, b, tol=tol)
                    elif sname == "Newton":
                        res = newton(f, df, x0, tol=tol)
                    elif sname == "Halley":
                        res = halley(f, df, d2f, x0, tol=tol)
                elapsed_us = (time.perf_counter() - t0) * 1e6 / float(repeats)

                ok = res.converged and abs(res.root - exact) < 1e-8
                if ok:
                    conv_count += 1
                    evals_list.append(res.total_evals)
                    fev_list.append(res.f_evals)
                    dfev_list.append(res.df_evals)
                    d2fev_list.append(res.d2f_evals)
                    us_list.append(elapsed_us)
                    ord_est = estimate_convergence_order(res.history, exact)
                    if ord_est is not None:
                        orders.append(ord_est)

            r_out[sname] = {
                "converged": conv_count,
                "trials": len(cfg["x0_grid"]),
                "evals_median": round(statistics.median(evals_list), 1) if evals_list else None,
                "evals_p25": round(float(np.percentile(evals_list, 25)), 1) if evals_list else None,
                "evals_p75": round(float(np.percentile(evals_list, 75)), 1) if evals_list else None,
                "f_evals_median": round(statistics.median(fev_list), 1) if fev_list else None,
                "df_evals_median": round(statistics.median(dfev_list), 1) if dfev_list else None,
                "d2f_evals_median": round(statistics.median(d2fev_list), 1) if d2fev_list else None,
                "us_median": round(statistics.median(us_list), 2) if us_list else None,
                "order_median": round(statistics.median(orders), 2) if orders else None,
            }
        results["regimes"][rname] = r_out

    # Capture smooth trace for Panel A
    sm = regimes["smooth_transcendental"]
    for sname in solvers:
        if sname == "Bisection":
            res = bisection(sm["f"], 0.0, 2.0, tol=1e-14)
        elif sname == "Secant":
            res = secant(sm["f"], 1.8, 1.9, tol=1e-14)
        elif sname == "Brent":
            res = brent(sm["f"], 0.0, 2.0, tol=1e-14)
        elif sname == "Newton":
            res = newton(sm["f"], sm["df"], 1.8, tol=1e-14)
        else:
            res = halley(sm["f"], sm["df"], sm["d2f"], 1.8, tol=1e-14)
        results["smooth_trace"][sname] = [max(abs(x - sm["exact"]), 1e-16) for x in res.history]

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rootfinding_metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # Plot 3-panel publication figure (V2 visual fixes)
    plt.rcParams.update({"font.size": 9.3, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "Bisection": "#64748b",
        "Secant": "#0ea5e9",
        "Brent": "#10b981",
        "Newton": "#f59e0b",
        "Halley": "#e11d48",
    }
    markers = {"Bisection": "s", "Secant": "^", "Brent": "D", "Newton": "o", "Halley": "P"}
    linestyles = {"Bisection": "-", "Secant": "--", "Brent": "-.", "Newton": ":", "Halley": "-"}

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    fig.subplots_adjust(top=0.78, bottom=0.20, left=0.06, right=0.98, wspace=0.27)

    # Panel A: Convergence trace on cos(x) - x
    ax = axes[0]
    for sname in solvers:
        errs = results["smooth_trace"][sname]
        ax.semilogy(range(len(errs)), errs, label=sname, color=colors[sname], marker=markers[sname], markersize=4.3, linewidth=1.8)
    ax.axhline(1e-12, color="#475569", linestyle=":", linewidth=1.1, alpha=0.8)
    ax.text(44.5, 2.2e-12, "tol = 1e-12", ha="right", va="bottom", fontsize=7.8, color="#475569")
    ax.set_title("A. Convergence Trace: cos(x) - x = 0", fontweight="bold", pad=10)
    ax.set_xlabel("Iteration k")
    ax.set_ylabel("|x_k - x*| (log scale)")
    ax.set_xlim(-0.8, 46)
    ax.set_ylim(3e-17, 3.0)
    ax.grid(True, linestyle="--", alpha=0.32)

    # Panel B: Total evaluations across 4 regimes (with IQR error bars + partial-convergence hatching)
    ax = axes[1]
    rkeys = list(regimes.keys())
    x = np.arange(len(rkeys))
    w = 0.155
    max_bar = 10.0
    for idx, sname in enumerate(solvers):
        vals, lo, hi = [], [], []
        for rk in rkeys:
            d = results["regimes"][rk][sname]
            v = d["evals_median"] if d["evals_median"] is not None else 0.0
            p25 = d["evals_p25"] if d["evals_p25"] is not None else v
            p75 = d["evals_p75"] if d["evals_p75"] is not None else v
            vals.append(v)
            lo.append(max(0.0, v - p25))
            hi.append(max(0.0, p75 - v))
            max_bar = max(max_bar, p75)
        offset = (idx - 2) * w
        bars = ax.bar(
            x + offset, vals, width=w, color=colors[sname], label=sname, alpha=0.88,
            yerr=[lo, hi], capsize=2.0, error_kw={"lw": 0.9, "ecolor": "#1e293b"},
        )
        for bi, rk in enumerate(rkeys):
            d = results["regimes"][rk][sname]
            if d["converged"] < d["trials"]:
                bars[bi].set_hatch("///")
                bars[bi].set_edgecolor("#991b1b")
                top_y = vals[bi] + hi[bi] + 2.5
                ax.text(x[bi] + offset, max(top_y, 4.0), f"{d['converged']}/{d['trials']}", ha="center", va="bottom", fontsize=7.2, color="#991b1b", fontweight="bold")
    ax.set_title("B. Total Eval Cost (f+f'+f'') to 1e-12", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([regimes[rk]["label"] for rk in rkeys], fontsize=8.0)
    ax.set_ylabel("Median Total Evals (IQR)")
    ax.set_ylim(0, max_bar * 1.18 + 8)
    ax.grid(True, axis="y", linestyle="--", alpha=0.32)

    # Panel C: Global convergence rate with tiny vertical offsets so 100% lines remain distinct
    ax = axes[2]
    jitter = {"Bisection": -2.0, "Secant": -1.0, "Brent": 0.0, "Newton": 1.0, "Halley": 2.0}
    for sname in solvers:
        rates = [100.0 * results["regimes"][rk][sname]["converged"] / results["regimes"][rk][sname]["trials"] for rk in rkeys]
        rates_j = [r + jitter[sname] if r in (0.0, 100.0) else r for r in rates]
        ax.plot(
            x, rates_j, marker=markers[sname], linestyle=linestyles[sname],
            color=colors[sname], linewidth=1.9, markersize=6.0, label=sname, alpha=0.92,
        )
    ax.set_title("C. Global Convergence Rate (6 Trials)", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([regimes[rk]["label"] for rk in rkeys], fontsize=8.0)
    ax.set_ylabel("Convergence Rate (%)")
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylim(-8, 112)
    ax.grid(True, linestyle="--", alpha=0.32)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("1D Root-Finding Benchmark: Bracketing vs Open Methods (6 Varied Initializations, xtol = ftol = 1e-12)", fontsize=11.2, fontweight="bold", y=0.97)
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.90), fontsize=9.2)
    fig.text(0.5, 0.02, "Note: Panel B hatched bars indicate partial convergence (n/6 converged trials); Panel C applies ±2% visual jitter at 0%/100% to avoid overlap.", ha="center", fontsize=8.0, color="#475569")
    fig.savefig(out_dir / "rootfinding_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    run_all()
