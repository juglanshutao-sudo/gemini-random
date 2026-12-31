import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from solvers import jacobi_solve, gauss_seidel_solve, sor_solve, ssor_solve, optimal_sor_omega


def build_system(regime: str, seed: int):
    rng = np.random.default_rng(seed)
    if regime == "poisson_2d":
        g = 8
        n = g * g
        A = np.zeros((n, n))
        for r in range(g):
            for c in range(g):
                idx = r * g + c
                A[idx, idx] = 4.0
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < g and 0 <= nc < g:
                        A[idx, nr * g + nc] = -1.0
    elif regime == "anisotropic_2d":
        g = 8
        n = g * g
        A = np.zeros((n, n))
        for r in range(g):
            for c in range(g):
                idx = r * g + c
                A[idx, idx] = 2.0 * (1.0 + 4.0)
                if r > 0: A[idx, (r - 1) * g + c] = -1.0
                if r + 1 < g: A[idx, (r + 1) * g + c] = -1.0
                if c > 0: A[idx, r * g + (c - 1)] = -4.0
                if c + 1 < g: A[idx, r * g + (c + 1)] = -4.0
    elif regime == "diag_dominant_spd":
        n = 64
        M = rng.normal(0.0, 0.15, size=(n, n))
        A = M.T @ M
        np.fill_diagonal(A, np.sum(np.abs(A), axis=1) + 1.5)
    elif regime == "tridiag_1d":
        n = 64
        A = np.diag(np.full(n, 2.05)) + np.diag(np.full(n - 1, -1.0), 1) + np.diag(np.full(n - 1, -1.0), -1)
    else:
        raise ValueError(regime)
    x_true = rng.normal(0.0, 1.0, size=A.shape[0])
    b = A @ x_true
    return A, b, x_true


def run_benchmark():
    tol = 1e-8
    max_iter = 600
    n_seeds = 6
    regimes = ["poisson_2d", "anisotropic_2d", "diag_dominant_spd", "tridiag_1d"]
    summary = {"tol": tol, "max_iter": max_iter, "n_seeds": n_seeds, "regimes": {}, "omega_sweep": {}}

    traces = {}
    for regime in regimes:
        per_m = {m: {"iters": [], "time_ms": [], "conv": []}
                 for m in ["Jacobi", "Gauss-Seidel", "SOR (ω*)", "SSOR (ω*)"]}
        for s in range(n_seeds):
            A, b, _ = build_system(regime, 200 + s)
            w_opt = optimal_sor_omega(A)
            for label, fn in [
                ("Jacobi", lambda: jacobi_solve(A, b, tol, max_iter)),
                ("Gauss-Seidel", lambda: gauss_seidel_solve(A, b, tol, max_iter)),
                ("SOR (ω*)", lambda: sor_solve(A, b, w_opt, tol, max_iter)),
                ("SSOR (ω*)", lambda: ssor_solve(A, b, w_opt, tol, max_iter)),
            ]:
                t0 = time.perf_counter()
                _, it, hist, ok = fn()
                t1 = time.perf_counter()
                per_m[label]["iters"].append(it)
                per_m[label]["time_ms"].append((t1 - t0) * 1000.0)
                per_m[label]["conv"].append(1.0 if ok else 0.0)
                if regime == "poisson_2d" and s == 0:
                    traces[label] = hist
        summary["regimes"][regime] = {
            m: {
                "iters_mean": float(np.mean(d["iters"])),
                "iters_std": float(np.std(d["iters"])),
                "time_ms_mean": float(np.mean(d["time_ms"])),
                "conv_rate": float(np.mean(d["conv"])),
            } for m, d in per_m.items()
        }

    # Omega sweep on 2D Poisson
    A0, b0, _ = build_system("poisson_2d", 200)
    w_star = optimal_sor_omega(A0)
    omegas = [0.7, 0.9, 1.0, 1.2, 1.35, 1.5, 1.6, 1.7, 1.8, 1.9]
    sor_its, ssor_its = [], []
    for w in omegas:
        _, it1, _, _ = sor_solve(A0, b0, w, tol, max_iter)
        _, it2, _, _ = ssor_solve(A0, b0, w, tol, max_iter)
        sor_its.append(it1)
        ssor_its.append(it2)
    summary["omega_sweep"] = {"omega_opt": w_star, "omegas": omegas, "sor_iters": sor_its, "ssor_iters": ssor_its}

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "results").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    (out_dir / "results" / "benchmark_summary.json").write_text(json.dumps(summary, indent=2))

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.suptitle("Stationary Iterative Linear Solvers: Jacobi vs Gauss-Seidel vs SOR vs SSOR", fontsize=13.5, fontweight="bold")
    colors = {"Jacobi": "#64748b", "Gauss-Seidel": "#0284c7", "SOR (ω*)": "#059669", "SSOR (ω*)": "#d97706"}
    methods = list(colors.keys())

    # Panel A: Residual convergence on 2D Poisson
    ax = axes[0, 0]
    for m in methods:
        ax.semilogy(traces[m][:150], label=m, color=colors[m], lw=2)
    ax.axhline(tol, color="black", ls="--", lw=1, label=f"tol={tol:.0e}")
    ax.set_xlabel("Iteration k")
    ax.set_ylabel("Relative Residual ||Ax - b|| / ||b|| (log)")
    ax.set_title("A. 2D Poisson Convergence Trace (8×8 Grid, n=64)")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.25)

    # Panel B: Iterations across 4 regimes
    ax = axes[0, 1]
    x = np.arange(len(regimes))
    bw = 0.19
    for i, m in enumerate(methods):
        vals = [summary["regimes"][r][m]["iters_mean"] for r in regimes]
        ax.bar(x + (i - 1.5) * bw, vals, bw, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["2D Poisson", "Anisotropic\n(4:1)", "Diag-Dom\nSPD", "Tridiag\n1D"], fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("Iterations to tol=1e-8 (log)")
    ax.set_title("B. Iteration Count Across 4 SPD Regimes (cap=600)")
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Omega sensitivity sweep
    ax = axes[1, 0]
    ax.plot(omegas, sor_its, "o-", color="#059669", lw=2, label="SOR")
    ax.plot(omegas, ssor_its, "s--", color="#d97706", lw=2, label="SSOR (2 sweeps/iter)")
    ax.axvline(w_star, color="#dc2626", ls=":", lw=1.5, label=f"Theoretical ω*={w_star:.2f}")
    ax.set_xlabel("Relaxation Parameter ω")
    ax.set_ylabel("Iterations to tol=1e-8")
    ax.set_title("C. Relaxation Parameter ω Sensitivity (2D Poisson)")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.25)

    # Panel D: Wall-clock runtime
    ax = axes[1, 1]
    for i, m in enumerate(methods):
        vals = [summary["regimes"][r][m]["time_ms_mean"] for r in regimes]
        ax.bar(x + (i - 1.5) * bw, vals, bw, label=m, color=colors[m], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(["2D Poisson", "Anisotropic\n(4:1)", "Diag-Dom\nSPD", "Tridiag\n1D"], fontsize=9)
    ax.set_ylabel("Wall-Clock Time (ms)")
    ax.set_title("D. Wall-Clock Runtime Across 4 Regimes")
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "assets" / "benchmark.png", dpi=150)
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
