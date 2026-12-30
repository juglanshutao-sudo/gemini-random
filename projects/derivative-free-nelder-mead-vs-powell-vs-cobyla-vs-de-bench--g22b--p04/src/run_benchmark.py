#!/usr/bin/env python3
"""Benchmark runner for Derivative-Free Optimizers (P04)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dfo_bench import rastrigin, rosenbrock, run_dfo_solver, sphere_noisy


def stats(vals):
    a = np.asarray(vals, dtype=np.float64)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    methods = [
        ("Nelder-Mead", "#2563eb"),
        ("Powell", "#16a34a"),
        ("COBYLA", "#64748b"),
        ("Diff-Evol", "#ea580c"),
    ]
    seeds = list(range(10))

    # Panel A: 4D Rosenbrock vs Rastrigin vs Noisy Sphere (maxfev=2500)
    problems = [
        ("rosenbrock_4d", "Rosenbrock (4D)", lambda s: rosenbrock),
        ("rastrigin_4d", "Rastrigin (4D)", lambda s: rastrigin),
        ("noisy_sphere_4d", "Noisy Sphere (4D)", lambda s: (lambda x, r=np.random.default_rng(s): sphere_noisy(x, 1e-3, r))),
    ]
    prob_res = {pk: {} for pk, _, _ in problems}
    for pk, _, fn_factory in problems:
        for m, _ in methods:
            funs, fevs = [], []
            for s in seeds:
                out = run_dfo_solver(m, fn_factory(s), dim=4, seed=s, maxfev=2500)
                funs.append(max(out["fun"], 1e-12))
                fevs.append(out["fev"])
            prob_res[pk][m] = {"fun": stats(funs), "fev": stats(fevs)}

    # Panel B: Dimension scaling on Rosenbrock (d=2,4,6,8)
    dims = [2, 4, 6, 8]
    dim_fun = {m: {"med": [], "p25": [], "p75": []} for m, _ in methods}
    for d in dims:
        for m, _ in methods:
            funs = [max(run_dfo_solver(m, rosenbrock, dim=d, seed=100 + s, maxfev=3000)["fun"], 1e-12) for s in seeds]
            st = stats(funs)
            for k in ("med", "p25", "p75"):
                dim_fun[m][k].append(st[k])

    (out_dir / "dfo_metrics.json").write_text(json.dumps({
        "prob_res": prob_res, "dims": dims, "dim_fun": dim_fun
    }, indent=2))

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.8))
    fig.suptitle("Derivative-Free Optimization: Nelder-Mead vs Powell vs COBYLA vs Differential Evolution (g22b P04)", fontsize=12, fontweight="bold", y=0.98)

    ax = axes[0]
    x = np.arange(len(problems))
    offs = np.linspace(-0.24, 0.24, len(methods))
    for mi, (m, col) in enumerate(methods):
        meds = [prob_res[pk][m]["fun"]["med"] for pk, _, _ in problems]
        lo = [max(0.0, prob_res[pk][m]["fun"]["med"] - prob_res[pk][m]["fun"]["p25"]) for pk, _, _ in problems]
        hi = [max(0.0, prob_res[pk][m]["fun"]["p75"] - prob_res[pk][m]["fun"]["med"]) for pk, _, _ in problems]
        ax.errorbar(x + offs[mi], meds, yerr=[lo, hi], fmt="o", markersize=7, color=col, capsize=3, lw=1.4, label=m)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl, _ in problems], fontsize=9)
    ax.set_ylabel("Final Objective Gap (Log, IQR)")
    ax.set_title("A. 4D Landscape Accuracy (budget=2500 fev)", fontweight="bold")
    ax.grid(True, which="both", axis="y", alpha=0.2)

    ax = axes[1]
    for m, col in methods:
        ax.plot(dims, dim_fun[m]["med"], "s-", color=col, lw=2.0, label=m)
        ax.fill_between(dims, dim_fun[m]["p25"], dim_fun[m]["p75"], color=col, alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Dimension d")
    ax.set_ylabel("Final Rosenbrock Value (Log, IQR)")
    ax.set_title("B. Dimension Scaling on Rosenbrock (3000 fev)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    ax = axes[2]
    ys = np.arange(len(methods))
    for yi, (m, col) in enumerate(methods):
        st = prob_res["rosenbrock_4d"][m]["fev"]
        ax.errorbar(st["med"], yi, xerr=[[st["med"] - st["p25"]], [st["p75"] - st["med"]]], fmt="D", markersize=7, color=col, ecolor="#0f172a", capsize=4, lw=1.5)
        ax.text(st["p75"] + 60, yi, f"{st['med']:.0f} fev", va="center", fontsize=8.5, fontweight="bold")
    ax.set_yticks(ys)
    ax.set_yticklabels([m for m, _ in methods])
    ax.set_xlim(0, 3200)
    ax.set_xlabel("Function Evaluations Used (4D Rosenbrock)")
    ax.set_title("C. Evaluation Budget Consumption", fontweight="bold")
    ax.grid(axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), fontsize=9.2, frameon=True)
    fig.tight_layout(rect=[0, 0.08, 1, 0.93])
    fig.savefig(out_dir / "dfo_benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V1 complete")


if __name__ == "__main__":
    main()
