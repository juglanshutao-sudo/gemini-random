"""Run P01 2D Anisotropic Poisson solver benchmark and generate metrics + plot."""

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

        t0 = time.perf_counter()
        res_cg = solve_cg(A, b, tol=tol, max_iter=300)
        t_cg = (time.perf_counter() - t0) * 1000.0
        solvers["CG"] = (res_cg, t_cg, res_cg["matvecs"])

        t0 = time.perf_counter()
        jac = make_jacobi_precond(A)
        res_jac = solve_cg(A, b, tol=tol, max_iter=300, M_inv=jac)
        t_jac = (time.perf_counter() - t0) * 1000.0
        solvers["PCG-Jacobi"] = (res_jac, t_jac, res_jac["matvecs"])

        t0 = time.perf_counter()
        ic0 = make_ic0_precond(A)
        res_ic0 = solve_cg(A, b, tol=tol, max_iter=300, M_inv=ic0)
        t_ic0 = (time.perf_counter() - t0) * 1000.0
        solvers["PCG-IC0"] = (res_ic0, t_ic0, res_ic0["matvecs"])

        t0 = time.perf_counter()
        res_gmres = solve_gmres(A, b, restart=20, tol=tol, max_matvecs=300)
        t_gmres = (time.perf_counter() - t0) * 1000.0
        solvers["GMRES(20)"] = (res_gmres, t_gmres, res_gmres["matvecs"])

        t0 = time.perf_counter()
        res_mg = solve_multigrid_vcycle(n, b, eps_x=eps, tol=tol, max_cycles=45)
        t_mg = (time.perf_counter() - t0) * 1000.0
        solvers["MG-VCycle"] = (res_mg, t_mg, res_mg["work_units"])

        eps_key = f"eps_{eps}"
        all_results[eps_key] = {}
        for name, (res, ms, work) in solvers.items():
            err = float(np.linalg.norm(res["x"] - u_exact) / np.linalg.norm(u_exact))
            entry = {
                "iters": int(res["iters"]),
                "work_units": float(work),
                "final_rel_res": float(res["residuals"][-1]),
                "rel_solution_err": err,
                "runtime_ms": round(ms, 3),
                "converged": bool(res["residuals"][-1] <= tol),
                "residual_curve": [float(v) for v in res["residuals"]],
            }
            all_results[eps_key][name] = entry
            rows.append({
                "eps_x": eps,
                "solver": name,
                "iters": entry["iters"],
                "work_units": entry["work_units"],
                "final_rel_res": f"{entry['final_rel_res']:.3e}",
                "rel_solution_err": f"{entry['rel_solution_err']:.3e}",
                "runtime_ms": entry["runtime_ms"],
                "converged": entry["converged"],
            })

    (RESULTS_DIR / "metrics.json").write_text(json.dumps(all_results, indent=2), encoding="utf-8")
    with (RESULTS_DIR / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), sharey=True)
    colors = {"CG": "#d62728", "PCG-Jacobi": "#ff7f0e", "PCG-IC0": "#2ca02c", "GMRES(20)": "#9467bd", "MG-VCycle": "#1f77b4"}
    for ax, eps in zip(axes, eps_list):
        eps_key = f"eps_{eps}"
        for name, entry in all_results[eps_key].items():
            curve = np.maximum(np.array(entry["residual_curve"]), 1e-12)
            ax.semilogy(range(len(curve)), curve, label=f"{name} ({entry['runtime_ms']:.1f}ms)", color=colors[name], lw=2)
        ax.axhline(tol, color="gray", ls="--", lw=1, label="tol=1e-8")
        ax.set_title(f"Anisotropy eps_x = {eps} (31x31 grid)")
        ax.set_xlabel("Iterations / V-Cycles")
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8, loc="best")
    axes[0].set_ylabel("Relative Residual ||r|| / ||b||")
    fig.suptitle("2D Anisotropic Poisson PDE: CG vs PCG-IC0 vs GMRES(20) vs Geometric Multigrid", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "poisson_solvers_bench.png", dpi=150)
    plt.close(fig)
    return all_results


if __name__ == "__main__":
    out = run()
    for ek, d in out.items():
        print(f"=== {ek} ===")
        for name, v in d.items():
            print(f"  {name:12s} iters={v['iters']:3d} work={v['work_units']:6.1f} res={v['final_rel_res']:.2e} ms={v['runtime_ms']:6.2f}")
