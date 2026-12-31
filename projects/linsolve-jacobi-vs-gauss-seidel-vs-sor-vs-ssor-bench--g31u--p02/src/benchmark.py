import json
import time
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from solvers import (
    gauss_seidel_solve,
    jacobi_solve,
    optimal_sor_omega,
    sor_solve,
    ssor_solve,
    tune_ssor_omega,
)


def make_system(regime: str, seed: int) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    if regime == "poisson_2d":
        g = 10
        n = g * g
        A = np.zeros((n, n))
        for r in range(g):
            for c in range(g):
                i = r * g + c
                A[i, i] = 4.0
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < g and 0 <= nc < g:
                        A[i, nr * g + nc] = -1.0
        b = rng.standard_normal(n)
        return A, b
    if regime == "anisotropic_2d":
        g = 10
        n = g * g
        A = np.zeros((n, n))
        kx, ky = 1.0, 8.0
        for r in range(g):
            for c in range(g):
                i = r * g + c
                A[i, i] = 2.0 * (kx + ky)
                for dr, dc, k in [(-1, 0, ky), (1, 0, ky), (0, -1, kx), (0, 1, kx)]:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < g and 0 <= nc < g:
                        A[i, nr * g + nc] = -k
        b = rng.standard_normal(n)
        return A, b
    if regime == "diag_dominant_spd":
        n = 64
        M = rng.standard_normal((n, n)) * 0.15
        A = M.T @ M + np.eye(n) * 4.0
        b = rng.standard_normal(n)
        return A, b
    if regime == "tridiag_1d":
        n = 80
        A = np.diag(np.full(n, 2.05)) + np.diag(np.full(n - 1, -1.0), 1) + np.diag(np.full(n - 1, -1.0), -1)
        b = rng.standard_normal(n)
        return A, b
    raise ValueError(regime)


def run_benchmark() -> Dict:
    regimes = ["poisson_2d", "anisotropic_2d", "diag_dominant_spd", "tridiag_1d"]
    n_seeds = 6
    tol = 1e-8
    max_sweeps = 800
    out: Dict = {"regimes": {}, "omega_sweep": [], "traces": {}, "meta": {"n_seeds": n_seeds, "tol": tol, "max_sweeps": max_sweeps}}

    for reg in regimes:
        per: Dict[str, list] = {"Jacobi": [], "Gauss-Seidel": [], "SOR (ω*)": [], "SSOR (ω_ssor)": []}
        for s in range(n_seeds):
            A, b = make_system(reg, 300 + s)
            w_sor = optimal_sor_omega(A)
            w_ssor = tune_ssor_omega(A, b, tol=tol, max_sweeps=max_sweeps)
            for name, fn in [
                ("Jacobi", lambda: jacobi_solve(A, b, tol, max_sweeps)),
                ("Gauss-Seidel", lambda: gauss_seidel_solve(A, b, tol, max_sweeps)),
                ("SOR (ω*)", lambda: sor_solve(A, b, w_sor, tol, max_sweeps)),
                ("SSOR (ω_ssor)", lambda: ssor_solve(A, b, w_ssor, tol, max_sweeps)),
            ]:
                t0 = time.perf_counter()
                _, it, sw, hist, ok = fn()
                dt = (time.perf_counter() - t0) * 1000.0
                per[name].append({"iters": it, "sweeps": sw, "time_ms": dt, "conv": ok, "final_res": hist[-1]})
                if reg == "poisson_2d" and s == 0:
                    out["traces"][name] = hist
        out["regimes"][reg] = {
            m: {
                "sweeps_mean": float(np.mean([r["sweeps"] for r in rows])),
                "sweeps_std": float(np.std([r["sweeps"] for r in rows])),
                "iters_mean": float(np.mean([r["iters"] for r in rows])),
                "time_ms_mean": float(np.mean([r["time_ms"] for r in rows])),
                "time_ms_std": float(np.std([r["time_ms"] for r in rows])),
                "conv_rate": float(np.mean([1.0 if r["conv"] else 0.0 for r in rows])),
            }
            for m, rows in per.items()
        }

    A_p, b_p = make_system("poisson_2d", 300)
    w_opt = optimal_sor_omega(A_p)
    out["poisson_omega_opt"] = w_opt
    for w in np.linspace(0.6, 1.9, 14):
        _, it_s, sw_s, _, ok_s = sor_solve(A_p, b_p, float(w), tol, max_sweeps)
        _, it_ss, sw_ss, _, ok_ss = ssor_solve(A_p, b_p, float(w), tol, max_sweeps)
        out["omega_sweep"].append({
            "omega": round(float(w), 3),
            "sor_sweeps": sw_s, "sor_conv": ok_s,
            "ssor_sweeps": sw_ss, "ssor_conv": ok_ss,
        })
    return out


def plot_benchmark(res: Dict, out_path: Path) -> None:
    plt.rcParams.update({"font.size": 9.5, "axes.edgecolor": "#cbd5e1"})
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.2), dpi=160)
    methods = ["Jacobi", "Gauss-Seidel", "SOR (ω*)", "SSOR (ω_ssor)"]
    colors = ["#64748b", "#2563eb", "#059669", "#d97706"]
    max_sw = res["meta"]["max_sweeps"]

    # Panel A: Full convergence trace vs equivalent sweeps (no [:150] truncation!)
    ax = axes[0, 0]
    for m, c in zip(methods, colors):
        tr = res["traces"][m]
        ax.plot(np.arange(1, len(tr) + 1), tr, label=m, color=c, lw=2.0)
    ax.axhline(res["meta"]["tol"], color="#dc2626", ls="--", lw=1.0, label="tol=1e-8")
    ax.set_yscale("log")
    ax.set_xlabel("Equivalent Triangular/Jacobi Sweeps (SSOR = 2/iter)")
    ax.set_ylabel("Relative Residual ||b - Ax|| / ||b||")
    ax.set_title("A. 2D Poisson Full Convergence Trace (seed 0)")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, which="both", alpha=0.25)

    # Panel B: Equivalent Sweeps to Convergence (with cap line, error bars, DNC annotation)
    ax = axes[0, 1]
    regimes = ["poisson_2d", "anisotropic_2d", "diag_dominant_spd", "tridiag_1d"]
    rlabels = ["Poisson 2D", "Anisotropic\n2D (1:8)", "Diag-Dom\nSPD (dense)", "Tridiag 1D\n(ε=0.05)"]
    x = np.arange(len(regimes))
    w = 0.19
    for i, (m, c) in enumerate(zip(methods, colors)):
        ys = [res["regimes"][r][m]["sweeps_mean"] for r in regimes]
        es = [res["regimes"][r][m]["sweeps_std"] for r in regimes]
        bars = ax.bar(x + (i - 1.5) * w, ys, width=w, yerr=es, capsize=2.5, color=c, label=m, alpha=0.9)
        for j, r in enumerate(regimes):
            if res["regimes"][r][m]["conv_rate"] < 1.0:
                ax.text(bars[j].get_x() + bars[j].get_width() / 2.0, ys[j] * 1.08, "DNC", ha="center", va="bottom", fontsize=7, color="#dc2626", fontweight="bold")
    ax.axhline(max_sw, color="#dc2626", ls="--", lw=1.1, label=f"cap={max_sw}")
    ax.set_yscale("log")
    ax.set_ylim(3, max_sw * 3.5)
    ax.set_yticks([5, 10, 30, 100, 300, max_sw])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_ylabel("Equivalent Sweeps (log, mean ± SD)")
    ax.set_title("B. Work-Normalized Sweeps to tol=1e-8 (n=6 seeds)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=5, frameon=True, fontsize=8.8)

    # Panel C: Relaxation Parameter Sensitivity (work-normalized sweeps)
    ax = axes[1, 0]
    ws = [p["omega"] for p in res["omega_sweep"]]
    ax.plot(ws, [p["sor_sweeps"] for p in res["omega_sweep"]], marker="o", color="#059669", lw=2, label="SOR (1 sweep/iter)")
    ax.plot(ws, [p["ssor_sweeps"] for p in res["omega_sweep"]], marker="^", color="#d97706", lw=2, label="SSOR (2 sweeps/iter)")
    ax.axvline(res["poisson_omega_opt"], color="#dc2626", ls="--", lw=1.3, label=f"Young SOR ω*={res['poisson_omega_opt']:.3f}")
    ax.set_xlabel("Relaxation Parameter ω")
    ax.set_ylabel("Equivalent Sweeps (2D Poisson)")
    ax.set_title("C. Relaxation Sensitivity (Work-Normalized, seed 0)")
    ax.legend(fontsize=8, loc="upper left")
    ax.grid(True, alpha=0.25)

    # Panel D: BLAS-Equalized Wall-Clock Runtime (log scale so dense SPD is visible, ±SD)
    ax = axes[1, 1]
    for i, (m, c) in enumerate(zip(methods, colors)):
        ys = [res["regimes"][r][m]["time_ms_mean"] for r in regimes]
        es = [res["regimes"][r][m]["time_ms_std"] for r in regimes]
        ax.bar(x + (i - 1.5) * w, ys, width=w, yerr=es, capsize=2.5, color=c, alpha=0.9)
    ax.set_yscale("log")
    ax.set_ylim(0.05, max(res["regimes"][r][m]["time_ms_mean"] for r in regimes for m in methods) * 3.5)
    ax.set_xticks(x)
    ax.set_xticklabels(rlabels)
    ax.set_ylabel("Solve Time (ms, log, mean ± SD)")
    ax.set_title("D. BLAS-Equalized Wall-Clock Time (n=6 seeds; excl. ω* setup)")
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Stationary Iterative Linear Solvers: Jacobi vs Gauss-Seidel vs SOR vs SSOR (V2)", fontsize=12.5, fontweight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    base = Path(__file__).resolve().parent.parent
    res = run_benchmark()
    (base / "results").mkdir(parents=True, exist_ok=True)
    (base / "results" / "benchmark_summary.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_benchmark(res, base / "assets" / "benchmark.png")
    print("P02 V2 benchmark completed.")
