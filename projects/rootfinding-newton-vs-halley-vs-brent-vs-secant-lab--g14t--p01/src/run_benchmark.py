#!/usr/bin/env python3
"""Run 1D root-finding benchmark across 4 regimes and generate publication chart."""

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
            "bracket": (0.0, 2.0),
            "x0_grid": [0.1, 0.3, 0.5, 1.2, 1.5, 1.8],
            "exact": 0.7390851332151607,
        },
        "triple_root": {
            "label": "Multiplicity-3\n(x-1)^3",
            "f": lambda x: (x - 1.0) ** 3,
            "df": lambda x: 3.0 * (x - 1.0) ** 2,
            "d2f": lambda x: 6.0 * (x - 1.0),
            "bracket": (0.0, 2.5),
            "x0_grid": [0.2, 0.5, 1.4, 1.7, 2.0, 2.3],
            "exact": 1.0,
        },
        "inflection_trap": {
            "label": "Inflection Trap\narctan(5(x-0.3))",
            "f": lambda x: math.atan(5.0 * (x - 0.3)),
            "df": lambda x: 5.0 / (1.0 + 25.0 * (x - 0.3) ** 2),
            "d2f": lambda x: -250.0 * (x - 0.3) / ((1.0 + 25.0 * (x - 0.3) ** 2) ** 2),
            "bracket": (-1.5, 2.0),
            "x0_grid": [-0.5, -0.1, 0.05, 0.55, 0.8, 1.2],
            "exact": 0.3,
        },
        "steep_poly": {
            "label": "Asymmetric Poly\nx^5 - x - 1",
            "f": lambda x: x ** 5 - x - 1.0,
            "df": lambda x: 5.0 * x ** 4 - 1.0,
            "d2f": lambda x: 20.0 * x ** 3,
            "bracket": (0.0, 2.5),
            "x0_grid": [0.8, 1.0, 1.5, 1.8, 2.1, 2.4],
            "exact": 1.1673039782614187,
        },
    }


def run_all():
    regimes = get_regimes()
    solvers = ["Bisection", "Secant", "Brent", "Newton", "Halley"]
    tol = 1e-12
    results = {"metadata": {"tol": tol, "max_iter": 200, "omp_threads": os.environ.get("OMP_NUM_THREADS", "1")}, "regimes": {}, "smooth_trace": {}}

    for rname, cfg in regimes.items():
        f, df, d2f = cfg["f"], cfg["df"], cfg["d2f"]
        a, b = cfg["bracket"]
        exact = cfg["exact"]
        r_out = {}

        for sname in solvers:
            evals_list, us_list, conv_count, orders = [], [], 0, []
            for x0 in cfg["x0_grid"]:
                t0 = time.perf_counter()
                # Repeat 50x for accurate microsecond timing
                res = None
                for _ in range(50):
                    if sname == "Bisection":
                        res = bisection(f, a, b, tol=tol)
                    elif sname == "Secant":
                        res = secant(f, x0, x0 + 0.15, tol=tol)
                    elif sname == "Brent":
                        res = brent(f, a, b, tol=tol)
                    elif sname == "Newton":
                        res = newton(f, df, x0, tol=tol)
                    elif sname == "Halley":
                        res = halley(f, df, d2f, x0, tol=tol)
                elapsed_us = (time.perf_counter() - t0) * 1e6 / 50.0

                ok = res.converged and abs(res.root - exact) < 1e-4
                if ok:
                    conv_count += 1
                    evals_list.append(res.total_evals)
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
                "us_median": round(statistics.median(us_list), 2) if us_list else None,
                "order_median": round(statistics.median(orders), 2) if orders else None,
            }
        results["regimes"][rname] = r_out

    # Capture smooth trace for Panel 1
    sm = regimes["smooth_transcendental"]
    for sname in solvers:
        if sname == "Bisection":
            res = bisection(sm["f"], *sm["bracket"], tol=1e-14)
        elif sname == "Secant":
            res = secant(sm["f"], 1.8, 1.95, tol=1e-14)
        elif sname == "Brent":
            res = brent(sm["f"], *sm["bracket"], tol=1e-14)
        elif sname == "Newton":
            res = newton(sm["f"], sm["df"], 1.8, tol=1e-14)
        else:
            res = halley(sm["f"], sm["df"], sm["d2f"], 1.8, tol=1e-14)
        results["smooth_trace"][sname] = [max(abs(x - sm["exact"]), 1e-16) for x in res.history]

    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "rootfinding_metrics.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # Plot 3-panel publication figure
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#333333", "axes.linewidth": 0.8})
    colors = {
        "Bisection": "#64748b",
        "Secant": "#0ea5e9",
        "Brent": "#10b981",
        "Newton": "#f59e0b",
        "Halley": "#e11d48",
    }
    markers = {"Bisection": "s", "Secant": "^", "Brent": "D", "Newton": "o", "Halley": "P"}

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)
    fig.subplots_adjust(top=0.80, bottom=0.18, left=0.06, right=0.98, wspace=0.28)

    # Panel 1: Convergence trace on cos(x) - x
    ax = axes[0]
    for sname in solvers:
        errs = results["smooth_trace"][sname]
        ax.semilogy(range(len(errs)), errs, label=sname, color=colors[sname], marker=markers[sname], markersize=4.5, linewidth=1.8)
    ax.set_title("A. Convergence Trace: cos(x) - x = 0", fontweight="bold", pad=10)
    ax.set_xlabel("Iteration k")
    ax.set_ylabel("|x_k - x*| (log scale)")
    ax.set_xlim(0, 42)
    ax.set_ylim(1e-16, 5)
    ax.grid(True, linestyle="--", alpha=0.35)

    # Panel 2: Total function+derivative evaluations across 4 regimes
    ax = axes[1]
    rkeys = list(regimes.keys())
    x = np.arange(len(rkeys))
    w = 0.15
    for idx, sname in enumerate(solvers):
        vals = []
        for rk in rkeys:
            v = results["regimes"][rk][sname]["evals_median"]
            vals.append(v if v is not None else 0.0)
        offset = (idx - 2) * w
        bars = ax.bar(x + offset, vals, width=w, color=colors[sname], label=sname, alpha=0.9)
        for bi, rk in enumerate(rkeys):
            d = results["regimes"][rk][sname]
            if d["converged"] < d["trials"]:
                ax.text(x[bi] + offset, max(vals[bi], 2) + 2, f"{d['converged']}/{d['trials']}", ha="center", va="bottom", fontsize=7.5, color="#b91c1c", fontweight="bold")
    ax.set_title("B. Total Eval Cost (f + f' + f'') to 1e-12", fontweight="bold", pad=10)
    ax.set_xticks(x)
    ax.set_xticklabels([regimes[rk]["label"] for rk in rkeys], fontsize=8.5)
    ax.set_ylabel("Median Total Evaluations")
    ax.set_ylim(0, 95)
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)

    # Panel 3: Success rate & median runtime on Inflection Trap vs Multiplicity-3
    ax = axes[2]
    r_sub = ["smooth_transcendental", "triple_root", "inflection_trap", "steep_poly"]
    r_short = ["Smooth", "Triple", "Inflection", "Poly-5"]
    x2 = np.arange(len(r_sub))
    for idx, sname in enumerate(solvers):
        rates = [100.0 * results["regimes"][rk][sname]["converged"] / results["regimes"][rk][sname]["trials"] for rk in r_sub]
        ax.plot(x2, rates, marker=markers[sname], color=colors[sname], linewidth=2.0, markersize=6.5, label=sname, alpha=0.9)
    ax.set_title("C. Global Convergence Rate Across Regimes", fontweight="bold", pad=10)
    ax.set_xticks(x2)
    ax.set_xticklabels(r_short)
    ax.set_ylabel("Convergence Success Rate (%)")
    ax.set_ylim(-5, 112)
    ax.grid(True, linestyle="--", alpha=0.35)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.96), fontsize=9.5)
    fig.savefig(out_dir / "rootfinding_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    run_all()
