#!/usr/bin/env python3
"""
P04: 1D Periodic Viscous Burgers' Equation Shock-Capturing Benchmark
Compares Undealiased Fourier Spectral, 2/3-Dealiased Fourier Spectral,
1st-Order Godunov Upwind, Lax-Wendroff + Minmod TVD, and Lax-Wendroff + Superbee TVD
against a log-sum-exp stabilized exact Cole-Hopf reference solution.
Gemini Random Batch 20261230-g2b7
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def cole_hopf_exact(x: np.ndarray, t: float, nu: float, n_quad: int = 240) -> np.ndarray:
    """
    Exact solution of u_t + 0.5*(u^2)_x = nu * u_xx on [0, 2*pi) with u(x,0) = sin(x),
    using Gauss-Hermite quadrature + log-sum-exp shift to prevent IEEE-754 overflow at small nu.
    """
    if t <= 0.0:
        return np.sin(x)
    # Substitution: y = x - sqrt(4*nu*t) * s  =>  heat kernel becomes exp(-s^2) / sqrt(pi)
    s, w = np.polynomial.hermite.hermgauss(n_quad)
    scale = math.sqrt(4.0 * nu * t)
    # Broadcast: x[:, None] - scale * s[None, :]
    y = x[:, None] - scale * s[None, :]
    # Initial potential: phi(y) = integral_0^y sin(z) dz = 1 - cos(y)
    # Cole-Hopf exponent: -(1 - cos(y)) / (2*nu) = (cos(y) - 1) / (2*nu)
    log_expo = (np.cos(y) - 1.0) / (2.0 * nu)
    max_expo = np.max(log_expo, axis=1, keepdims=True)
    shifted = np.exp(log_expo - max_expo) * w[None, :]
    num = np.sum(np.sin(y) * shifted, axis=1)
    den = np.sum(shifted, axis=1)
    return num / den


def total_variation(u: np.ndarray) -> float:
    return float(np.sum(np.abs(np.roll(u, -1) - u)))


def solve_spectral(N: int, nu: float, t_end: float, dealias: bool = True) -> Tuple[np.ndarray, np.ndarray, bool]:
    x = np.linspace(0.0, 2.0 * math.pi, N, endpoint=False)
    u = np.sin(x)
    k = np.fft.rfftfreq(N, d=1.0 / N)
    mask = (k <= (N // 3)) if dealias else np.ones_like(k, dtype=bool)
    k2 = k ** 2
    dx = 2.0 * math.pi / N
    dt = min(0.25 * dx, 0.25 * dx * dx / max(nu, 1e-6), 0.002)
    n_steps = max(1, int(math.ceil(t_end / dt)))
    dt = t_end / n_steps

    def rhs(u_hat: np.ndarray) -> np.ndarray:
        uh = u_hat * mask
        u_phys = np.fft.irfft(uh, n=N)
        nl_hat = np.fft.rfft(0.5 * u_phys * u_phys) * mask
        return -1j * k * nl_hat - nu * k2 * uh

    u_hat = np.fft.rfft(u)
    diverged = False
    for _ in range(n_steps):
        k1 = rhs(u_hat)
        k2_rk = rhs(u_hat + 0.5 * dt * k1)
        k3 = rhs(u_hat + 0.5 * dt * k2_rk)
        k4 = rhs(u_hat + dt * k3)
        u_hat = u_hat + (dt / 6.0) * (k1 + 2.0 * k2_rk + 2.0 * k3 + k4)
        if not np.all(np.isfinite(u_hat)) or float(np.max(np.abs(u_hat))) > 1e6:
            diverged = True
            break
    u_out = np.fft.irfft(u_hat, n=N) if not diverged else np.full(N, np.nan)
    return x, u_out, diverged


def godunov_flux(uL: np.ndarray, uR: np.ndarray) -> np.ndarray:
    """Exact Godunov numerical flux for convex f(u) = 0.5 * u^2."""
    fL = 0.5 * uL * uL
    fR = 0.5 * uR * uR
    s = 0.5 * (uL + uR)
    shock = uL >= uR
    f_shock = np.where(s >= 0.0, fL, fR)
    f_rare = np.where(uL > 0.0, fL, np.where(uR < 0.0, fR, 0.0))
    return np.where(shock, f_shock, f_rare)


def slope_limiter(r: np.ndarray, kind: str) -> np.ndarray:
    if kind == "minmod":
        return np.maximum(0.0, np.minimum(1.0, r))
    elif kind == "superbee":
        return np.maximum(0.0, np.maximum(np.minimum(2.0 * r, 1.0), np.minimum(r, 2.0)))
    raise ValueError(kind)


def solve_fvm(N: int, nu: float, t_end: float, scheme: str = "godunov") -> Tuple[np.ndarray, np.ndarray]:
    """Finite-volume shock-capturing solvers (Godunov 1st-order or MUSCL-TVD 2nd-order + central diffusion)."""
    dx = 2.0 * math.pi / N
    x = np.linspace(0.0, 2.0 * math.pi, N, endpoint=False)
    u = np.sin(x)
    dt_adv = 0.35 * dx
    dt_diff = 0.35 * dx * dx / max(nu, 1e-6)
    dt = min(dt_adv, dt_diff, 0.002)
    n_steps = max(1, int(math.ceil(t_end / dt)))
    dt = t_end / n_steps

    def step_rhs(u_cur: np.ndarray) -> np.ndarray:
        if scheme == "godunov":
            uL = u_cur
            uR = np.roll(u_cur, -1)
            F_half = godunov_flux(uL, uR)
        else:
            # MUSCL linear reconstruction with TVD slope limiter + Godunov Riemann solver
            du_minus = u_cur - np.roll(u_cur, 1)
            du_plus = np.roll(u_cur, -1) - u_cur
            denom = np.where(np.abs(du_plus) > 1e-12, du_plus, np.sign(du_plus) * 1e-12 + 1e-12)
            r = du_minus / denom
            phi = slope_limiter(r, scheme)
            slope = phi * du_plus
            uL = u_cur + 0.5 * slope
            uR = np.roll(u_cur, -1) - 0.5 * np.roll(slope, -1)
            F_half = godunov_flux(uL, uR)
        adv = -(F_half - np.roll(F_half, 1)) / dx
        diff = nu * (np.roll(u_cur, -1) - 2.0 * u_cur + np.roll(u_cur, 1)) / (dx * dx)
        return adv + diff

    # SSP-RK2 (Heun's method) preserves TVD property
    for _ in range(n_steps):
        u1 = u + dt * step_rhs(u)
        u = 0.5 * u + 0.5 * (u1 + dt * step_rhs(u1))
    return x, u


def run_benchmark() -> Dict:
    t_end = 1.6  # Past shock formation time t_s = 1.0 for u0 = sin(x)
    nus = [0.05, 0.01, 0.002]
    grid_ns = [32, 64, 128]
    methods = ["spectral_undealiased", "spectral_dealiased", "godunov", "minmod", "superbee"]
    results: Dict = {"t_end": t_end, "nus": nus, "grid_ns": grid_ns, "cases": {}}
    profiles: Dict = {}

    for nu in nus:
        results["cases"][str(nu)] = {}
        for N in grid_ns:
            x_ref = np.linspace(0.0, 2.0 * math.pi, N, endpoint=False)
            u_exact = cole_hopf_exact(x_ref, t_end, nu)
            tv_exact = total_variation(u_exact)
            case_out: Dict = {"exact_tv": round(tv_exact, 5), "methods": {}}

            for m in methods:
                if m == "spectral_undealiased":
                    _, u_num, div = solve_spectral(N, nu, t_end, dealias=False)
                elif m == "spectral_dealiased":
                    _, u_num, div = solve_spectral(N, nu, t_end, dealias=True)
                else:
                    _, u_num = solve_fvm(N, nu, t_end, scheme=m)
                    div = not bool(np.all(np.isfinite(u_num)))

                if div:
                    case_out["methods"][m] = {"diverged": True, "l2_err": None, "linf_err": None, "tv_ratio": None}
                else:
                    err = u_num - u_exact
                    l2 = math.sqrt(float(np.mean(err ** 2)))
                    linf = float(np.max(np.abs(err)))
                    tv = total_variation(u_num)
                    case_out["methods"][m] = {
                        "diverged": False,
                        "l2_err": round(l2, 7),
                        "linf_err": round(linf, 7),
                        "tv": round(tv, 5),
                        "tv_ratio": round(tv / max(1e-9, tv_exact), 4),
                    }
                if N == 64 and nu in (0.05, 0.002):
                    profiles[(nu, m)] = (x_ref, u_num, u_exact)
            results["cases"][str(nu)][str(N)] = case_out
    return results, profiles


def plot_results(results: Dict, profiles: Dict, out_png: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=160)

    # Panel 1: Convergence at smooth viscous nu=0.05
    ax = axes[0]
    ns = results["grid_ns"]
    style = {
        "spectral_dealiased": ("o-", "#2a9d8f", "Spectral (2/3-Dealiased)"),
        "godunov": ("^-", "#e76f51", "Godunov (1st-Order)"),
        "minmod": ("s-", "#457b9d", "MUSCL-TVD (Minmod)"),
        "superbee": ("D-", "#1d3557", "MUSCL-TVD (Superbee)"),
    }
    for m, (fmt, col, lbl) in style.items():
        errs = [results["cases"]["0.05"][str(n)]["methods"][m]["l2_err"] for n in ns]
        ax.loglog(ns, errs, fmt, color=col, lw=2.0, label=lbl)
    ax.set_title("A. L2 Convergence (Smooth nu=0.05)")
    ax.set_xlabel("Grid Points N")
    ax.set_ylabel("L2 Error vs. Cole-Hopf Exact")
    ax.legend(fontsize=7.8)
    ax.grid(True, which="both", alpha=0.25)

    # Panel 2: Sharp shock profile at nu=0.002, N=64
    ax = axes[1]
    x, u_spec, u_exact = profiles[(0.002, "spectral_dealiased")]
    _, u_god, _ = profiles[(0.002, "godunov")]
    _, u_sup, _ = profiles[(0.002, "superbee")]
    ax.plot(x, u_exact, "k-", lw=2.2, label="Cole-Hopf Exact")
    ax.plot(x, u_spec, color="#e63946", lw=1.4, alpha=0.85, label="Spectral 2/3 (Gibbs ringing)")
    ax.plot(x, u_god, "--", color="#f4a261", lw=1.6, label="Godunov (diffusive)")
    ax.plot(x, u_sup, color="#2a9d8f", lw=1.8, label="MUSCL-Superbee TVD")
    ax.set_title("B. Sharp Shock Profile (nu=0.002, N=64)")
    ax.set_xlabel("x")
    ax.set_ylabel("u(x, t=1.6)")
    ax.set_xlim(1.8, 4.5)
    ax.legend(fontsize=7.8, loc="upper right")
    ax.grid(alpha=0.25)

    # Panel 3: Total Variation Ratio (TV / TV_exact) at nu=0.002, N=64
    ax = axes[2]
    m_keys = ["spectral_undealiased", "spectral_dealiased", "godunov", "minmod", "superbee"]
    m_lbls = ["Spectral\n(Raw)", "Spectral\n(2/3)", "Godunov", "TVD\nMinmod", "TVD\nSuperbee"]
    tv_ratios = []
    colors = []
    for m in m_keys:
        entry = results["cases"]["0.002"]["64"]["methods"][m]
        if entry["diverged"]:
            tv_ratios.append(3.5)
            colors.append("#9d0208")
        else:
            tv_ratios.append(entry["tv_ratio"])
            colors.append("#e63946" if entry["tv_ratio"] > 1.1 else "#2a9d8f")
    bars = ax.bar(np.arange(len(m_keys)), tv_ratios, color=colors)
    ax.axhline(1.0, color="k", ls="--", lw=1.2, label="Exact TV Ratio = 1.0")
    ax.set_xticks(np.arange(len(m_keys)))
    ax.set_xticklabels(m_lbls, fontsize=8)
    ax.set_ylabel("TV(u_num) / TV(u_exact)")
    ax.set_title("C. Oscillation Control at Shock (nu=0.002, N=64)")
    for b, m in zip(bars, m_keys):
        entry = results["cases"]["0.002"]["64"]["methods"][m]
        txt = "DIVERGED" if entry["diverged"] else f"{entry['tv_ratio']:.2f}x"
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.05, txt, ha="center", va="bottom", fontsize=7.8)
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    res, profiles = run_benchmark()
    ev = root / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    plot_results(res, profiles, ev / "p04_burgers_shock_bench.png")
    print(json.dumps(res["cases"]["0.002"]["64"], indent=2))


if __name__ == "__main__":
    main()
