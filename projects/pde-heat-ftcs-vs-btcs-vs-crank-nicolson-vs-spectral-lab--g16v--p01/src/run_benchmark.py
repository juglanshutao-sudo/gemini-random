"""V2 Benchmark for 1D Heat PDE: CFL stability (with Nyquist perturbation), CN TV-Ringing, Regimes & LAPACK Timing."""
from __future__ import annotations
import json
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
    exact_reference_solution,
    total_variation,
)


def make_initial(regime: str, x: np.ndarray, add_nyquist_eps: float = 0.0) -> np.ndarray:
    if regime == "smooth_sine":
        u0 = np.sin(np.pi * x) + 0.5 * np.sin(3.0 * np.pi * x)
    elif regime == "high_freq_stiff":
        u0 = np.sin(np.pi * x) + 0.6 * np.sin(9.0 * np.pi * x) + 0.4 * np.sin(17.0 * np.pi * x)
    elif regime == "square_pulse":
        u0 = np.where((x >= 0.25) & (x <= 0.75), 1.0, 0.0)
    elif regime == "triangle_kink":
        u0 = 1.0 - 2.0 * np.abs(x - 0.5)
    else:
        raise ValueError(regime)
    if add_nyquist_eps > 0.0:
        idx = np.arange(len(x))
        u0 = u0 + add_nyquist_eps * ((-1.0) ** idx)
    u0[0] = 0.0
    u0[-1] = 0.0
    return u0


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    alpha = 0.01
    n_grid = 65
    x = np.linspace(0.0, 1.0, n_grid)
    dx = x[1] - x[0]

    # Panel A: Smooth Sine CFL sweep with tiny 1e-6 Nyquist perturbation so r>0.5 genuinely triggers CFL blowup
    t_end_smooth = 0.5
    cfl_rs_smooth = [0.2, 0.4, 0.48, 0.55, 0.75, 1.0, 2.0, 4.0]
    u0_smooth = make_initial("smooth_sine", x, add_nyquist_eps=1e-6)
    u_ref_smooth = exact_reference_solution("smooth_sine", x, alpha, t_end_smooth)

    # Panel B: Discontinuous Square Pulse at short t_end=0.05 with large r to expose Crank-Nicolson TV Ringing
    t_end_ring = 0.4
    cfl_rs_ring = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0]
    u0_pulse = make_initial("square_pulse", x)
    tv0_pulse = total_variation(u0_pulse)
    u_ref_pulse = exact_reference_solution("square_pulse", x, alpha, t_end_ring)

    methods = ["FTCS (Explicit)", "BTCS (Implicit)", "Crank-Nicolson", "Spectral (DST)"]
    metrics = {
        "metadata": {
            "alpha": alpha, "n_grid": n_grid, "dx": dx,
            "t_end_smooth": t_end_smooth, "t_end_ring": t_end_ring,
            "cfl_rs_smooth": cfl_rs_smooth, "cfl_rs_ring": cfl_rs_ring,
            "linear_solver": "scipy.linalg.solve_banded (LAPACK)",
            "nyquist_perturbation_smooth": 1e-6,
            "square_pulse_support": [0.25, 0.75],
        },
        "cfl_smooth": {m: [] for m in methods},
        "cn_ringing_pulse": {m: [] for m in methods},
        "regimes_r045": {},
        "timing_ms": {m: [] for m in methods},
    }

    for r_target in cfl_rs_smooth:
        dt_t = r_target * dx * dx / alpha
        n_steps = max(4, int(round(t_end_smooth / dt_t)))
        dt = t_end_smooth / n_steps
        r_eff = alpha * dt / (dx * dx)
        for m in methods:
            if m == "FTCS (Explicit)":
                u_hat = solve_heat_ftcs(u0_smooth, alpha, dx, dt, n_steps)
            elif m == "BTCS (Implicit)":
                u_hat = solve_heat_btcs(u0_smooth, alpha, dx, dt, n_steps)
            elif m == "Crank-Nicolson":
                u_hat = solve_heat_crank_nicolson(u0_smooth, alpha, dx, dt, n_steps)
            else:
                u_hat = solve_heat_spectral(u0_smooth, alpha, t_end_smooth)
            diverged = bool((not np.all(np.isfinite(u_hat))) or np.max(np.abs(u_hat)) > 1e6)
            l2 = float("inf") if diverged else float(np.sqrt(np.mean((u_hat - u_ref_smooth) ** 2)))
            metrics["cfl_smooth"][m].append({
                "r_target": r_target, "r_eff": round(r_eff, 4), "n_steps": n_steps,
                "diverged": diverged, "l2_error": None if diverged else round(l2, 10),
            })

    for r_target in cfl_rs_ring:
        dt_t = r_target * dx * dx / alpha
        n_steps = max(1, int(round(t_end_ring / dt_t)))
        dt = t_end_ring / n_steps
        r_eff = alpha * dt / (dx * dx)
        for m in methods:
            if m == "FTCS (Explicit)":
                u_hat = solve_heat_ftcs(u0_pulse, alpha, dx, dt, n_steps)
            elif m == "BTCS (Implicit)":
                u_hat = solve_heat_btcs(u0_pulse, alpha, dx, dt, n_steps)
            elif m == "Crank-Nicolson":
                u_hat = solve_heat_crank_nicolson(u0_pulse, alpha, dx, dt, n_steps)
            else:
                u_hat = solve_heat_spectral(u0_pulse, alpha, t_end_ring)
            diverged = bool((not np.all(np.isfinite(u_hat))) or np.max(np.abs(u_hat)) > 1e6)
            tv_ex = None if diverged else max(0.0, total_variation(u_hat) - tv0_pulse)
            l2 = None if diverged else float(np.sqrt(np.mean((u_hat - u_ref_pulse) ** 2)))
            metrics["cn_ringing_pulse"][m].append({
                "r_target": r_target, "r_eff": round(r_eff, 4), "n_steps": n_steps,
                "diverged": diverged,
                "tv_excess": None if diverged else round(tv_ex, 6),
                "l2_error": None if diverged else round(l2, 8),
            })

    for reg in ["smooth_sine", "square_pulse", "triangle_kink", "high_freq_stiff"]:
        u0 = make_initial(reg, x)
        u_ref = exact_reference_solution(reg, x, alpha, t_end_smooth)
        dt_t = 0.45 * dx * dx / alpha
        n_steps = max(4, int(round(t_end_smooth / dt_t)))
        dt = t_end_smooth / n_steps
        metrics["regimes_r045"][reg] = {}
        for m in methods:
            if m == "FTCS (Explicit)":
                u_hat = solve_heat_ftcs(u0, alpha, dx, dt, n_steps)
            elif m == "BTCS (Implicit)":
                u_hat = solve_heat_btcs(u0, alpha, dx, dt, n_steps)
            elif m == "Crank-Nicolson":
                u_hat = solve_heat_crank_nicolson(u0, alpha, dx, dt, n_steps)
            else:
                u_hat = solve_heat_spectral(u0, alpha, t_end_smooth)
            l2 = float(np.sqrt(np.mean((u_hat - u_ref) ** 2)))
            metrics["regimes_r045"][reg][m] = {"l2_error": round(l2, 10)}

    # Timing vs Grid Size N with fixed n_steps=100 (same physical work per step, no arbitrary truncation)
    grid_sizes = [33, 65, 129, 257, 513]
    fixed_steps = 100
    for ng in grid_sizes:
        xg = np.linspace(0.0, 1.0, ng)
        dxg = xg[1] - xg[0]
        dtg = 0.4 * dxg * dxg / alpha
        u0g = make_initial("smooth_sine", xg)
        for m in methods:
            times = []
            for _ in range(9):
                t0 = time.perf_counter()
                if m == "FTCS (Explicit)":
                    solve_heat_ftcs(u0g, alpha, dxg, dtg, fixed_steps)
                elif m == "BTCS (Implicit)":
                    solve_heat_btcs(u0g, alpha, dxg, dtg, fixed_steps)
                elif m == "Crank-Nicolson":
                    solve_heat_crank_nicolson(u0g, alpha, dxg, dtg, fixed_steps)
                else:
                    solve_heat_spectral(u0g, alpha, fixed_steps * dtg)
                times.append((time.perf_counter() - t0) * 1000.0)
            metrics["timing_ms"][m].append({
                "n_grid": ng, "n_steps": fixed_steps,
                "median_ms": round(float(np.median(times)), 4),
                "p25_ms": round(float(np.percentile(times, 25)), 4),
                "p75_ms": round(float(np.percentile(times, 75)), 4),
            })

    (out_dir / "heat_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 4-panel V2 chart
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.8), dpi=160)
    colors = {
        "FTCS (Explicit)": "#dc2626",
        "BTCS (Implicit)": "#2563eb",
        "Crank-Nicolson": "#d97706",
        "Spectral (DST)": "#059669",
    }
    markers = {"FTCS (Explicit)": "o", "BTCS (Implicit)": "s", "Crank-Nicolson": "^", "Spectral (DST)": "D"}

    # Panel A: CFL Stability (Smooth + 1e-6 Nyquist perturbation)
    ax = axes[0, 0]
    for m in methods:
        rows = metrics["cfl_smooth"][m]
        xs = [row["r_eff"] for row in rows if not row["diverged"]]
        ys = [max(1e-16, row["l2_error"]) for row in rows if not row["diverged"]]
        ax.plot(xs, ys, marker=markers[m], color=colors[m], lw=2.0, label=m)
        div_xs = [row["r_eff"] for row in rows if row["diverged"]]
        if div_xs:
            ax.scatter(div_xs, [1e2] * len(div_xs), marker="x", s=70, color=colors[m], zorder=6, label=f"{m} (Diverged)")
    ax.axvline(0.5, color="#111827", ls="--", lw=1.3, label="CFL Limit r = 0.5")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([0.2, 0.5, 1.0, 2.0, 4.0])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_title("A. Smooth Sine (+1e-6 Nyquist): L2 Error vs CFL r (Deterministic)")
    ax.set_xlabel("Effective CFL Number r = α·Δt / Δx²")
    ax.set_ylabel("L2 Error vs Analytic (log)")
    ax.legend(fontsize=7.6, loc="center right")

    # Panel B: Square Pulse CN Ringing measured via Total Variation Excess ΔTV
    ax = axes[0, 1]
    for m in ["BTCS (Implicit)", "Crank-Nicolson", "Spectral (DST)"]:
        rows = metrics["cn_ringing_pulse"][m]
        xs = [row["r_eff"] for row in rows]
        ys = [row["tv_excess"] for row in rows]
        ax.plot(xs, ys, marker=markers[m], color=colors[m], lw=2.0, label=m)
    ax.axvline(0.5, color="#111827", ls="--", lw=1.2, label="FTCS CFL r = 0.5 (FTCS diverges >0.5)")
    ax.set_xscale("log")
    ax.set_xticks([0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_title("B. Discontinuous Pulse (t=0.40): Non-Monotone Ringing ΔTV = max(0, TV−TV₀)")
    ax.set_xlabel("Effective CFL Number r")
    ax.set_ylabel("Total Variation Excess ΔTV (0 = strictly TVD)")
    ax.legend(fontsize=7.8, loc="upper left")

    # Panel C: Regime L2 Error at stable r=0.45 (legend placed cleanly at top)
    ax = axes[1, 0]
    regs = ["smooth_sine", "square_pulse", "triangle_kink", "high_freq_stiff"]
    reg_labels = ["Smooth Sine", "Square [0.25,0.75]", "Triangle Kink", "High-Freq Stiff"]
    xpos = np.arange(len(regs))
    for i, m in enumerate(methods):
        vals = [max(1e-16, metrics["regimes_r045"][r][m]["l2_error"]) for r in regs]
        ax.plot(xpos + (i - 1.5) * 0.14, vals, marker=markers[m], ls="none", ms=8, color=colors[m], label=m)
    ax.set_yscale("log")
    ax.set_ylim(1e-17, 1e0)
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels, fontsize=8.5)
    ax.set_title("C. Regime Accuracy at Stable r = 0.45 (t = 0.5)")
    ax.set_ylabel("L2 Error vs Analytic (log)")
    ax.legend(fontsize=7.8, loc="upper right", ncol=2, framealpha=0.92)

    # Panel D: LAPACK-backed Timing vs Grid Size N (log-y, fixed 100 steps)
    ax = axes[1, 1]
    for m in methods:
        rows = metrics["timing_ms"][m]
        ns = [r["n_grid"] for r in rows]
        med = [r["median_ms"] for r in rows]
        p25 = [r["p25_ms"] for r in rows]
        p75 = [r["p75_ms"] for r in rows]
        ax.plot(ns, med, marker=markers[m], color=colors[m], lw=2.0, label=m)
        ax.fill_between(ns, p25, p75, color=colors[m], alpha=0.18)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(grid_sizes)
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_title("D. Single-Thread Runtime vs Grid N (LAPACK solve_banded, 100 steps, IQR)")
    ax.set_xlabel("Spatial Grid Points N")
    ax.set_ylabel("Runtime (ms, log, Median & IQR)")
    ax.legend(fontsize=7.8, loc="upper left")

    fig.suptitle("1D Heat PDE Solvers (V2): CFL Stability, Crank-Nicolson ΔTV Ringing & LAPACK Runtime", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_dir / "heat_benchmark.png")
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    main()
