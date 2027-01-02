"""Run P01 2D Anisotropic Poisson V2 benchmark with split setup/solve median timing and work-unit curves."""

from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from poisson_solvers import (
    build_anisotropic_poisson_2d,
    make_ic0_precond,
    make_jacobi_precond,
    solve_cg,
    solve_gmres,
    solve_multigrid_vcycle,
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def _median_ms(fn, repeats: int = 5):
    res = fn()  # warmup
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        res = fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    return res, float(np.median(times))


def run() -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    n = 31
    tol = 1e-8
    eps_list = [1.0, 0.05, 0.005]
    all_results = {}
    rows = []

    for eps in eps_list:
        A, b, u_exact = build_anisotropic_poisson_2d(n, eps_x=eps)
        solvers = {}

        res_cg, solve_cg_ms = _median_ms(lambda: solve_cg(A, b, tol=tol, max_iter=300, work_per_iter=1.0))
        solvers["CG"] = (res_cg, 0.0, solve_cg_ms)

        jac, jac_setup = _median_ms(lambda: make_jacobi_precond(A))
        res_jac, solve_jac_ms = _median_ms(lambda: solve_cg(A, b, tol=tol, max_iter=300, M_inv=jac, work_per_iter=1.1))
        solvers["PCG-Jacobi"] = (res_jac, jac_setup, solve_jac_ms)

        ic0, ic0_setup = _median_ms(lambda: make_ic0_precond(A))
        # Each PCG-IC0 iter executes 1 SpMV + 2 sparse triangular solves (~2.0x matvec work)
        res_ic0, solve_ic0_ms = _median_ms(lambda: solve_cg(A, b, tol=tol, max_iter=300, M_inv=ic0, work_per_iter=2.0))
        solvers["PCG-IC0"] = (res_ic0, ic0_setup, solve_ic0_ms)

        res_gmres, solve_gmres_ms = _median_ms(lambda: solve_gmres(A, b, restart=20, tol=tol, max_matvecs=300))
        solvers["GMRES(20)"] = (res_gmres, 0.0, solve_gmres_ms)

        res_mg_pt, solve_mg_pt_ms = _median_ms(lambda: solve_multigrid_vcycle(n, b, eps_x=eps, tol=tol, max_cycles=45, smoother="point"))
        solvers["MG-PointGS"] = (res_mg_pt, 0.0, solve_mg_pt_ms)

        res_mg_ln, solve_mg_ln_ms = _median_ms(lambda: solve_multigrid_vcycle(n, b, eps_x=eps, tol=tol, max_cycles=45, smoother="line"))
        solvers["MG-LineGS"] = (res_mg_ln, 0.0, solve_mg_ln_ms)

        eps_key = f"eps_{eps}"
        all_results[eps_key] = {}
        for name, (res, setup_ms, solve_ms) in solvers.items():
            err = float(np.linalg.norm(res["x"] - u_exact) / np.linalg.norm(u_exact))
            entry = {
                "iters": int(res["iters"]),
                "work_units": float(res["work_units"]),
                "final_rel_res": float(res["residuals"][-1]),
                "rel_solution_err": err,
                "setup_ms": round(setup_ms, 3),
                "solve_ms": round(solve_ms, 3),
                "total_ms": round(setup_ms + solve_ms, 3),
                "converged": bool(res["converged"]),
                "work_curve": [float(v) for v in res["work_curve"]],
                "residual_curve": [float(v) for v in res["residuals"]],
            }
            all_results[eps_key][name] = entry
            rows.append({
                "eps_x": eps,
                "solver": name,
                "iters": entry["iters"],
                "work_units": entry["work_units"],
                "final_rel_res": f"{entry['final_rel_res']:.3e}",
                "setup_ms": entry["setup_ms"],
                "solve_ms": entry["solve_ms"],
                "converged": entry["converged"],
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), sharey=True)
    styles = {
        "CG": ("#d62728", "-", 2.2),
        "PCG-Jacobi": ("#ff7f0e", "--", 1.8),
        "PCG-IC0": ("#2ca02c", "-", 2.2),
        "GMRES(20)": ("#9467bd", "-", 1.8),
        "MG-PointGS": ("#1f77b4", ":", 2.2),
        "MG-LineGS": ("#17becf", "-", 2.4),
    }
    for ax, eps in zip(axes, eps_list):
        eps_key = f"eps_{eps}"
        for name, entry in all_results[eps_key].items():
            col, ls, lw = styles[name]
            curve = np.maximum(np.array(entry["residual_curve"]), 1e-12)
            ax.semilogy(entry["work_curve"], curve, label=f"{name} ({entry['solve_ms']:.1f}ms)", color=col, ls=ls, lw=lw)
        ax.axhline(tol, color="gray", ls="--", lw=1)
        ax.set_title(f"Anisotropy eps_x = {eps} (31x31 grid)")
        ax.set_xlabel("Equivalent Fine-Grid Matvec Work Units")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=7.8, loc="upper right")
    axes[0].set_ylabel("Relative Residual ||r|| / ||b||")
    fig.suptitle("2D Anisotropic Poisson: Work-Unit Convergence (CG vs PCG-IC0 vs GMRES vs Point/Line Multigrid)", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "poisson_solvers_bench.png", dpi=150)
    plt.close(fig)
    return all_results


if __name__ == "__main__":
    out = run()
    for ek, d in out.items():
        print(f"=== {ek} ===")
        for name, v in d.items():
            print(f"  {name:11s} iters={v['iters']:3d} work={v['work_units']:6.1f} res={v['final_rel_res']:.2e} setup={v['setup_ms']:5.2f}ms solve={v['solve_ms']:5.2f}ms conv={v['converged']}")
