"""Run P01 Dense Linear Direct Solvers benchmark (V2 — uncontaminated QR timing, warmup, IQR, non-SPD check, clean layout)."""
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
from matplotlib.ticker import NullFormatter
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
    seeds = 6

    methods = ["LU-PP", "Cholesky", "Householder QR", "MGS QR", "CGS QR", "SciPy LAPACK"]
    fwd_med, fwd_p25, fwd_p75 = ({m: [] for m in methods} for _ in range(3))
    bwd_med = {m: [] for m in methods}
    orth_med = {m: [] for m in ["Householder QR", "MGS QR", "CGS QR"]}

    for cond in conds:
        f_vals = {m: [] for m in methods}
        b_vals = {m: [] for m in methods}
        o_vals = {m: [] for m in orth_med}
        for s in range(seeds):
            rng = np.random.default_rng(1901 + s)
            A = make_spd_matrix(n_cond, cond, rng)
            x_true = rng.standard_normal(n_cond)
            b = A @ x_true
            norm_A = float(np.linalg.norm(A, 2))
            norm_x = float(np.linalg.norm(x_true, 2))

            for m in methods:
                if m == "LU-PP":
                    x = solve_lu_pp(A, b)
                elif m == "Cholesky":
                    x = solve_cholesky(A, b)
                elif m == "Householder QR":
                    x, oe = solve_qr_householder(A, b, compute_orth=True)
                    o_vals[m].append(oe)
                elif m == "MGS QR":
                    x, oe = solve_qr_mgs(A, b, compute_orth=True)
                    o_vals[m].append(oe)
                elif m == "CGS QR":
                    x, oe = solve_qr_cgs(A, b, compute_orth=True)
                    o_vals[m].append(oe)
                else:
                    x = solve_scipy(A, b)
                f_vals[m].append(float(np.linalg.norm(x - x_true, 2) / norm_x))
                b_vals[m].append(float(np.linalg.norm(A @ x - b, 2) / (norm_A * float(np.linalg.norm(x, 2)) + 1e-300)))

        for m in methods:
            fwd_med[m].append(float(np.median(f_vals[m])))
            fwd_p25[m].append(float(np.percentile(f_vals[m], 25)))
            fwd_p75[m].append(float(np.percentile(f_vals[m], 75)))
            bwd_med[m].append(float(np.median(b_vals[m])))
        for m in orth_med:
            orth_med[m].append(float(np.median(o_vals[m])))

    # Non-SPD symmetric indefinite validity check
    rng_ind = np.random.default_rng(777)
    G = rng_ind.standard_normal((32, 32))
    A_ind = 0.5 * (G + G.T)
    x_ind = rng_ind.standard_normal(32)
    b_ind = A_ind @ x_ind
    indef_check = {
        "LU-PP_err": float(np.linalg.norm(solve_lu_pp(A_ind, b_ind) - x_ind) / np.linalg.norm(x_ind)),
        "Householder_QR_err": float(np.linalg.norm(solve_qr_householder(A_ind, b_ind) - x_ind) / np.linalg.norm(x_ind)),
        "Cholesky_rejected": False,
    }
    try:
        solve_cholesky(A_ind, b_ind)
    except np.linalg.LinAlgError:
        indef_check["Cholesky_rejected"] = True

    # Scaling benchmark (uncontaminated implicit QR + vectorized Cholesky, with warmup)
    ns = [24, 36, 48, 72, 96]
    scale_methods = ["LU-PP", "Cholesky", "Householder QR", "MGS QR", "SciPy LAPACK"]
    scale_med, scale_p25, scale_p75 = ({m: [] for m in scale_methods} for _ in range(3))
    for n in ns:
        rng = np.random.default_rng(2901 + n)
        A = make_spd_matrix(n, 1e3, rng)
        b = rng.standard_normal(n)
        for m in scale_methods:
            fn = {
                "LU-PP": solve_lu_pp,
                "Cholesky": solve_cholesky,
                "Householder QR": solve_qr_householder,
                "MGS QR": solve_qr_mgs,
                "SciPy LAPACK": solve_scipy,
            }[m]
            fn(A, b)  # warmup
            ts = []
            for _ in range(7):
                t0 = time.perf_counter()
                fn(A, b)
                ts.append((time.perf_counter() - t0) * 1000.0)
            scale_med[m].append(float(np.median(ts)))
            scale_p25[m].append(float(np.percentile(ts, 25)))
            scale_p75[m].append(float(np.percentile(ts, 75)))

    power_laws = {m: power_law_fit(ns, scale_med[m]) for m in scale_methods}

    metrics = {
        "n_cond": n_cond,
        "seeds": seeds,
        "conds": conds,
        "forward_error": fwd_med,
        "forward_error_p25": fwd_p25,
        "forward_error_p75": fwd_p75,
        "backward_error": bwd_med,
        "orthogonality_loss": orth_med,
        "indefinite_check": indef_check,
        "scale_ns": ns,
        "scale_median_ms": scale_med,
        "scale_p25_ms": scale_p25,
        "scale_p75_ms": scale_p75,
        "power_law": power_laws,
    }
    (out_dir / "linear_solvers_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel V2 figure (zero legend occlusion, explicit ticks, mathtext, IQR bands)
    fig, axes = plt.subplots(1, 3, figsize=(15.8, 5.1), dpi=160)
    colors = {
        "LU-PP": "#1f77b4",
        "Cholesky": "#2ca02c",
        "Householder QR": "#d62728",
        "MGS QR": "#ff7f0e",
        "CGS QR": "#9467bd",
        "SciPy LAPACK": "#111111",
    }
    markers = {"LU-PP": "o", "Cholesky": "s", "Householder QR": "^", "MGS QR": "D", "CGS QR": "v", "SciPy LAPACK": "x"}

    ax = axes[0]
    for m in methods:
        ax.loglog(conds, fwd_med[m], marker=markers[m], color=colors[m], lw=1.8, ms=5.5, label=m)
        ax.fill_between(conds, fwd_p25[m], fwd_p75[m], color=colors[m], alpha=0.12)
    ax.loglog(conds, [c * 1e-16 for c in conds], "--", color="#666666", lw=1.2, label=r"$\kappa \cdot \epsilon_{\mathrm{mach}}$")
    ax.set_title(r"A. Forward Error vs $\kappa_2(A)$ (n=48, IQR)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Condition Number $\kappa_2(A)$")
    ax.set_ylabel(r"Median $\|x - x^*\|_2 / \|x^*\|_2$")
    ax.grid(True, which="both", alpha=0.25)

    ax = axes[1]
    for m in ["Householder QR", "MGS QR", "CGS QR"]:
        ax.loglog(conds, orth_med[m], marker=markers[m], color=colors[m], lw=2.0, ms=6, label=m)
    ax.set_title(r"B. QR Orthogonality Loss $\|Q^T Q - I\|_F$", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Condition Number $\kappa_2(A)$")
    ax.set_ylabel(r"Median $\|Q^T Q - I\|_F$")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    ax = axes[2]
    for m in scale_methods:
        pl = power_laws[m]
        ax.loglog(ns, scale_med[m], marker=markers[m], color=colors[m], lw=1.8, ms=5.5,
                  label=f"{m} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(n) for n in ns])
    ax.set_ylim(0.01, 45.0)
    ax.set_title(r"C. Runtime Scaling (Implicit QR & Vec Cholesky)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Matrix Dimension n")
    ax.set_ylabel("Median Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(loc="upper left", fontsize=7.6, frameon=True)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=7, fontsize=8.5, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Dense Linear Direct Solvers: Stability, Orthogonality & Scaling (Batch g19y P01 V2)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.09, 1.0, 0.94])
    fig.savefig(out_dir / "linear_solvers_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    main()
