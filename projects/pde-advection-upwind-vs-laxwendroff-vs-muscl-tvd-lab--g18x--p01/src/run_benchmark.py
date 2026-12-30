"""Single-threaded V2 Benchmark for 1D Linear Advection PDE Solvers (Non-Integer Shift T=0.37)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np

from advection_solvers import (
    exact_advection,
    ic_gaussian,
    ic_square_wave,
    solve_lax_wendroff,
    solve_muscl_tvd,
    solve_spectral_fft,
    solve_upwind,
    total_variation,
)


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    c = 1.0
    L = 1.0
    T = 0.37  # Non-integer fractional shift exposes genuine Spectral FFT Gibbs oscillations
    cfl = 0.8

    ns = [64, 128, 256, 512, 1024]
    solver_names = ["Upwind", "Lax-Wendroff", "MUSCL-Minmod", "MUSCL-VanLeer", "MUSCL-Superbee", "Spectral FFT"]
    conv = {k: [] for k in solver_names}
    runtimes_n256 = {}

    for n in ns:
        x = np.linspace(0.0, L, n, endpoint=False)
        dx = L / n
        n_steps = int(np.ceil(T / (cfl * dx / c)))
        dt = T / n_steps
        u0 = ic_gaussian(x)
        u_ex = exact_advection(ic_gaussian, x, c, T, L)

        solvers = [
            ("Upwind", lambda: solve_upwind(u0, c, dx, dt, n_steps)),
            ("Lax-Wendroff", lambda: solve_lax_wendroff(u0, c, dx, dt, n_steps)),
            ("MUSCL-Minmod", lambda: solve_muscl_tvd(u0, c, dx, dt, n_steps, "minmod")),
            ("MUSCL-VanLeer", lambda: solve_muscl_tvd(u0, c, dx, dt, n_steps, "vanleer")),
            ("MUSCL-Superbee", lambda: solve_muscl_tvd(u0, c, dx, dt, n_steps, "superbee")),
            ("Spectral FFT", lambda: solve_spectral_fft(u0, c, L, T)),
        ]
        for name, fn in solvers:
            u = fn()
            l2 = float(np.sqrt(np.mean((u - u_ex) ** 2)))
            conv[name].append(max(l2, 1e-16))
            if n == 256:
                ts = []
                for _ in range(9):
                    t0 = time.perf_counter()
                    fn()
                    ts.append((time.perf_counter() - t0) * 1000.0)
                runtimes_n256[name] = {
                    "median_ms": float(np.median(ts)),
                    "p25_ms": float(np.percentile(ts, 25)),
                    "p75_ms": float(np.percentile(ts, 75)),
                }

    # Discontinuous Square Wave at N=256, T=0.37 (non-integer cell shift!)
    n_sq = 256
    x_sq = np.linspace(0.0, L, n_sq, endpoint=False)
    dx_sq = L / n_sq
    n_steps_sq = int(np.ceil(T / (cfl * dx_sq / c)))
    dt_sq = T / n_steps_sq
    u0_sq = ic_square_wave(x_sq)
    tv0 = total_variation(u0_sq)
    u_ex_sq = exact_advection(ic_square_wave, x_sq, c, T, L)

    sq_profiles = {
        "Upwind": solve_upwind(u0_sq, c, dx_sq, dt_sq, n_steps_sq),
        "Lax-Wendroff": solve_lax_wendroff(u0_sq, c, dx_sq, dt_sq, n_steps_sq),
        "MUSCL-Minmod": solve_muscl_tvd(u0_sq, c, dx_sq, dt_sq, n_steps_sq, "minmod"),
        "MUSCL-VanLeer": solve_muscl_tvd(u0_sq, c, dx_sq, dt_sq, n_steps_sq, "vanleer"),
        "MUSCL-Superbee": solve_muscl_tvd(u0_sq, c, dx_sq, dt_sq, n_steps_sq, "superbee"),
        "Spectral FFT": solve_spectral_fft(u0_sq, c, L, T),
    }
    sq_metrics = {
        name: {
            "l2_error": float(np.sqrt(np.mean((u - u_ex_sq) ** 2))),
            "delta_tv": float(max(0.0, total_variation(u) - tv0)),
            "overshoot": float(max(0.0, np.max(u) - 1.0, -np.min(u))),
        }
        for name, u in sq_profiles.items()
    }

    # Finite-volume convergence orders + R^2
    orders = {}
    log_dx = np.log(L / np.array(ns, dtype=np.float64))
    for name, errs in conv.items():
        if name == "Spectral FFT":
            orders[name] = None
        else:
            ly = np.log(np.array(errs))
            m, b = np.polyfit(log_dx, ly, 1)
            pred = m * log_dx + b
            ss_res = float(np.sum((ly - pred) ** 2))
            ss_tot = float(np.sum((ly - np.mean(ly)) ** 2))
            orders[name] = {"p": round(float(m), 3), "r2": round(1.0 - ss_res / ss_tot, 4)}

    metrics = {
        "T": T,
        "cfl": cfl,
        "ns": ns,
        "smooth_l2": conv,
        "smooth_order": orders,
        "square_wave_n256": sq_metrics,
        "runtime_n256_ms": runtimes_n256,
    }
    (out_dir / "advection_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # 3-panel plot (shared bottom legend, clear non-occluded axes)
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.1), dpi=150)
    styles = {
        "Upwind": ("#7f7f7f", "^", "--"),
        "Lax-Wendroff": ("#d62728", "s", "-"),
        "MUSCL-Minmod": ("#1f77b4", "o", "-"),
        "MUSCL-VanLeer": ("#ff7f0e", "v", "-."),
        "MUSCL-Superbee": ("#2ca02c", "D", "-"),
        "Spectral FFT": ("#9467bd", "x", ":"),
    }

    # Panel A: Finite-Volume Convergence (exclude machine-eps Spectral so FV slopes are crystal clear; annotate Spectral)
    ax = axes[0]
    for name in solver_names[:-1]:
        col, mk, ls = styles[name]
        o = orders[name]
        ax.loglog(ns, conv[name], color=col, marker=mk, linestyle=ls, linewidth=1.8, label=f"{name} (p={o['p']:.2f}, R²={o['r2']:.3f})")
    n_arr = np.array(ns, dtype=np.float64)
    ax.loglog(n_arr, 0.4 * (64.0 / n_arr), color="#333333", linestyle=":", linewidth=1.0, alpha=0.6, label="O(Δx) ref")
    ax.loglog(n_arr, 0.08 * (64.0 / n_arr) ** 2, color="#666666", linestyle="--", linewidth=1.0, alpha=0.6, label="O(Δx²) ref")
    ax.set_xticks(ns)
    ax.xaxis.set_major_locator(FixedLocator(ns))
    ax.xaxis.set_major_formatter(FixedFormatter([str(v) for v in ns]))
    ax.set_title("A. Smooth Gaussian FV Convergence (T=0.37)")
    ax.set_xlabel("Grid Resolution N (log)")
    ax.set_ylabel("L2 Error (log)")
    ax.text(0.03, 0.05, f"Spectral FFT: L2 ≈ {conv['Spectral FFT'][2]:.1e} (analytic)", transform=ax.transAxes, fontsize=7.5, color="#6b21a8", bbox=dict(boxstyle="round,pad=0.25", fc="#f3e8ff", ec="#c084fc", alpha=0.9))
    ax.grid(True, which="both", alpha=0.25)

    # Panel B: ALL solvers on Discontinuous Square Wave (T=0.37)
    ax = axes[1]
    ax.plot(x_sq, u_ex_sq, color="black", linewidth=2.0, linestyle="--", label="Exact")
    for name in solver_names:
        col, _, ls = styles[name]
        ax.plot(x_sq, sq_profiles[name], color=col, linewidth=1.25, linestyle=ls, label=name)
    ax.set_title("B. Square Wave at Non-Integer Shift T=0.37 (N=256)")
    ax.set_xlabel("Spatial Coordinate x")
    ax.set_ylabel("u(x, T=0.37)")
    ax.set_ylim(-0.30, 1.32)
    ax.grid(True, alpha=0.25)

    # Panel C: Excess Total Variation (ΔTV) Bar Chart + L2 annotation
    ax = axes[2]
    y_pos = np.arange(len(solver_names))
    dtvs = [sq_metrics[n]["delta_tv"] for n in solver_names]
    cols = [styles[n][0] for n in solver_names]
    bars = ax.barh(y_pos, dtvs, color=cols, alpha=0.88)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(solver_names, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Excess Total Variation ΔTV (0 = strictly TVD)")
    ax.set_title("C. Gibbs / Dispersion Oscillation ΔTV (T=0.37)")
    ax.set_xlim(0, max(dtvs) * 1.38)
    for bar, n in zip(bars, solver_names):
        w = bar.get_width()
        l2v = sq_metrics[n]["l2_error"]
        ax.text(w + 0.06, bar.get_y() + bar.get_height() / 2, f"ΔTV={w:.2f} | L2={l2v:.3f}", va="center", fontsize=7.2)
    ax.grid(True, axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, frameon=True, fontsize=8.0)
    fig.suptitle("Batch 18 P01 V2 — 1D Advection Solvers at Non-Integer Shift T=0.37 (Spectral Gibbs Exposed)", fontweight="bold")
    fig.tight_layout(rect=[0, 0.11, 1, 0.94])
    fig.savefig(out_dir / "advection_benchmark.png")
    plt.close(fig)
    print("P01 V2 benchmark complete:", json.dumps(sq_metrics, indent=2))


if __name__ == "__main__":
    main()
