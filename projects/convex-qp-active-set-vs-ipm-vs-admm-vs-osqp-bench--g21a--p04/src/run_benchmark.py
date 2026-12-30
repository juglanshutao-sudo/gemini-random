#!/usr/bin/env python3
"""Benchmark runner & V2 chart generator for Convex Box-QP solvers (P04)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from qp_solvers import (
    generate_box_qp,
    solve_qp_admm,
    solve_qp_fista,
    solve_qp_ipm,
    solve_scipy_lbfgsb,
)


def stats(vals: list[float]) -> dict:
    a = np.asarray(vals, dtype=np.float64)
    return {"med": float(np.median(a)), "p25": float(np.percentile(a, 25)), "p75": float(np.percentile(a, 75))}


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    solvers = [
        ("Primal-Dual IPM", solve_qp_ipm, "#16a34a"),
        ("OSQP-style ADMM", solve_qp_admm, "#ea580c"),
        ("FISTA (Restart)", solve_qp_fista, "#2563eb"),
        ("SciPy L-BFGS-B", solve_scipy_lbfgsb, "#0f172a"),
    ]

    kappas = [10, 100, 1000, 10000]
    seeds = list(range(10))  # 10 seeds
    k_ms = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in solvers}
    k_kkt = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in solvers}
    k_conv = {name: [] for name, _, _ in solvers}

    for kap in kappas:
        for name, fn, _ in solvers:
            ts, kkts, oks = [], [], []
            for s in seeds:
                Q, c, lb, ub = generate_box_qp(50, float(kap), seed=s)
                t0 = time.perf_counter()
                out = fn(Q, c, lb, ub)
                ts.append((time.perf_counter() - t0) * 1000.0)
                kkts.append(max(out["kkt"], 1e-16))
                oks.append(1.0 if out["success"] else 0.0)
            stm, stk = stats(ts), stats(kkts)
            for key in ("med", "p25", "p75"):
                k_ms[name][key].append(stm[key])
                k_kkt[name][key].append(stk[key])
            k_conv[name].append(float(np.mean(oks)))

    ns = [20, 40, 60, 80, 100]
    n_ms = {name: {"med": [], "p25": [], "p75": []} for name, _, _ in solvers}
    for n in ns:
        for name, fn, _ in solvers:
            ts = []
            for s in range(8):
                Q, c, lb, ub = generate_box_qp(n, 100.0, seed=100 + s)
                t0 = time.perf_counter()
                fn(Q, c, lb, ub)
                ts.append((time.perf_counter() - t0) * 1000.0)
            st = stats(ts)
            for key in ("med", "p25", "p75"):
                n_ms[name][key].append(st[key])

    metrics = {
        "kappas": kappas,
        "seeds_kappa": len(seeds),
        "k_ms": k_ms,
        "k_kkt": k_kkt,
        "k_conv": k_conv,
        "ns": ns,
        "n_ms": n_ms,
    }
    (out_dir / "qp_metrics.json").write_text(json.dumps(metrics, indent=2))

    # Plot V2 with readable log ticks, IQR bands, and direct KKT residual
    plt.rcParams.update({"font.size": 10})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 4.9))
    fig.suptitle(
        "Convex Box-QP V2: Primal-Dual IPM vs OSQP-style ADMM vs Restart-FISTA vs SciPy L-BFGS-B (Batch g21a P04)",
        fontsize=12.0, fontweight="bold", y=0.98,
    )

    def fmt_ms(ax):
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20, 50]))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.grid(True, which="both", alpha=0.2)

    ax = axes[0]
    for name, _, col in solvers:
        ax.plot(kappas, k_ms[name]["med"], "o-", color=col, lw=2.0, label=name)
        ax.fill_between(kappas, k_ms[name]["p25"], k_ms[name]["p75"], color=col, alpha=0.14)
    ax.set_xscale("log")
    fmt_ms(ax)
    ax.set_xlabel("Hessian Condition Number κ")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("A. Runtime vs Condition Number κ (n=50, 10 seeds)", fontweight="bold")

    ax = axes[1]
    for name, _, col in solvers:
        ax.plot(kappas, k_kkt[name]["med"], "s-", color=col, lw=2.0, label=name)
        ax.fill_between(kappas, k_kkt[name]["p25"], k_kkt[name]["p75"], color=col, alpha=0.14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Hessian Condition Number κ")
    ax.set_ylabel("Normalized KKT Residual (Log, IQR)")
    ax.set_title("B. Direct KKT Residual (Non-Circular)", fontweight="bold")
    ax.grid(True, which="both", alpha=0.2)

    ax = axes[2]
    for name, _, col in solvers:
        ax.plot(ns, n_ms[name]["med"], "^-", color=col, lw=2.0, label=name)
        ax.fill_between(ns, n_ms[name]["p25"], n_ms[name]["p75"], color=col, alpha=0.14)
    fmt_ms(ax)
    ax.set_xlabel("Variables n")
    ax.set_ylabel("Median Runtime (ms, Log, IQR)")
    ax.set_title("C. Dimension Scaling (κ=100, 8 seeds)", fontweight="bold")

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.01), fontsize=9.2, frameon=True)
    fig.tight_layout(rect=[0, 0.07, 1, 0.93])
    fig.savefig(out_dir / "qp_benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V2 complete")


if __name__ == "__main__":
    main()
