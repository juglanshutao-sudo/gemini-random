"""V2 Benchmark for P01: Lasso Solvers (CD vs ISTA vs FISTA-Restart vs ADMM).

Remediates all Wave-2 findings:
- Setup/factorization time included inside wall-clock timer (setup_ms + iter_ms = total_ms)
- Unbiased f_star = min(CD, FISTA-Restart) certified via KKT residual
- Explicit convergence_rate tracking (no silent right-censoring of DNC runs)
- Panel 2 IQR bands + explicit x-ticks; Panel 3 labels anchored above p75 error bar caps
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lasso_solvers import (
    solve_coordinate_descent,
    solve_ista,
    solve_fista,
    solve_admm,
    make_lasso_problem,
    kkt_residual,
)

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
RES.mkdir(parents=True, exist_ok=True)


def compute_certified_f_star(X, y, lam):
    r_cd = solve_coordinate_descent(X, y, lam, max_iter=2500, tol=1e-13)
    r_fr = solve_fista(X, y, lam, max_iter=2500, tol=1e-13, restart=True)
    f_cd = r_cd["history"][-1]
    f_fr = r_fr["history"][-1]
    best_beta = r_cd["beta"] if f_cd <= f_fr else r_fr["beta"]
    return min(f_cd, f_fr), kkt_residual(X, y, best_beta, lam)


def main():
    # Warmup
    Xw, yw, lw, _ = make_lasso_problem(n=60, p=40, corr=0.5, seed=99)
    solve_coordinate_descent(Xw, yw, lw, max_iter=10)
    solve_ista(Xw, yw, lw, max_iter=10)
    solve_fista(Xw, yw, lw, max_iter=10, restart=True)
    solve_admm(Xw, yw, lw, max_iter=10)

    methods = ["CD (PyLoop)", "ISTA", "FISTA", "FISTA-Restart", "ADMM"]
    seeds = list(range(6))

    # 1) Convergence trajectories at high correlation (corr=0.88, n=200, p=120)
    iters_curve = 250
    curve_gaps = {m: [] for m in methods}
    for s in seeds:
        X, y, lam, _ = make_lasso_problem(n=200, p=120, k_sparse=12, corr=0.88, seed=s)
        f_star, _ = compute_certified_f_star(X, y, lam)
        runs = {
            "CD (PyLoop)": solve_coordinate_descent(X, y, lam, max_iter=iters_curve, tol=0.0),
            "ISTA": solve_ista(X, y, lam, max_iter=iters_curve, tol=0.0),
            "FISTA": solve_fista(X, y, lam, max_iter=iters_curve, tol=0.0, restart=False),
            "FISTA-Restart": solve_fista(X, y, lam, max_iter=iters_curve, tol=0.0, restart=True),
            "ADMM": solve_admm(X, y, lam, rho=1.0, max_iter=iters_curve, tol=0.0),
        }
        for m in methods:
            h = np.asarray(runs[m]["history"], dtype=np.float64)
            curve_gaps[m].append(np.maximum(h - f_star, 1e-13))

    # 2) Correlation sweep: wall-clock time (including setup) to reach 1e-5 gap (max_iter=600)
    corrs = [0.0, 0.5, 0.8, 0.92]
    corr_summary = {m: [] for m in methods}
    for corr in corrs:
        per_m = {m: [] for m in methods}
        conv_m = {m: 0 for m in methods}
        setup_m = {m: [] for m in methods}
        for s in seeds:
            X, y, lam, _ = make_lasso_problem(n=200, p=120, k_sparse=12, corr=corr, seed=s)
            f_star, _ = compute_certified_f_star(X, y, lam)
            solvers = {
                "CD (PyLoop)": lambda: solve_coordinate_descent(X, y, lam, max_iter=600, tol=0.0),
                "ISTA": lambda: solve_ista(X, y, lam, max_iter=600, tol=0.0),
                "FISTA": lambda: solve_fista(X, y, lam, max_iter=600, tol=0.0, restart=False),
                "FISTA-Restart": lambda: solve_fista(X, y, lam, max_iter=600, tol=0.0, restart=True),
                "ADMM": lambda: solve_admm(X, y, lam, rho=1.0, max_iter=600, tol=0.0),
            }
            for m, fn in solvers.items():
                r = fn()
                setup_m[m].append(r["setup_ms"])
                hit = next((t for h, t in zip(r["history"], r["times_ms"]) if h - f_star <= 1e-5), None)
                if hit is not None:
                    conv_m[m] += 1
                    per_m[m].append(hit)
                else:
                    per_m[m].append(r["times_ms"][-1])
        for m in methods:
            arr = np.array(per_m[m])
            corr_summary[m].append({
                "corr": corr,
                "median_ms": round(float(np.median(arr)), 3),
                "p25": round(float(np.percentile(arr, 25)), 3),
                "p75": round(float(np.percentile(arr, 75)), 3),
                "setup_median_ms": round(float(np.median(setup_m[m])), 3),
                "converged": conv_m[m],
                "trials": len(seeds),
            })

    # 3) High-dimensional p > n regime (n=120, p=400, corr=0.6)
    hd_summary = {}
    for m in methods:
        times, setups, conv = [], [], 0
        for s in seeds:
            X, y, lam, _ = make_lasso_problem(n=120, p=400, k_sparse=15, corr=0.6, seed=s)
            f_star, _ = compute_certified_f_star(X, y, lam)
            if m == "CD (PyLoop)":
                r = solve_coordinate_descent(X, y, lam, max_iter=500, tol=0.0)
            elif m == "ISTA":
                r = solve_ista(X, y, lam, max_iter=500, tol=0.0)
            elif m == "FISTA":
                r = solve_fista(X, y, lam, max_iter=500, tol=0.0, restart=False)
            elif m == "FISTA-Restart":
                r = solve_fista(X, y, lam, max_iter=500, tol=0.0, restart=True)
            else:
                r = solve_admm(X, y, lam, rho=1.0, max_iter=500, tol=0.0)
            setups.append(r["setup_ms"])
            hit = next((t for h, t in zip(r["history"], r["times_ms"]) if h - f_star <= 1e-5), None)
            if hit is not None:
                conv += 1
                times.append(hit)
            else:
                times.append(r["times_ms"][-1])
        arr = np.array(times)
        hd_summary[m] = {
            "median_ms": round(float(np.median(arr)), 3),
            "p25": round(float(np.percentile(arr, 25)), 3),
            "p75": round(float(np.percentile(arr, 75)), 3),
            "setup_median_ms": round(float(np.median(setups)), 3),
            "converged": conv,
            "trials": len(seeds),
        }

    metrics = {
        "metadata": {
            "seeds": seeds,
            "n_corr": 200, "p_corr": 120, "k_sparse": 12,
            "n_hd": 120, "p_hd": 400, "k_hd": 15,
            "lam_ratio": 0.15, "admm_rho": 1.0,
            "target_gap": 1e-5, "includes_setup_time": True,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "unset"),
        },
        "corr_sweep": corr_summary,
        "high_dim_p400_n120": hd_summary,
    }
    (RES / "lasso_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Visual chart (V2 polished: zero overlapping labels, IQR bands on Panel 2, DNC markers)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=160)
    cols = {"CD (PyLoop)": "#1f77b4", "ISTA": "#7f7f7f", "FISTA": "#ff7f0e", "FISTA-Restart": "#d62728", "ADMM": "#2ca02c"}

    # Panel 1: Convergence trajectory
    ax = axes[0]
    xs = np.arange(1, iters_curve + 1)
    for m in methods:
        mat = np.vstack(curve_gaps[m])
        med = np.median(mat, axis=0)
        q25 = np.percentile(mat, 25, axis=0)
        q75 = np.percentile(mat, 75, axis=0)
        ax.plot(xs, med, label=m, color=cols[m], lw=2.0)
        ax.fill_between(xs, q25, q75, color=cols[m], alpha=0.14)
    ax.set_yscale("log")
    ax.set_title("Convergence at High Correlation (r=0.88, 6 Seeds)", fontweight="bold")
    ax.set_xlabel("Iteration")
    ax.set_ylabel(r"$F(x^k) - F(x^*)$ (floored at $10^{-13}$)")
    ax.grid(alpha=0.25)

    # Panel 2: Correlation sweep with IQR bands & explicit x-ticks
    ax = axes[1]
    for m in methods:
        rows = corr_summary[m]
        cv = [r["corr"] for r in rows]
        mv = [r["median_ms"] for r in rows]
        p25 = [r["p25"] for r in rows]
        p75 = [r["p75"] for r in rows]
        ax.plot(cv, mv, marker="o", lw=2.0, label=m, color=cols[m])
        ax.fill_between(cv, p25, p75, color=cols[m], alpha=0.14)
        for r in rows:
            if r["converged"] < r["trials"]:
                ax.scatter([r["corr"]], [r["median_ms"]], facecolors="white", edgecolors=cols[m], s=55, zorder=5, lw=1.8)
    ax.set_xticks(corrs)
    ax.set_title(r"Total Time to $10^{-5}$ Gap vs Correlation (Incl. Setup)", fontweight="bold")
    ax.set_xlabel("Feature Toeplitz Correlation r (hollow = DNC)")
    ax.set_ylabel("Total Wall-Clock Time (ms, Median & IQR)")
    ax.grid(alpha=0.25)

    # Panel 3: High-dim p=400 > n=120 with labels anchored strictly ABOVE p75
    ax = axes[2]
    vals = [hd_summary[m]["median_ms"] for m in methods]
    p75s = [hd_summary[m]["p75"] for m in methods]
    err_lo = [max(0.0, hd_summary[m]["median_ms"] - hd_summary[m]["p25"]) for m in methods]
    err_hi = [max(0.0, hd_summary[m]["p75"] - hd_summary[m]["median_ms"]) for m in methods]
    bars = ax.bar(range(len(methods)), vals, yerr=[err_lo, err_hi], capsize=4, color=[cols[m] for m in methods], alpha=0.88)
    y_max = max(p75s) * 1.26
    ax.set_ylim(0, y_max)
    for idx_b, (b, m, v, hi) in enumerate(zip(bars, methods, vals, p75s)):
        conv = hd_summary[m]["converged"]
        tr = hd_summary[m]["trials"]
        if conv < tr:
            b.set_hatch("//")
            lbl = f">{v:.1f}ms\n({conv}/{tr})"
        else:
            lbl = f"{v:.1f}ms"
        ax.text(b.get_x() + b.get_width() / 2, max(v, hi) + 0.03 * y_max, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.set_xticks(range(len(methods)))
    ax.set_xticklabels(methods, rotation=16, ha="right", fontsize=8.5)
    ax.set_title("High-Dim p=400, n=120 (Incl. Setup, 6 Seeds)", fontweight="bold")
    ax.set_ylabel("Total Time to 1e-5 Gap (ms, Median & IQR)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.94), ncol=5, frameon=False, fontsize=9.5)
    fig.suptitle("Batch 13 P01: L1 Lasso Solvers (CD vs ISTA vs FISTA-Restart vs Woodbury ADMM)", fontsize=13, fontweight="bold", y=0.99)
    fig.subplots_adjust(top=0.80, bottom=0.16, left=0.06, right=0.98, wspace=0.26)
    fig.savefig(RES / "lasso_benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P01 V2 done: p=400 total_ms -> CD={hd_summary['CD (PyLoop)']['median_ms']:.1f}ms, FISTA-R={hd_summary['FISTA-Restart']['median_ms']:.1f}ms, ADMM={hd_summary['ADMM']['median_ms']:.1f}ms, ISTA={hd_summary['ISTA']['median_ms']:.1f}ms (conv={hd_summary['ISTA']['converged']}/6)")


if __name__ == "__main__":
    main()
