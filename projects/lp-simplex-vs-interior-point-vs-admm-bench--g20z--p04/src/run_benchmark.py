"""Linear Programming Solvers Benchmark (Batch g20z P04)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lp_solvers import generate_feasible_lp, solve_highs, solve_primal_dual_ipm, solve_admm_lp, solve_two_phase_simplex


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    dims = [(10, 25), (20, 50), (30, 75), (40, 100)]
    solvers = [
        ("Two-Phase Simplex", solve_two_phase_simplex),
        ("Primal-Dual IPM", solve_primal_dual_ipm),
        ("ADMM", solve_admm_lp),
        ("SciPy HiGHS", solve_highs),
    ]
    seeds = 5
    scale_ms = {k: [] for k, _ in solvers}
    rel_obj_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    feas_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}

    for m, n in dims:
        for name, fn in solvers:
            ts, errs, f_errs = [], [], []
            for s in range(seeds):
                c, A, b = generate_feasible_lp(m, n, seed=600 + m * 10 + s, ill_cond=False)
                ref = solve_highs(c, A, b)
                t0 = time.perf_counter()
                out = fn(c, A, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
                if name != "SciPy HiGHS":
                    errs.append(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0))
                    f_errs.append(float(np.linalg.norm(A @ out["x"] - b) / max(np.linalg.norm(b), 1.0)))
            scale_ms[name].append(float(np.median(ts)))
            if name != "SciPy HiGHS":
                rel_obj_err[name].append(float(np.median(errs)))
                feas_err[name].append(float(np.median(f_errs)))

    # Ill-conditioned LP (m=25, n=60)
    ill_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    ill_ms = {k: [] for k, _ in solvers}
    for s in range(seeds):
        c, A, b = generate_feasible_lp(25, 60, seed=900 + s, ill_cond=True)
        ref = solve_highs(c, A, b)
        for name, fn in solvers:
            t0 = time.perf_counter()
            out = fn(c, A, b)
            ill_ms[name].append((time.perf_counter() - t0) * 1000.0)
            if name != "SciPy HiGHS":
                ill_err[name].append(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0))

    metrics = {
        "dims": [f"{m}x{n}" for m, n in dims],
        "ns": [n for _, n in dims],
        "scale_ms": scale_ms,
        "rel_obj_err": rel_obj_err,
        "feas_err": feas_err,
        "ill_cond_err_med": {k: float(np.median(v)) for k, v in ill_err.items()},
        "ill_cond_ms_med": {k: float(np.median(v)) for k, v in ill_ms.items()},
    }
    (out_dir / "lp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    colors = {"Two-Phase Simplex": "#1f77b4", "Primal-Dual IPM": "#2ca02c", "ADMM": "#ff7f0e", "SciPy HiGHS": "#111111"}
    ns = [n for _, n in dims]

    ax = axes[0]
    for k, vals in scale_ms.items():
        ax.semilogy(ns, vals, marker="o", linewidth=2, color=colors[k], label=k)
    ax.set_title("A. Runtime Scaling (Well-Conditioned LP)", fontweight="bold")
    ax.set_xlabel("Variables n (m = 0.4n)")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1]
    for k, vals in rel_obj_err.items():
        ax.semilogy(ns, np.maximum(vals, 1e-16), marker="s", linewidth=2, color=colors[k], label=k)
    ax.set_title("B. Relative Objective Error vs HiGHS", fontweight="bold")
    ax.set_xlabel("Variables n")
    ax.set_ylabel("|f − f*| / max(|f*|, 1)")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[2]
    names = list(ill_err.keys())
    vals = [max(metrics["ill_cond_err_med"][k], 1e-16) for k in names]
    bars = ax.bar(names, vals, color=[colors[k] for k in names], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("C. Ill-Conditioned LP Error (κ~10³, 25×60)", fontweight="bold")
    ax.set_ylabel("Median Relative Obj Error (Log)")
    ax.set_ylim(1e-17, 1e1)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 2.5, f"{v:.1e}", ha="center", va="bottom", fontsize=8.5)
    ax.grid(True, which="both", axis="y", alpha=0.25)

    fig.suptitle("Linear Programming Solvers: Simplex vs Primal-Dual IPM vs ADMM vs HiGHS (Batch g20z P04)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "lp_benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V1 benchmark complete.")


if __name__ == "__main__":
    main()
