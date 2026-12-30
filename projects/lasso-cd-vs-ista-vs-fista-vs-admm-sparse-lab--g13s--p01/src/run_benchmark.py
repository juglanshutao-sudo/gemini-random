"""V1 Benchmark for P01: Coordinate Descent vs ISTA vs FISTA-Restart vs ADMM."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from lasso_solvers import (
    solve_coordinate_descent,
    solve_ista,
    solve_fista,
    solve_admm,
    make_correlated_lasso,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def main() -> None:
    seeds = list(range(6))
    # Warmup
    Xw, yw, _, lw = make_correlated_lasso(60, 40, 6, 0.5, 0.5, 99)
    solve_coordinate_descent(Xw, yw, lw, 30)
    solve_ista(Xw, yw, lw, 30)
    solve_fista(Xw, yw, lw, 30)
    solve_admm(Xw, yw, lw, 1.0, 30)

    # Panel 1: Convergence on Correlated Design (n=240, p=160, corr=0.85)
    methods = ["CD", "FISTA-Restart", "ADMM", "ISTA"]
    max_it = 250
    gaps_by_m = {m: [] for m in methods}
    times_by_m = {m: [] for m in methods}
    for s in seeds:
        X, y, _, lam = make_correlated_lasso(240, 160, 15, 0.85, 0.5, s)
        # Reference optimum via high-precision CD
        ref = solve_coordinate_descent(X, y, lam, max_iter=2000, tol=1e-13)
        f_star = min(ref["history"])

        runs = {
            "CD": solve_coordinate_descent(X, y, lam, max_it, 0.0),
            "FISTA-Restart": solve_fista(X, y, lam, max_it, 0.0, restart=True),
            "ADMM": solve_admm(X, y, lam, rho=1.0, max_iter=max_it, tol=0.0),
            "ISTA": solve_ista(X, y, lam, max_it, 0.0),
        }
        for m, r in runs.items():
            gap = np.maximum(np.array(r["history"]) - f_star, 1e-13)
            gaps_by_m[m].append(gap)
            times_by_m[m].append(r["times_ms"])

    # Panel 2: Correlation sweep (time to reach gap <= 1e-5)
    corrs = [0.0, 0.5, 0.8, 0.92]
    corr_rows = []
    for c in corrs:
        row = {"corr": c}
        for m in methods:
            ts = []
            for s in seeds:
                X, y, _, lam = make_correlated_lasso(240, 160, 15, c, 0.5, s)
                f_star = min(solve_coordinate_descent(X, y, lam, 2000, 1e-13)["history"])
                if m == "CD":
                    r = solve_coordinate_descent(X, y, lam, 400, 0.0)
                elif m == "FISTA-Restart":
                    r = solve_fista(X, y, lam, 400, 0.0, True)
                elif m == "ADMM":
                    r = solve_admm(X, y, lam, 1.0, 400, 0.0)
                else:
                    r = solve_ista(X, y, lam, 400, 0.0)
                hit = next((t for h, t in zip(r["history"], r["times_ms"]) if h - f_star <= 1e-5), r["times_ms"][-1])
                ts.append(hit)
            row[m] = {"median_ms": float(np.median(ts)), "p25": float(np.percentile(ts, 25)), "p75": float(np.percentile(ts, 75))}
        corr_rows.append(row)

    # Panel 3: High-dim p > n (n=120, p=400, corr=0.7) runtime to 1e-5
    hd_times = {m: [] for m in methods}
    for s in seeds:
        X, y, _, lam = make_correlated_lasso(120, 400, 12, 0.7, 0.5, s)
        f_star = min(solve_coordinate_descent(X, y, lam, 2000, 1e-13)["history"])
        runs = {
            "CD": solve_coordinate_descent(X, y, lam, 350, 0.0),
            "FISTA-Restart": solve_fista(X, y, lam, 350, 0.0, True),
            "ADMM": solve_admm(X, y, lam, 1.0, 350, 0.0),
            "ISTA": solve_ista(X, y, lam, 350, 0.0),
        }
        for m, r in runs.items():
            hit = next((t for h, t in zip(r["history"], r["times_ms"]) if h - f_star <= 1e-5), r["times_ms"][-1])
            hd_times[m].append(hit)

    hd_summary = {m: {"median_ms": float(np.median(v)), "p25": float(np.percentile(v, 25)), "p75": float(np.percentile(v, 75))} for m, v in hd_times.items()}

    payload = {
        "metadata": {"n_seeds": len(seeds), "seeds": seeds},
        "corr_sweep": corr_rows,
        "high_dim_p400_n120": hd_summary,
    }
    (RESULTS_DIR / "lasso_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), dpi=160)
    cols = {"CD": "#1f77b4", "FISTA-Restart": "#2ca02c", "ADMM": "#ff7f0e", "ISTA": "#d62728"}

    ax = axes[0]
    xs = np.arange(1, max_it + 1)
    for m in methods:
        arr = np.array(gaps_by_m[m])
        med = np.median(arr, axis=0)
        p25, p75 = np.percentile(arr, 25, axis=0), np.percentile(arr, 75, axis=0)
        ax.plot(xs, med, lw=2.2, color=cols[m], label=m)
        ax.fill_between(xs, p25, p75, color=cols[m], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Suboptimality Gap F(x^k) - F(x*)")
    ax.set_title("Convergence on Correlated Lasso (corr=0.85)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper right")

    ax = axes[1]
    cv = [r["corr"] for r in corr_rows]
    for m in methods:
        ym = [r[m]["median_ms"] for r in corr_rows]
        ax.plot(cv, ym, marker="o", lw=2.2, color=cols[m], label=m)
    ax.set_yscale("log")
    ax.set_xlabel("Feature Correlation rho (Toeplitz)")
    ax.set_ylabel("Wall-Clock Time to 1e-5 Gap (ms, log)")
    ax.set_title("Conditioning Sensitivity (n=240, p=160)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8.5, loc="upper left")

    ax = axes[2]
    x = np.arange(len(methods))
    vals = [hd_summary[m]["median_ms"] for m in methods]
    errs = [
        [hd_summary[m]["median_ms"] - hd_summary[m]["p25"] for m in methods],
        [hd_summary[m]["p75"] - hd_summary[m]["median_ms"] for m in methods],
    ]
    bars = ax.bar(x, vals, yerr=errs, capsize=4, color=[cols[m] for m in methods], alpha=0.88, width=0.55)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.08, f"{v:.1f}ms", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(methods, rotation=12, fontsize=9)
    ax.set_ylim(0, max(vals) * 1.32)
    ax.set_ylabel("Time to 1e-5 Gap (ms, Median ± IQR)")
    ax.set_title("High-Dim p > n (n=120, p=400, Woodbury ADMM)")
    ax.grid(True, axis="y", alpha=0.25)

    fig.suptitle("L1 Lasso Optimization Benchmark: CD vs ISTA vs FISTA-Restart vs ADMM (6 Seeds)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(RESULTS_DIR / "lasso_benchmark.png")
    plt.close(fig)
    print(f"P01 V1 done: high-dim p=400 -> " + ", ".join(f"{m}={hd_summary[m]['median_ms']:.1f}ms" for m in methods))


if __name__ == "__main__":
    main()
