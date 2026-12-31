import gc
import json
import os
import time
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator
import numpy as np

from eigen_solvers import (
    make_spd_matrix,
    power_iteration,
    qr_iteration_wilkinson,
    rayleigh_quotient_iteration,
    shifted_inverse_iteration,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"


def _time_fn(fn, min_batch_s: float = 0.012, batches: int = 5):
    fn()
    fn()
    t0 = time.perf_counter()
    res = fn()
    dt = max(time.perf_counter() - t0, 1e-6)
    reps = max(1, min(120, int(min_batch_s / dt) + 1))
    samples = []
    for _ in range(batches):
        gc.disable()
        s = time.perf_counter()
        for _ in range(reps):
            res = fn()
        e = time.perf_counter()
        gc.enable()
        samples.append((e - s) * 1000.0 / reps)
    return float(np.median(samples)), res


def _stats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return float(med), float(q25), float(q75)


def run_benchmark():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    seeds = [100, 200, 300, 400, 500]
    records = []

    # Sweep 1: Spectral gap sensitivity at N=40
    # Use a realistic 5% upper-bound shift (10.5) rather than tight 2% oracle
    shift_est = 10.5
    n_gap = 40
    for gap in [0.02, 0.05, 0.15, 0.35]:
        for seed in seeds:
            A, lam_true = make_spd_matrix(n_gap, gap, seed)
            methods = [
                ("Power Iteration", lambda: power_iteration(A, max_iter=1200, tol=1e-10, seed=seed)),
                ("Inverse Iter (Chol)", lambda: shifted_inverse_iteration(A, shift=shift_est, max_iter=300, tol=1e-10, seed=seed)),
                ("Rayleigh Quotient", lambda: rayleigh_quotient_iteration(A, max_iter=40, tol=1e-10, seed=seed, shift_hint=shift_est)),
                ("QR Tridiag+Wilkinson", lambda: qr_iteration_wilkinson(A, max_iter=800, tol=1e-10)),
            ]
            order = list(np.random.default_rng(seed + int(gap * 1000)).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, res = _time_fn(fn)
                if name == "QR Tridiag+Wilkinson":
                    lam, iters, conv = res
                else:
                    lam, _, iters, conv = res
                err = max(1e-16, abs(lam - lam_true))
                records.append({"sweep": "gap", "n": n_gap, "gap": gap, "seed": seed, "method": name, "ms": round(ms, 4), "iters": int(iters), "err": float(err), "converged": bool(conv)})

    # Sweep 2: Dimension scaling at gap=0.15
    for n in [15, 30, 50, 80]:
        for seed in seeds:
            A, lam_true = make_spd_matrix(n, 0.15, seed + 23)
            methods = [
                ("Power Iteration", lambda: power_iteration(A, max_iter=1200, tol=1e-10, seed=seed)),
                ("Inverse Iter (Chol)", lambda: shifted_inverse_iteration(A, shift=shift_est, max_iter=300, tol=1e-10, seed=seed)),
                ("Rayleigh Quotient", lambda: rayleigh_quotient_iteration(A, max_iter=40, tol=1e-10, seed=seed, shift_hint=shift_est)),
                ("QR Tridiag+Wilkinson", lambda: qr_iteration_wilkinson(A, max_iter=800, tol=1e-10)),
            ]
            order = list(np.random.default_rng(seed + n).permutation(len(methods)))
            for idx in order:
                name, fn = methods[idx]
                ms, res = _time_fn(fn)
                if name == "QR Tridiag+Wilkinson":
                    lam, iters, conv = res
                else:
                    lam, _, iters, conv = res
                err = max(1e-16, abs(lam - lam_true))
                records.append({"sweep": "dim", "n": n, "gap": 0.15, "seed": seed, "method": name, "ms": round(ms, 4), "iters": int(iters), "err": float(err), "converged": bool(conv)})

    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")

    colors = {
        "Power Iteration": "#1f77b4",
        "Inverse Iter (Chol)": "#ff7f0e",
        "Rayleigh Quotient": "#2ca02c",
        "QR Tridiag+Wilkinson": "#d62728",
    }
    markers = {"Power Iteration": "o", "Inverse Iter (Chol)": "s", "Rayleigh Quotient": "^", "QR Tridiag+Wilkinson": "D"}
    names = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8), dpi=160)
    fig.suptitle("Symmetric Eigenvalue Solvers (tol=1e-10, shift=10.5): Median [Q25, Q75], 5 Seeds", fontsize=12.0, fontweight="bold", y=0.98)

    # Panel A: Iterations vs Spectral Gap
    ax = axes[0, 0]
    gaps = [0.02, 0.05, 0.15, 0.35]
    for name in names:
        meds, lo, hi = [], [], []
        for g in gaps:
            med, q25, q75 = _stats([r["iters"] for r in records if r["sweep"] == "gap" and r["gap"] == g and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(gaps, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(gaps)
    ax.set_title("A. Iterations to Convergence vs Spectral Gap (N=40)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Relative Spectral Gap ($1 - \lambda_2/\lambda_1$)")
    ax.set_ylabel("Iterations (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.8, loc="upper right")

    # Panel B: Runtime vs Matrix Dimension
    ax = axes[0, 1]
    dims = [15, 30, 50, 80]
    for name in names:
        meds, lo, hi = [], [], []
        for n in dims:
            med, q25, q75 = _stats([r["ms"] for r in records if r["sweep"] == "dim" and r["n"] == n and r["method"] == name])
            meds.append(med); lo.append(med - q25); hi.append(q75 - med)
        ax.errorbar(dims, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.set_yscale("log")
    ax.set_xticks(dims)
    ax.set_title("B. Runtime Scaling vs Dimension (gap=0.15; QR=Full Spectrum)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Matrix Dimension (N)")
    ax.set_ylabel("Runtime (ms, Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel C: Error vs Spectral Gap
    ax = axes[1, 0]
    for name in names:
        meds, lo, hi = [], [], []
        for g in gaps:
            med, q25, q75 = _stats([r["err"] for r in records if r["sweep"] == "gap" and r["gap"] == g and r["method"] == name])
            meds.append(med); lo.append(max(0.0, med - q25)); hi.append(max(0.0, q75 - med))
        ax.errorbar(gaps, meds, yerr=[lo, hi], marker=markers[name], color=colors[name], lw=2.0, capsize=3, label=name)
    ax.axhline(1e-16, color="#888888", ls="--", lw=0.9, alpha=0.7)
    ax.text(0.35, 1.8e-16, "1e-16 display floor", ha="right", va="bottom", fontsize=7.5, color="#666666")
    ax.set_yscale("log")
    ax.set_ylim(5e-17, 1e-11)
    ax.set_xticks(gaps)
    ax.set_title("C. Dominant Eigenvalue Error vs Spectral Gap (N=40)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(r"Relative Spectral Gap ($1 - \lambda_2/\lambda_1$)")
    ax.set_ylabel(r"$|\hat{\lambda}_1 - \lambda_{\mathrm{true}}|$ (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Accuracy-Latency Pareto at N=40, gap=0.05
    ax = axes[1, 1]
    offsets = {
        "Power Iteration": (14, 24, "left"),
        "Inverse Iter (Chol)": (-16, -24, "right"),
        "Rayleigh Quotient": (-8, 22, "center"),
        "QR Tridiag+Wilkinson": (14, -22, "left"),
    }
    for name in names:
        xs = [r["ms"] for r in records if r["sweep"] == "gap" and r["gap"] == 0.05 and r["method"] == name]
        ys = [r["err"] for r in records if r["sweep"] == "gap" and r["gap"] == 0.05 and r["method"] == name]
        ax.scatter(xs, ys, color=colors[name], marker=markers[name], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=colors[name], marker=markers[name], s=115, edgecolors="black", linewidths=1.1, zorder=5)
        ox, oy, ha = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", ha=ha, fontsize=8.0, fontweight="bold", color=colors[name], arrowprops=dict(arrowstyle="-", color=colors[name], lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(5e-17, 1e-11)
    ax.margins(x=0.35)
    ax.set_title("D. Accuracy-Latency Pareto (N=40, gap=0.05)", fontsize=10.5, fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel(r"$|\hat{\lambda}_1 - \lambda_{\mathrm{true}}|$ (Log Scale)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(ASSETS_DIR / "benchmark.png", dpi=160)
    plt.close(fig)
    print(f"P03 benchmark complete: {len(records)} records")


if __name__ == "__main__":
    run_benchmark()
