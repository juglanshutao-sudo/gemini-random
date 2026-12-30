"""Run P01 1D Heat PDE Solvers Benchmark (CFL sweep, spatial convergence, CN oscillation, single-thread timing)."""
from __future__ import annotations
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import json
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from heat_solvers import (
    solve_heat_ftcs,
    solve_heat_btcs,
    solve_heat_crank_nicolson,
    solve_heat_spectral,
    get_initial_conditions,
    exact_reference_solution,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    alpha = 0.01
    t_end = 0.5
    n_grid = 65  # dx = 1/64
    x = np.linspace(0.0, 1.0, n_grid)
    dx = x[1] - x[0]
    ics = get_initial_conditions(x)

    # 1) CFL r sweep on smooth_sine and square_pulse
    cfl_rs = [0.20, 0.40, 0.48, 0.55, 1.0, 2.5, 5.0]
    methods = ["FTCS (Explicit)", "BTCS (Implicit)", "Crank-Nicolson", "Spectral (DST)"]
    # Warm-up
    u_w = ics["smooth_sine"][1]
    solve_heat_ftcs(u_w, alpha, dx, 0.2 * dx * dx / alpha, 10)
    solve_heat_btcs(u_w, alpha, dx, 0.2 * dx * dx / alpha, 10)
    solve_heat_crank_nicolson(u_w, alpha, dx, 0.2 * dx * dx / alpha, 10)
    solve_heat_spectral(u_w, alpha, t_end)

    summary = {
        "metadata": {
            "alpha": alpha,
            "t_end": t_end,
            "n_grid_cfl": n_grid,
            "cfl_rs": cfl_rs,
            "omp_threads": os.environ.get("OMP_NUM_THREADS", "1"),
        },
        "cfl_sweep": {},
        "regimes_r2": {},
        "timing_ms": {},
    }

    for rkey in ("smooth_sine", "square_pulse"):
        u0 = ics[rkey][1]
        summary["cfl_sweep"][rkey] = {m: [] for m in methods}
        for r_target in cfl_rs:
            dt_raw = r_target * dx * dx / alpha
            n_steps = max(1, int(round(t_end / dt_raw)))
            dt = t_end / n_steps
            r_eff = alpha * dt / (dx * dx)
            u_ref = exact_reference_solution(rkey, x, alpha, t_end)
            sols = {
                "FTCS (Explicit)": solve_heat_ftcs(u0, alpha, dx, dt, n_steps),
                "BTCS (Implicit)": solve_heat_btcs(u0, alpha, dx, dt, n_steps),
                "Crank-Nicolson": solve_heat_crank_nicolson(u0, alpha, dx, dt, n_steps),
                "Spectral (DST)": solve_heat_spectral(u0, alpha, t_end),
            }
            for m, u_hat in sols.items():
                err_l2 = float(np.sqrt(np.mean((u_hat - u_ref) ** 2)))
                overshoot = float(max(0.0, np.max(u_hat) - np.max(u0), np.min(u0) - np.min(u_hat)))
                summary["cfl_sweep"][rkey][m].append({
                    "r_eff": round(r_eff, 4),
                    "n_steps": n_steps,
                    "l2_error": float(f"{min(err_l2, 1e12):.12e}"),
                    "overshoot": float(f"{min(overshoot, 1e12):.12e}"),
                })

    # 2) All 4 regimes at r=0.45 (stable for all) and r=2.0 (stiff/large step)
    for r_tag, r_val in [("r045", 0.45), ("r200", 2.0)]:
        dt_raw = r_val * dx * dx / alpha
        n_steps = max(1, int(round(t_end / dt_raw)))
        dt = t_end / n_steps
        summary["regimes_r2"][r_tag] = {}
        for rkey, (rlabel, u0) in ics.items():
            u_ref = exact_reference_solution(rkey, x, alpha, t_end)
            sols = {
                "FTCS (Explicit)": solve_heat_ftcs(u0, alpha, dx, dt, n_steps),
                "BTCS (Implicit)": solve_heat_btcs(u0, alpha, dx, dt, n_steps),
                "Crank-Nicolson": solve_heat_crank_nicolson(u0, alpha, dx, dt, n_steps),
                "Spectral (DST)": solve_heat_spectral(u0, alpha, t_end),
            }
            summary["regimes_r2"][r_tag][rkey] = {
                m: {
                    "l2_error": float(f"{min(float(np.sqrt(np.mean((u_h - u_ref)**2))), 1e12):.12e}"),
                    "overshoot": float(f"{min(float(max(0.0, np.max(u_h)-np.max(u0), np.min(u0)-np.min(u_h))), 1e12):.12e}"),
                }
                for m, u_h in sols.items()
            }

    # 3) Single-thread runtime scaling vs grid size N at fixed stable r=0.40 (10 repeats, shuffled)
    ns_grid = [33, 65, 129, 257]
    rng = random.Random(2026)
    summary["timing_ms"] = {m: [] for m in methods}
    for ng in ns_grid:
        xg = np.linspace(0.0, 1.0, ng)
        dxg = xg[1] - xg[0]
        u0g = np.sin(np.pi * xg) + 0.5 * np.sin(3.0 * np.pi * xg)
        dtg = 0.40 * dxg * dxg / alpha
        steps_g = min(200, max(10, int(round(0.2 / dtg))))
        t_g = steps_g * dtg
        runners = {
            "FTCS (Explicit)": lambda: solve_heat_ftcs(u0g, alpha, dxg, dtg, steps_g),
            "BTCS (Implicit)": lambda: solve_heat_btcs(u0g, alpha, dxg, dtg, steps_g),
            "Crank-Nicolson": lambda: solve_heat_crank_nicolson(u0g, alpha, dxg, dtg, steps_g),
            "Spectral (DST)": lambda: solve_heat_spectral(u0g, alpha, t_g),
        }
        ts = {m: [] for m in methods}
        for _ in range(12):
            order = list(methods)
            rng.shuffle(order)
            for m in order:
                t0 = time.perf_counter()
                runners[m]()
                ts[m].append((time.perf_counter() - t0) * 1000.0)
        for m in methods:
            arr = np.array(ts[m])
            summary["timing_ms"][m].append({
                "n_grid": ng,
                "n_steps": steps_g,
                "ms_median": round(float(np.median(arr)), 4),
                "ms_p25": round(float(np.percentile(arr, 25)), 4),
                "ms_p75": round(float(np.percentile(arr, 75)), 4),
            })

    (out_dir / "heat_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # 4-panel chart
    colors = {"FTCS (Explicit)": "#c0392b", "BTCS (Implicit)": "#2980b9", "Crank-Nicolson": "#1f7a5c", "Spectral (DST)": "#8e44ad"}
    styles = {"FTCS (Explicit)": ("o", "-"), "BTCS (Implicit)": ("s", "--"), "Crank-Nicolson": ("D", "-"), "Spectral (DST)": ("^", "-.")}
    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.2), dpi=160)
    ax0, ax1, ax2, ax3 = axes.flatten()

    # Panel A: L2 error vs CFL r on smooth_sine
    for m in methods:
        rows = summary["cfl_sweep"]["smooth_sine"][m]
        rs = [r["r_eff"] for r in rows]
        errs = [max(r["l2_error"], 1e-16) for r in rows]
        mk, ls = styles[m]
        ax0.plot(rs, errs, marker=mk, linestyle=ls, color=colors[m], lw=2.1, ms=6.2, label=m)
    ax0.axvline(0.5, color="#555555", linestyle=":", lw=1.4, label="CFL Limit $r=0.5$")
    ax0.set_xscale("log"); ax0.set_yscale("log")
    ax0.set_title("A. Smooth Sine: $L_2$ Error vs CFL Number $r$", fontsize=11, fontweight="bold")
    ax0.set_xlabel("CFL Number $r = \\alpha \\Delta t / \\Delta x^2$ (log)")
    ax0.set_ylabel("$L_2$ Error vs Analytic (log)")
    ax0.grid(True, which="both", alpha=0.25)
    ax0.legend(fontsize=8, loc="lower right")

    # Panel B: Square Pulse Overshoot (CN ringing vs BTCS monotonicity)
    for m in ["BTCS (Implicit)", "Crank-Nicolson", "Spectral (DST)"]:
        rows = summary["cfl_sweep"]["square_pulse"][m]
        rs = [r["r_eff"] for r in rows]
        ov = [max(r["overshoot"], 1e-8) for r in rows]
        mk, ls = styles[m]
        ax1.plot(rs, ov, marker=mk, linestyle=ls, color=colors[m], lw=2.1, ms=6.2, label=m)
    ax1.axhline(1e-8, color="#666666", linestyle=":", lw=1.2, label="Zero-overshoot floor ($10^{-8}$)")
    ax1.set_xscale("log"); ax1.set_yscale("log")
    ax1.set_ylim(4e-9, 1.0)
    ax1.set_title("B. Discontinuous Pulse: Overshoot vs $r$ (CN Ringing)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("CFL Number $r$ (log)")
    ax1.set_ylabel("Max Overshoot (log, floor $10^{-8}$)")
    ax1.grid(True, which="both", alpha=0.25)
    ax1.legend(fontsize=8, loc="upper left")

    # Panel C: L2 Error across 4 Regimes at r=0.45 (all stable)
    rkeys = ["smooth_sine", "square_pulse", "high_freq_stiff", "triangle_kink"]
    rlabels = ["Smooth\nSine", "Square\nPulse", "High-Freq\nsin(11πx)", "Triangle\nKink"]
    xp = np.arange(len(rkeys))
    offs = [-0.21, -0.07, 0.07, 0.21]
    for off, m in zip(offs, methods):
        vals = [max(summary["regimes_r2"]["r045"][rk][m]["l2_error"], 1e-16) for rk in rkeys]
        mk, _ = styles[m]
        ax2.plot(xp + off, vals, marker=mk, linestyle="None", color=colors[m], ms=8, label=m)
    ax2.set_yscale("log")
    ax2.set_xticks(xp); ax2.set_xticklabels(rlabels, fontsize=9)
    ax2.set_title("C. $L_2$ Error Across 4 Regimes ($r=0.45$, All Stable)", fontsize=11, fontweight="bold")
    ax2.set_ylabel("$L_2$ Error (log)")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(fontsize=8, loc="lower left")

    # Panel D: Single-Thread Runtime vs Grid Size N (Zero-Base + IQR)
    for m in methods:
        rows = summary["timing_ms"][m]
        ns_v = [r["n_grid"] for r in rows]
        med = [r["ms_median"] for r in rows]
        p25 = [r["ms_p25"] for r in rows]
        p75 = [r["ms_p75"] for r in rows]
        mk, ls = styles[m]
        ax3.plot(ns_v, med, marker=mk, linestyle=ls, color=colors[m], lw=2.1, ms=6.2, label=m)
        ax3.fill_between(ns_v, p25, p75, color=colors[m], alpha=0.14)
    ax3.set_ylim(bottom=0.0)
    ax3.set_title("D. Single-Thread Runtime vs Grid Size $N$ (Median & IQR)", fontsize=11, fontweight="bold")
    ax3.set_xlabel("Spatial Grid Points $N$")
    ax3.set_ylabel("Solve Time (ms)")
    ax3.grid(True, alpha=0.25)
    ax3.legend(fontsize=8, loc="upper left")

    fig.suptitle("1D Heat PDE Solvers: CFL Stability, Crank-Nicolson Ringing & Spectral Precision", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_dir / "heat_benchmark.png")
    plt.close(fig)
    print("P01 heat PDE benchmark complete.")


if __name__ == "__main__":
    main()
