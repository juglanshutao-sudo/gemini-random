"""Single-threaded V1 Benchmark for 1D Linear Advection PDE Solvers."""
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
import numpy as np

from advection_solvers import (
    exact_advection,
    ic_composite,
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
    T = 1.0  # One full periodic revolution
    cfl = 0.8

    # 1. Grid convergence on Smooth Gaussian
    ns = [64, 128, 256, 512, 1024]
    conv = {k: [] for k in ["Upwind", "Lax-Wendroff", "MUSCL-Minmod", "MUSCL-Superbee", "Spectral FFT"]}
    runtimes_n256 = {}

    for n in ns:
        x = np.linspace(0.0, L, n, endpoint=False)
        dx = L / n
        n_steps = int(round(T / (cfl * dx / c)))
        dt = T / n_steps
        u0 = ic_gaussian(x)
        u_ex = exact_advection(ic_gaussian, x, c, T, L)

        solvers = [
            ("Upwind", lambda: solve_upwind(u0, c, dx, dt, n_steps)),
            ("Lax-Wendroff", lambda: solve_lax_wendroff(u0, c, dx, dt, n_steps)),
            ("MUSCL-Minmod", lambda: solve_muscl_tvd(u0, c, dx, dt, n_steps, "minmod")),
            ("MUSCL-Superbee", lambda: solve_muscl_tvd(u0, c, dx, dt, n_steps, "superbee")),
            ("Spectral FFT", lambda: solve_spectral_fft(u0, c, L, T)),
        ]
        for name, fn in solvers:
            u = fn()
            l2 = float(np.sqrt(np.mean((u - u_ex) ** 2)))
            conv[name].append(max(l2, 1e-16))
            if n == 256:
                ts = []
                for _ in range(7):
                    t0 = time.perf_counter()
                    fn()
                    ts.append((time.perf_counter() - t0) * 1000.0)
                runtimes_n256[name] = float(np.median(ts))

    # 2. Discontinuous Square Wave at N=256: L2 error & Delta TV
    n_sq = 256
    x_sq = np.linspace(0.0, L, n_sq, endpoint=False)
    dx_sq = L / n_sq
    n_steps_sq = int(round(T / (cfl * dx_sq / c)))
    dt_sq = T / n_steps_sq
    u0_sq = ic_square_wave(x_sq)
    tv0 = total_variation(u0_sq)
    u_ex_sq = exact_advection(ic_square_wave, x_sq, c, T, L)

    sq_profiles = {
        "Upwind": solve_upwind(u0_sq, c, dx_sq, dt_sq, n_steps_sq),
        "Lax-Wendroff": solve_lax_wendroff(u0_sq, c, dx_sq, dt_sq, n_steps_sq),
        "MUSCL-Minmod": solve_muscl_tvd(u0_sq, c, dx_sq, dt_sq, n_steps_sq, "minmod"),
        "MUSCL-Superbee": solve_muscl_tvd(u0_sq, c, dx_sq, dt_sq, n_steps_sq, "superbee"),
        "Spectral FFT": solve_spectral_fft(u0_sq, c, L, T),
    }
    sq_metrics = {}
    for name, u in sq_profiles.items():
        sq_metrics[name] = {
            "l2_error": float(np.sqrt(np.mean((u - u_ex_sq) ** 2))),
            "delta_tv": float(max(0.0, total_variation(u) - tv0)),
            "overshoot": float(max(0.0, np.max(u) - 1.0, -np.min(u))),
        }

    # Slopes on smooth Gaussian
    slopes = {}
    log_dx = np.log(L / np.array(ns, dtype=np.float64))
    for name, errs in conv.items():
        if name == "Spectral FFT":
            slopes[name] = None
        else:
            m, _ = np.polyfit(log_dx, np.log(np.array(errs)), 1)
            slopes[name] = round(float(m), 3)

    metrics = {
        "cfl": cfl,
        "T": T,
        "ns": ns,
        "smooth_l2": conv,
        "smooth_order": slopes,
        "square_wave_n256": sq_metrics,
        "runtime_n256_ms": runtimes_n256,
    }
    (out_dir / "advection_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    # Plot 3-panel figure
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    styles = {
        "Upwind": ("#7f7f7f", "^", "--"),
        "Lax-Wendroff": ("#d62728", "s", "-"),
        "MUSCL-Minmod": ("#1f77b4", "o", "-"),
        "MUSCL-Superbee": ("#2ca02c", "D", "-"),
        "Spectral FFT": ("#9467bd", "x", ":"),
    }

    # Panel A: Smooth grid convergence
    ax = axes[0]
    for name, errs in conv.items():
        col, mk, ls = styles[name]
        lbl = f"{name} (p={slopes[name]:.2f})" if slopes[name] is not None else f"{name} (exact)"
        ax.loglog(ns, errs, color=col, marker=mk, linestyle=ls, linewidth=1.8, label=lbl)
    ax.set_title("A. Smooth Gaussian Convergence (T=1, CFL=0.8)")
    ax.set_xlabel("Grid Resolution N (log)")
    ax.set_ylabel("L2 Error (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8, loc="lower left")

    # Panel B: Discontinuous Square Wave Profiles
    ax = axes[1]
    ax.plot(x_sq, u_ex_sq, color="black", linewidth=2.0, linestyle="--", label="Exact")
    for name in ["Upwind", "Lax-Wendroff", "MUSCL-Superbee"]:
        col, _, _ = styles[name]
        ax.plot(x_sq, sq_profiles[name], color=col, linewidth=1.6, label=name)
    ax.set_title("B. Square Wave Profile After 1 Period (N=256)")
    ax.set_xlabel("Spatial Coordinate x")
    ax.set_ylabel("u(x, T=1)")
    ax.set_ylim(-0.35, 1.35)
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=8, loc="upper right")

    # Panel C: Oscillation (Delta TV) vs L2 Error on Square Wave
    ax = axes[2]
    names = list(sq_metrics.keys())
    l2s = [sq_metrics[n]["l2_error"] for n in names]
    dtvs = [sq_metrics[n]["delta_tv"] + 1e-4 for n in names]
    for n, l2v, dtv in zip(names, l2s, dtvs):
        col, mk, _ = styles[n]
        ax.scatter(l2v, dtv, color=col, marker=mk, s=90, label=f"{n} ({runtimes_n256[n]:.2f}ms)")
    ax.set_yscale("log")
    ax.set_title("C. Discontinuity Accuracy vs Oscillation (Delta TV)")
    ax.set_xlabel("Square Wave L2 Error (lower better)")
    ax.set_ylabel("Excess Total Variation Delta TV + 1e-4 (log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.5, loc="best")

    fig.suptitle("Batch 18 P01 — 1D Linear Advection Solvers (Upwind vs Lax-Wendroff vs MUSCL-TVD vs Spectral)", fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "advection_benchmark.png")
    plt.close(fig)
    print("P01 benchmark complete:", json.dumps(sq_metrics, indent=2))


if __name__ == "__main__":
    main()
