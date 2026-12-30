"""Convex QP Solvers Benchmark (Batch g21a P04 V1)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qp_solvers import generate_box_qp, solve_scipy_slsqp, solve_qp_fista, solve_qp_admm, solve_qp_ipm


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    kappas = [10.0, 100.0, 1000.0, 10000.0]
    solvers = [
        ("Primal-Dual IPM", solve_qp_ipm),
        ("OSQP-style ADMM", solve_qp_admm),
        ("FISTA (Accel PG)", solve_qp_fista),
        ("SciPy L-BFGS-B", solve_scipy_slsqp),
    ]
    seeds = 6
    k_ms = {k: [] for k, _ in solvers}
    k_err = {k: [] for k, _ in solvers if k != "SciPy L-BFGS-B"}

    for kap in kappas:
        qps = [generate_box_qp(50, 700 + int(kap) + s, kappa=kap) for s in range(seeds)]
        refs = [solve_scipy_slsqp(*qp) for qp in qps]
        for name, fn in solvers:
            ts, errs = [], []
            for qp, ref in zip(qps, refs):
                t0 = time.perf_counter()
                out = fn(*qp)
                ts.append((time.perf_counter() - t0) * 1000.0)
                if name != "SciPy L-BFGS-B":
                    errs.append(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0))
            k_ms[name].append(float(np.median(ts)))
            if name != "SciPy L-BFGS-B":
                k_err[name].append(float(np.median(errs)))

    # Panel C: Dimension scaling at kappa=100
    ns = [20, 40, 60, 80, 100]
    n_ms = {k: [] for k, _ in solvers}
    for n in ns:
        qps = [generate_box_qp(n, 800 + n + s, kappa=100.0) for s in range(5)]
        for name, fn in solvers:
            ts = []
            for qp in qps:
                t0 = time.perf_counter()
                fn(*qp)
                ts.append((time.perf_counter() - t0) * 1000.0)
            n_ms[name].append(float(np.median(ts)))

    metrics = {"kappas": kappas, "kappa_ms": k_ms, "kappa_rel_err": k_err, "ns": ns, "scale_ms": n_ms}
    (out_dir / "qp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.8, 4.9), dpi=150)
    colors = {"Primal-Dual IPM": "#2ca02c", "OSQP-style ADMM": "#ff7f0e", "FISTA (Accel PG)": "#1f77b4", "SciPy L-BFGS-B": "#111111"}

    ax = axes[0]
    for k, vals in k_ms.items():
        ax.loglog(kappas, vals, marker="o", linewidth=2, color=colors[k], label=k)
    ax.set_title("A. Runtime vs Condition Number κ (n=50)", fontweight="bold")
    ax.set_xlabel("Hessian Condition Number κ")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1]
    for k, vals in k_err.items():
        ax.loglog(kappas, np.maximum(vals, 1e-16), marker="s", linewidth=2, color=colors[k], label=k)
    ax.set_title("B. Relative Obj Error vs L-BFGS-B", fontweight="bold")
    ax.set_xlabel("Hessian Condition Number κ")
    ax.set_ylabel("|f − f*| / max(|f*|, 1)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[2]
    for k, vals in n_ms.items():
        ax.semilogy(ns, vals, marker="^", linewidth=2, color=colors[k], label=k)
    ax.set_title("C. Dimension Scaling (κ=100)", fontweight="bold")
    ax.set_xlabel("Variables n")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Convex Box-QP Solvers: Primal-Dual IPM vs OSQP-ADMM vs FISTA vs L-BFGS-B (Batch g21a P04)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "qp_benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V1 benchmark complete.")


if __name__ == "__main__":
    main()
