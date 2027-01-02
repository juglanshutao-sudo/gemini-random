"""Linear Programming Solvers Benchmark (Batch g20z P04 V2)."""
from __future__ import annotations

import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lp_solvers import (
    generate_feasible_lp,
    solve_highs,
    solve_primal_dual_ipm,
    solve_admm_lp,
    solve_two_phase_simplex,
)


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
    seeds = 10
    scale_ms = {k: [] for k, _ in solvers}
    scale_p25 = {k: [] for k, _ in solvers}
    scale_p75 = {k: [] for k, _ in solvers}
    rel_obj_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    rel_obj_p25 = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    rel_obj_p75 = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    feas_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    conv_rate = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}

    for m, n in dims:
        lps = [generate_feasible_lp(m, n, seed=600 + m * 10 + s, ill_cond=False) for s in range(seeds)]
        refs = [solve_highs(c, A, b) for c, A, b in lps]
        for name, fn in solvers:
            ts, errs, f_errs, succ = [], [], [], 0
            for (c, A, b), ref in zip(lps, refs):
                t0 = time.perf_counter()
                out = fn(c, A, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
                if name != "SciPy HiGHS":
                    if out["success"]:
                        succ += 1
                    errs.append(abs(out["obj"] - ref["obj"]) / max(abs(ref["obj"]), 1.0))
                    f_errs.append(float(np.linalg.norm(A @ out["x"] - b) / max(np.linalg.norm(b), 1.0)))
            scale_ms[name].append(float(np.median(ts)))
            scale_p25[name].append(float(np.percentile(ts, 25)))
            scale_p75[name].append(float(np.percentile(ts, 75)))
            if name != "SciPy HiGHS":
                rel_obj_err[name].append(float(np.median(errs)))
                rel_obj_p25[name].append(float(np.percentile(errs, 25)))
                rel_obj_p75[name].append(float(np.percentile(errs, 75)))
                feas_err[name].append(float(np.median(f_errs)))
                conv_rate[name].append(float(succ / seeds))

    # True SVD ill-conditioned LP (kappa = 10^4, m=25, n=60)
    ill_err = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
    ill_feas = {k: [] for k, _ in solvers if k != "SciPy HiGHS"}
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
                ill_feas[name].append(float(np.linalg.norm(A @ out["x"] - b) / max(np.linalg.norm(b), 1.0)))

    metrics = {
        "seeds": seeds,
        "dims": [f"{m}x{n}" for m, n in dims],
        "ns": [n for _, n in dims],
        "scale_ms": scale_ms,
        "scale_p25": scale_p25,
        "scale_p75": scale_p75,
        "rel_obj_err": rel_obj_err,
        "feas_err": feas_err,
        "conv_rate": conv_rate,
        "ill_cond_kappa": 10000.0,
        "ill_cond_err_med": {k: float(np.median(v)) for k, v in ill_err.items()},
        "ill_cond_feas_med": {k: float(np.median(v)) for k, v in ill_feas.items()},
        "ill_cond_ms_med": {k: float(np.median(v)) for k, v in ill_ms.items()},
    }
    (out_dir / "lp_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.1), dpi=150)
    colors = {"Two-Phase Simplex": "#1f77b4", "Primal-Dual IPM": "#2ca02c", "ADMM": "#ff7f0e", "SciPy HiGHS": "#111111"}
    ns = [n for _, n in dims]

    ax = axes[0]
    for k, vals in scale_ms.items():
        ax.semilogy(ns, vals, marker="o", linewidth=2, color=colors[k], label=k)
        ax.fill_between(ns, scale_p25[k], scale_p75[k], color=colors[k], alpha=0.14)
    ax.set_title(f"A. Runtime Scaling (Well-Cond, IQR, n={seeds})", fontweight="bold")
    ax.set_xlabel("Variables n (m = 0.4n)")
    ax.set_ylabel("Median Runtime (ms, Log)")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1]
    for k, vals in rel_obj_err.items():
        lo = np.maximum(rel_obj_p25[k], 1e-16)
        hi = np.maximum(rel_obj_p75[k], 1e-16)
        ax.semilogy(ns, np.maximum(vals, 1e-16), marker="s", linewidth=2, color=colors[k], label=k)
        ax.fill_between(ns, lo, hi, color=colors[k], alpha=0.14)
    ax.set_title(f"B. Relative Obj Error vs HiGHS (IQR, n={seeds})", fontweight="bold")
    ax.set_xlabel("Variables n")
    ax.set_ylabel("|f − f*| / max(|f*|, 1)")
    ax.set_ylim(1e-16, 1e0)
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[2]
    names = list(ill_err.keys())
    vals = [max(metrics["ill_cond_err_med"][k], 1e-16) for k in names]
    fvals = [metrics["ill_cond_feas_med"][k] for k in names]
    bars = ax.bar(names, vals, color=[colors[k] for k in names], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("C. Spectral Ill-Cond LP (κ=10⁴, 25×60)", fontweight="bold")
    ax.set_ylabel("Median Relative Obj Error (Log)")
    ax.set_ylim(1e-16, max(1e0, max(vals) * 30.0))
    for b, v, fv in zip(bars, vals, fvals):
        ax.text(b.get_x() + b.get_width() / 2, v * 2.2, f"{v:.1e}\n(feas {fv:.1e})", ha="center", va="bottom", fontsize=7.8)
    ax.grid(True, which="both", axis="y", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.8, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Linear Programming Solvers: Simplex vs Primal-Dual IPM vs ADMM vs HiGHS (Batch g20z P04 V2)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(out_dir / "lp_benchmark.png", dpi=150)
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    main()
