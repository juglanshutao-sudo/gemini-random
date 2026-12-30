#!/usr/bin/env python3
"""Exploratory Lab P12: 2D Poisson SPD Linear System — Jacobi vs Gauss-Seidel vs Optimal SOR vs Conjugate Gradient."""
import argparse, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def apply_laplacian_2d(u):
    # u is (m, m) interior grid with zero Dirichlet boundary
    out = 4.0 * u
    out[1:, :] -= u[:-1, :]
    out[:-1, :] -= u[1:, :]
    out[:, 1:] -= u[:, :-1]
    out[:, :-1] -= u[:, 1:]
    return out

def rel_residual(u, b):
    r = b - apply_laplacian_2d(u)
    return float(np.linalg.norm(r) / np.linalg.norm(b))

def solve_jacobi(b, tol=1e-8, max_iter=5000):
    u = np.zeros_like(b)
    bnorm = float(np.linalg.norm(b))
    if bnorm == 0.0:
        return u, 0, 0.0
    for it in range(1, max_iter + 1):
        nb = np.zeros_like(u)
        nb[1:, :] += u[:-1, :]
        nb[:-1, :] += u[1:, :]
        nb[:, 1:] += u[:, :-1]
        nb[:, :-1] += u[:, 1:]
        u_new = 0.25 * (b + nb)
        u = u_new
        if it % 5 == 0 or it == max_iter:
            res = float(np.linalg.norm(b - apply_laplacian_2d(u)) / bnorm)
            if res <= tol:
                return u, it, res
    return u, max_iter, rel_residual(u, b)

def solve_rb_sor(b, omega=1.0, tol=1e-8, max_iter=5000):
    # Vectorized Red-Black Gauss-Seidel (omega=1.0) / Optimal SOR (omega=w_opt)
    m = b.shape[0]
    u = np.zeros_like(b)
    bnorm = float(np.linalg.norm(b))
    idx = np.indices((m, m))
    red = (idx[0] + idx[1]) % 2 == 0
    black = ~red
    for it in range(1, max_iter + 1):
        for mask in (red, black):
            nb = np.zeros_like(u)
            nb[1:, :] += u[:-1, :]
            nb[:-1, :] += u[1:, :]
            nb[:, 1:] += u[:, :-1]
            nb[:, :-1] += u[:, 1:]
            u[mask] = (1.0 - omega) * u[mask] + omega * 0.25 * (b[mask] + nb[mask])
        if it % 2 == 0 or it == max_iter:
            res = float(np.linalg.norm(b - apply_laplacian_2d(u)) / bnorm)
            if res <= tol:
                return u, it, res
    return u, max_iter, rel_residual(u, b)

def solve_cg(b, tol=1e-8, max_iter=5000):
    u = np.zeros_like(b)
    r = b.copy()
    p = r.copy()
    rs_old = float(np.sum(r * r))
    bnorm = math.sqrt(rs_old)
    if bnorm == 0.0:
        return u, 0, 0.0
    for it in range(1, max_iter + 1):
        Ap = apply_laplacian_2d(p)
        alpha = rs_old / float(np.sum(p * Ap))
        u += alpha * p
        r -= alpha * Ap
        rs_new = float(np.sum(r * r))
        res = math.sqrt(rs_new) / bnorm
        if res <= tol:
            return u, it, res
        p = r + (rs_new / rs_old) * p
        rs_old = rs_new
    return u, max_iter, rel_residual(u, b)

def run_self_test():
    rng = np.random.default_rng(1912)
    b = rng.standard_normal((12, 12))
    w_opt = 2.0 / (1.0 + math.sin(math.pi / 13.0))
    u_j, it_j, r_j = solve_jacobi(b)
    u_gs, it_gs, r_gs = solve_rb_sor(b, 1.0)
    u_sor, it_sor, r_sor = solve_rb_sor(b, w_opt)
    u_cg, it_cg, r_cg = solve_cg(b)
    assert max(r_j, r_gs, r_sor, r_cg) <= 1e-8
    assert float(np.linalg.norm(u_cg - u_sor)) < 1e-6
    print(json.dumps({"self_test": "PASS", "iters": {"Jacobi": it_j, "GS": it_gs, "SOR": it_sor, "CG": it_cg}}))

def run_benchmark(seeds=12):
    out = {"seeds": seeds, "summary": {}, "derived": {}}
    for sname, m in [("grid_16x16", 16), ("grid_32x32", 32)]:
        w_opt = 2.0 / (1.0 + math.sin(math.pi / (m + 1)))
        solvers = {
            "Jacobi": lambda b: solve_jacobi(b, 1e-8, 6000),
            "Gauss_Seidel": lambda b: solve_rb_sor(b, 1.0, 1e-8, 6000),
            "SOR_Optimal": lambda b: solve_rb_sor(b, w_opt, 1e-8, 6000),
            "Conjugate_Gradient": lambda b: solve_cg(b, 1e-8, 6000),
        }
        acc = {k: {"iters": [], "ms": [], "res": []} for k in solvers}
        for s in range(seeds):
            b = np.random.default_rng(20261912 + s * 41 + m).standard_normal((m, m))
            for k, fn in solvers.items():
                t0 = time.perf_counter()
                _, it, res = fn(b)
                dt = (time.perf_counter() - t0) * 1000.0
                acc[k]["iters"].append(it)
                acc[k]["ms"].append(dt)
                acc[k]["res"].append(res)
        out["summary"][sname] = {
            k: {
                "mean_iters": round(sum(v["iters"]) / seeds, 1),
                "mean_ms": round(sum(v["ms"]) / seeds, 3),
                "max_res": max(v["res"]),
            }
            for k, v in acc.items()
        }
    g16 = out["summary"]["grid_16x16"]
    g32 = out["summary"]["grid_32x32"]
    out["derived"] = {
        "h1_g16_cg_vs_jacobi_iters_pct": round(100.0 * g16["Conjugate_Gradient"]["mean_iters"] / g16["Jacobi"]["mean_iters"], 2),
        "h1_g16_cg_vs_jacobi_speedup_x": round(g16["Jacobi"]["mean_ms"] / g16["Conjugate_Gradient"]["mean_ms"], 2),
        "h2_g32_sor_vs_jacobi_iters_pct": round(100.0 * g32["SOR_Optimal"]["mean_iters"] / g32["Jacobi"]["mean_iters"], 2),
        "h2_g32_cg_mean_iters": g32["Conjugate_Gradient"]["mean_iters"],
        "h2_g32_cg_vs_jacobi_iters_pct": round(100.0 * g32["Conjugate_Gradient"]["mean_iters"] / g32["Jacobi"]["mean_iters"], 2),
        "h2_g32_cg_max_res": g32["Conjugate_Gradient"]["max_res"],
    }
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "results.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, indent=2)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    names = ["Jacobi", "Gauss_Seidel", "SOR_Optimal", "Conjugate_Gradient"]
    colors = ["#ef4444", "#f59e0b", "#10b981", "#0284c7"]
    for ax, (sname, title) in zip(axes, [("grid_16x16", "2D Poisson 16×16 (N=256)"), ("grid_32x32", "2D Poisson 32×32 (N=1024)")]):
        vals = [out["summary"][sname][n]["mean_iters"] for n in names]
        bars = ax.bar(names, vals, color=colors, width=0.58)
        ax.set_yscale("log")
        ax.set_ylim(10, max(vals) * 3.5)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Iterations to 1e-8 Residual (log scale)")
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.tick_params(axis="x", rotation=15, labelsize=9)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width()/2, v * 1.15, f"{v:.0f}", ha="center", va="bottom", fontsize=9)
    fig.suptitle("SPD Linear Solver Convergence (12 Seeds): Jacobi vs Gauss-Seidel vs Optimal SOR vs CG", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(here, "benchmark_plot.png"))
    plt.close(fig)
    print(json.dumps(out["derived"], indent=2))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        run_benchmark(12)
