#!/usr/bin/env python3
"""
Exploratory Lab P15: Iterative Linear Solvers on 2D SPD Poisson System (Jacobi vs Gauss-Seidel vs Optimal SOR vs CG).
Uses zero-copy padded strided NumPy slices for fair wall-clock comparison across all solvers,
theoretical optimal omega_opt = 2 / (1 + sin(pi / (N+1))) for SOR, and uniform per-iteration residual checks.
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


SEEDS = [401 + i * 31 for i in range(12)]
GRID = 24  # 24x24 interior grid => 576 unknowns
TOL = 1e-6
MAX_ITER = 4000
OMEGA_OPT = 2.0 / (1.0 + math.sin(math.pi / (GRID + 1)))  # ~1.7772


def apply_poisson_padded(u: np.ndarray) -> np.ndarray:
    """Apply 5-point Dirichlet Laplacian on interior of padded (N+2, N+2) array."""
    return 4.0 * u[1:-1, 1:-1] - u[:-2, 1:-1] - u[2:, 1:-1] - u[1:-1, :-2] - u[1:-1, 2:]


def solve_jacobi(b: np.ndarray, tol: float = TOL, max_iter: int = MAX_ITER) -> Tuple[int, float]:
    n = b.shape[0]
    u = np.zeros((n + 2, n + 2), dtype=np.float64)
    u_next = np.zeros_like(u)
    b_norm = float(np.linalg.norm(b))
    for k in range(1, max_iter + 1):
        u_next[1:-1, 1:-1] = 0.25 * (
            b + u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]
        )
        u, u_next = u_next, u
        res = float(np.linalg.norm(b - apply_poisson_padded(u))) / b_norm
        if res < tol:
            return k, res
    return max_iter, float(np.linalg.norm(b - apply_poisson_padded(u))) / b_norm


def solve_rb_sor(b: np.ndarray, omega: float, tol: float = TOL, max_iter: int = MAX_ITER) -> Tuple[int, float]:
    """Zero-copy strided Red-Black Gauss-Seidel (omega=1.0) / SOR (omega=OMEGA_OPT)."""
    n = b.shape[0]
    u = np.zeros((n + 2, n + 2), dtype=np.float64)
    b_norm = float(np.linalg.norm(b))
    om1 = 1.0 - omega
    om4 = 0.25 * omega

    # Pre-sliced views into b for 4 checkerboard sub-lattices
    b_ee = b[0::2, 0::2]
    b_oo = b[1::2, 1::2]
    b_eo = b[0::2, 1::2]
    b_oe = b[1::2, 0::2]

    for k in range(1, max_iter + 1):
        # Red sub-lattice: (even, even) and (odd, odd) in 0-based interior coords => (1::2, 1::2) and (2::2, 2::2) in padded
        u[1:-1:2, 1:-1:2] = om1 * u[1:-1:2, 1:-1:2] + om4 * (
            b_ee + u[0:-2:2, 1:-1:2] + u[2::2, 1:-1:2] + u[1:-1:2, 0:-2:2] + u[1:-1:2, 2::2]
        )
        u[2:-1:2, 2:-1:2] = om1 * u[2:-1:2, 2:-1:2] + om4 * (
            b_oo + u[1:-2:2, 2:-1:2] + u[3::2, 2:-1:2] + u[2:-1:2, 1:-2:2] + u[2:-1:2, 3::2]
        )
        # Black sub-lattice: (even, odd) and (odd, even)
        u[1:-1:2, 2:-1:2] = om1 * u[1:-1:2, 2:-1:2] + om4 * (
            b_eo + u[0:-2:2, 2:-1:2] + u[2::2, 2:-1:2] + u[1:-1:2, 1:-2:2] + u[1:-1:2, 3::2]
        )
        u[2:-1:2, 1:-1:2] = om1 * u[2:-1:2, 1:-1:2] + om4 * (
            b_oe + u[1:-2:2, 1:-1:2] + u[3::2, 1:-1:2] + u[2:-1:2, 0:-2:2] + u[2:-1:2, 2::2]
        )
        res = float(np.linalg.norm(b - apply_poisson_padded(u))) / b_norm
        if res < tol:
            return k, res
    return max_iter, float(np.linalg.norm(b - apply_poisson_padded(u))) / b_norm


def solve_cg(b: np.ndarray, tol: float = TOL, max_iter: int = MAX_ITER) -> Tuple[int, float]:
    n = b.shape[0]
    u = np.zeros((n, n), dtype=np.float64)
    p = np.zeros((n + 2, n + 2), dtype=np.float64)
    r = b.copy()
    p[1:-1, 1:-1] = r
    rs_old = float(np.sum(r * r))
    b_norm = math.sqrt(rs_old)
    for k in range(1, max_iter + 1):
        ap = apply_poisson_padded(p)
        p_int = p[1:-1, 1:-1]
        alpha = rs_old / float(np.sum(p_int * ap))
        u += alpha * p_int
        r -= alpha * ap
        rs_new = float(np.sum(r * r))
        rel = math.sqrt(rs_new) / b_norm
        if rel < tol:
            return k, rel
        p[1:-1, 1:-1] = r + (rs_new / rs_old) * p_int
        rs_old = rs_new
    return max_iter, math.sqrt(rs_old) / b_norm


def gen_rhs(seed: int, n: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, math.pi, n)
    xx, yy = np.meshgrid(x, x)
    smooth = np.sin(xx) * np.sin(yy) + 0.4 * np.sin(2.0 * xx) * np.sin(3.0 * yy)
    noise = rng.normal(0.0, 0.25, size=(n, n))
    return smooth + noise


def run_benchmark(out_dir: Path) -> Dict[str, object]:
    sor_key = f"SOR(w*={OMEGA_OPT:.3f})"
    solvers = {
        "Jacobi": lambda b: solve_jacobi(b),
        "Gauss-Seidel": lambda b: solve_rb_sor(b, omega=1.0),
        sor_key: lambda b: solve_rb_sor(b, omega=OMEGA_OPT),
        "CG": lambda b: solve_cg(b),
    }

    # Warmup
    wb = gen_rhs(1, 12)
    for fn in solvers.values():
        fn(wb)
    gc.collect()

    iters_raw: Dict[str, List[int]] = {k: [] for k in solvers}
    times_raw: Dict[str, List[float]] = {k: [] for k in solvers}
    res_raw: Dict[str, List[float]] = {k: [] for k in solvers}

    for s in SEEDS:
        b = gen_rhs(s, GRID)
        for name, fn in solvers.items():
            t0 = time.perf_counter()
            it, res = fn(b)
            dt = (time.perf_counter() - t0) * 1000.0
            iters_raw[name].append(it)
            times_raw[name].append(dt)
            res_raw[name].append(res)

    summary: Dict[str, Dict[str, float]] = {}
    for name in solvers:
        iarr = np.array(iters_raw[name], dtype=np.float64)
        tarr = np.array(times_raw[name], dtype=np.float64)
        summary[name] = {
            "iters_mean": round(float(iarr.mean()), 2),
            "iters_std": round(float(iarr.std(ddof=1)), 2),
            "time_ms_mean": round(float(tarr.mean()), 3),
            "time_ms_std": round(float(tarr.std(ddof=1)), 3),
            "final_rel_res_max": float(max(res_raw[name])),
        }

    cg_it = summary["CG"]["iters_mean"]
    jac_it = summary["Jacobi"]["iters_mean"]
    sor_it = summary[sor_key]["iters_mean"]
    cg_t = summary["CG"]["time_ms_mean"]
    sor_t = summary[sor_key]["time_ms_mean"]

    h1_cg_vs_jac = (jac_it / cg_it) >= 10.0
    h2_cg_vs_sor = (sor_it / cg_it) >= 2.0
    h3_cg_fastest_wall = cg_t <= min(summary[k]["time_ms_mean"] for k in solvers)

    checks = {
        "H1_cg_10x_fewer_iters_than_jacobi": h1_cg_vs_jac,
        "H2_cg_2x_fewer_iters_than_optimal_sor": h2_cg_vs_sor,
        "H3_cg_fastest_wall_clock": h3_cg_fastest_wall,
        "jacobi_to_cg_iter_ratio": round(jac_it / cg_it, 2),
        "sor_to_cg_iter_ratio": round(sor_it / cg_it, 2),
        "sor_to_cg_time_ratio": round(sor_t / cg_t, 2),
    }

    if h1_cg_vs_jac and h2_cg_vs_sor and h3_cg_fastest_wall:
        verdict, verdict_en = "成立", "Supported"
    elif h1_cg_vs_jac or h2_cg_vs_sor or h3_cg_fastest_wall:
        verdict, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict, verdict_en = "已否证", "Refuted"

    results = {
        "experiment": "SPD 2D Poisson Solvers: Jacobi vs Gauss-Seidel vs Optimal SOR vs CG",
        "seeds": SEEDS,
        "parameters": {"grid": f"{GRID}x{GRID}", "unknowns": GRID * GRID, "tol": TOL, "omega_opt": round(OMEGA_OPT, 4)},
        "hypothesis": "Conjugate Gradient converges in >=10x fewer iterations than Jacobi and >=2x fewer iterations than optimal SOR (w*=1.777), while achieving the fastest wall-clock time.",
        "checks": checks,
        "official_verdict": verdict,
        "verdict_en": verdict_en,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    names = ["Jacobi", "Gauss-Seidel", sor_key, "CG"]
    colors = ["#ef4444", "#f59e0b", "#0284c7", "#059669"]

    for ax, (mkey, skey, ylabel, title) in zip(
        axes,
        [
            ("iters_mean", "iters_std", "Iterations to Rel. Residual < 1e-6", "Iterations to Convergence (Lower is Better)"),
            ("time_ms_mean", "time_ms_std", "Wall-Clock Time (ms)", "Wall-Clock Solve Time (Lower is Better)"),
        ],
    ):
        means = [summary[n][mkey] for n in names]
        stds = [summary[n][skey] for n in names]
        x = np.arange(len(names))
        bars = ax.bar(x, means, yerr=stds, capsize=5, color=colors, width=0.58, edgecolor="#1e293b", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(names, fontsize=9.5, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylim(0, max(means) + max(stds) + max(means) * 0.22)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        for bar, m, sd in zip(bars, means, stds):
            fmt = f"{m:.0f}" if "iters" in mkey else f"{m:.1f}ms"
            ax.text(bar.get_x() + bar.get_width() / 2, m + sd + max(means) * 0.03, fmt, ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    fig.suptitle(f"2D Poisson Solver 12-Seed Benchmark ({GRID}x{GRID}, tol=1e-6) | Verdict: {verdict_en}", fontsize=12.5, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    return results


def run_self_test() -> int:
    b = gen_rhs(42, 8)
    it_cg, res_cg = solve_cg(b, tol=1e-8)
    it_gs, res_gs = solve_rb_sor(b, omega=1.0, tol=1e-8)
    it_sor, res_sor = solve_rb_sor(b, omega=1.5, tol=1e-8)
    assert res_cg < 1e-8 and res_gs < 1e-8 and res_sor < 1e-8
    assert it_cg < it_gs
    print("[PASS] P15 linear solver self-test passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    res = run_benchmark(Path(__file__).resolve().parent)
    print(f"[DONE] P15 Verdict={res['official_verdict']} ({res['verdict_en']}) | checks={res['checks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
