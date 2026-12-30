"""Run P01 Dense Linear Direct Solvers benchmark (single-threaded)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

from solvers import (
    make_spd_matrix,
    solve_cholesky,
    solve_lu_pp,
    solve_qr_cgs,
    solve_qr_householder,
    solve_qr_mgs,
    solve_scipy,
)


def power_law_fit(ns: list[int], times: list[float]) -> dict:
    x = np.log(np.asarray(ns, dtype=np.float64))
    y = np.log(np.asarray(times, dtype=np.float64))
    res = stats.linregress(x, y)
    t_crit = float(stats.t.ppf(0.975, df=len(ns) - 2))
    return {
        "slope": round(float(res.slope), 3),
        "ci95": round(t_crit * float(res.stderr), 3),
        "r2": round(float(res.rvalue ** 2), 4),
    }


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    conds = [1e1, 1e3, 1e5, 1e7, 1e9, 1e11]
    n_cond = 48
    seeds = 5

    methods = ["LU-PP", "Cholesky", "Householder QR", "MGS QR", "CGS QR", "SciPy LAPACK"]
    fwd_err = {m: [] for m in methods}
    bwd_err = {m: [] for m in methods}
    orth_loss = {m: [] for m in ["Householder QR", "MGS QR", "CGS QR"]}

    for cond in conds:
        f_vals = {m: [] for m in methods}
        b_vals = {m: [] for m in methods}
        o_vals = {m: [] for m in orth_loss}
        for s in range(seeds):
            rng = np.random.default_rng(1901 + s)
            A = make_spd_matrix(n_cond, cond, rng)
            x_true = rng.standard_normal(n_cond)
            b = A @ x_true
            norm_A = float(np.linalg.norm(A, 2))
            norm_x = float(np.linalg.norm(x_true, 2))

            for m in methods:
                try:
                    if m == "LU-PP":
                        x = solve_lu_pp(A, b)
                    elif m == "Cholesky":
                        x = solve_cholesky(A, b)
                    elif m == "Householder QR":
                        x, oe = solve_qr_householder(A, b)
                        o_vals[m].append(oe)
                    elif m == "MGS QR":
                        x, oe = solve_qr_mgs(A, b)
                        o_vals[m].append(oe)
                    elif m == "CGS QR":
                        x, oe = solve_qr_cgs(A, b)
                        o_vals[m].append(oe)
                    else:
                        x = solve_scipy(A, b)
                    fe = float(np.linalg.norm(x - x_true, 2) / norm_x)
                    be = float(np.linalg.norm(A @ x - b, 2) / (norm_A * float(np.linalg.norm(x, 2)) + 1e-300))
                except np.linalg.LinAlgError:
                    fe, be = float("nan"), float("nan")
                f_vals[m].append(fe)
                b_vals[m].append(be)

        for m in methods:
            fwd_err[m].append(float(np.nanmedian(f_vals[m])))
            bwd_err[m].append(float(np.nanmedian(b_vals[m])))
        for m in orth_loss:
            orth_loss[m].append(float(np.nanmedian(o_vals[m])))

    # Scaling benchmark
    ns = [24, 36, 48, 72, 96]
    scale_methods = ["LU-PP", "Cholesky", "Householder QR", "MGS QR", "SciPy LAPACK"]
    scale_med = {m: [] for m in scale_methods}
    for n in ns:
        rng = np.random.default_rng(2901 + n)
        A = make_spd_matrix(n, 1e3, rng)
        b = rng.standard_normal(n)
        for m in scale_methods:
            ts = []
            for _ in range(5):
                t0 = time.perf_counter()
                if m == "LU-PP":
                    solve_lu_pp(A, b)
                elif m == "Cholesky":
                    solve_cholesky(A, b)
                elif m == "Householder QR":
                    solve_qr_householder(A, b)
                elif m == "MGS QR":
                    solve_qr_mgs(A, b)
                else:
                    solve_scipy(A, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scale_med[m].append(float(np.median(ts)))

    power_laws = {m: power_law_fit(ns, scale_med[m]) for m in scale_methods}

    metrics = {
        "n_cond": n_cond,
        "seeds": seeds,
        "conds": conds,
        "forward_error": fwd_err,
        "backward_error": bwd_err,
        "orthogonality_loss": orth_loss,
        "scale_ns": ns,
        "scale_median_ms": scale_med,
        "power_law": power_laws,
    }
    (out_dir / "linear_solvers_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel publication figure
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    colors = {
        "LU-PP": "#1f77b4",
        "Cholesky": "#2ca02c",
        "Householder QR": "#d62728",
        "MGS QR": "#ff7f0e",
        "CGS QR": "#9467bd",
        "SciPy LAPACK": "#111111",
    }
    markers = {"LU-PP": "o", "Cholesky": "s", "Householder QR": "^", "MGS QR": "D", "CGS QR": "v", "SciPy LAPACK": "x"}

    # Panel A: Forward Error vs Condition Number
    ax = axes[0]
    for m in methods:
        ax.loglog(conds, fwd_err[m], marker=markers[m], color=colors[m], lw=1.8, ms=5.5, label=m)
    ax.loglog(conds, [c * 1e-16 for c in conds], "--", color="#666666", lw=1.2, label=r"$\kappa \cdot \epsilon_{\mathrm{mach}}$")
    ax.set_title("A. Forward Relative Error vs κ(A) (n=48)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Condition Number κ₂(A)")
    ax.set_ylabel("Median ||x - x*||₂ / ||x*||₂")
    ax.grid(True, which="both", alpha=0.25)

    # Panel B: Orthogonality Loss ||Q^T Q - I||_F
    ax = axes[1]
    for m in ["Householder QR", "MGS QR", "CGS QR"]:
        ax.loglog(conds, orth_loss[m], marker=markers[m], color=colors[m], lw=2.0, ms=6, label=m)
    ax.set_title("B. QR Orthogonality Loss ||QᵀQ - I||_F", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Condition Number κ₂(A)")
    ax.set_ylabel("Median ||QᵀQ - I||_F")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel C: Runtime Scaling
    ax = axes[2]
    for m in scale_methods:
        pl = power_laws[m]
        ax.loglog(ns, scale_med[m], marker=markers[m], color=colors[m], lw=1.8, ms=5.5,
                  label=f"{m} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
    ax.set_title("C. Single-Threaded Runtime Scaling (κ=10³)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Matrix Dimension n")
    ax.set_ylabel("Median Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="upper left", fontsize=7.8, frameon=True)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=7, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Dense Linear Direct Solvers: Stability, Orthogonality & Scaling (Batch g19y P01)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.08, 1.0, 0.94])
    fig.savefig(out_dir / "linear_solvers_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    main()
