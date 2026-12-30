#!/usr/bin/env python3
"""Exploratory R&D Lab (P11): Derivative-Free vs Quasi-Newton Optimization — Nelder-Mead vs BFGS vs Armijo Gradient Descent.

Preregistered Hypotheses:
- H1 (Smooth 6D Rosenbrock Valley): Across 12 random starts on 6D Rosenbrock, BFGS (analytic gradient)
  reaches f(x) <= 1e-5 on 100% of seeds in >= 80% fewer total oracle calls (f + grad) than Nelder-Mead
  and >= 60% fewer than Armijo Gradient Descent.
- H2 (Additive Evaluation Noise Stress, sigma=0.05 on 6D Quadratic): Under noisy function evaluations
  f_noisy(x) = sum(w_i * x_i^2) + N(0, 0.05^2), finite-difference BFGS degrades severely (>= 5x higher
  true error than noiseless), while Nelder-Mead achieves >= 40% lower true final error than FD-BFGS.

V3 Upgrades:
- Adds matching ||g||^2 < 1e-18 gradient-norm stopping in bfgs_optimize so seeds trapped in the
  known non-global 6D Rosenbrock local minimum (x_1 ≈ -1, f ≈ 3.9739) terminate cleanly instead
  of spinning to 4000 evals, and logs local_min_trap_count.
- Logs unrounded scientific mean_true_f and mean_evals on the noisy quadratic benchmark to avoid
  rounding-to-zero distortion in degradation ratios.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rosenbrock(x: np.ndarray) -> float:
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2 + (1.0 - x[:-1]) ** 2))


def rosenbrock_grad(x: np.ndarray) -> np.ndarray:
    g = np.zeros_like(x)
    g[:-1] += -400.0 * x[:-1] * (x[1:] - x[:-1] ** 2) - 2.0 * (1.0 - x[:-1])
    g[1:] += 200.0 * (x[1:] - x[:-1] ** 2)
    return g


def armijo_gd(f, grad_f, x0: np.ndarray, tol: float = 1e-5, max_evals: int = 4000) -> tuple[bool, int, float]:
    x = x0.copy()
    evals = 0
    fx = f(x)
    evals += 1
    while evals < max_evals:
        if fx <= tol:
            return True, evals, fx
        g = grad_f(x)
        evals += 1
        gn2 = float(np.dot(g, g))
        if gn2 < 1e-18:
            break
        step = 1.0
        while step > 1e-10 and evals < max_evals:
            xn = x - step * g
            fn = f(xn)
            evals += 1
            if fn <= fx - 1e-4 * step * gn2:
                x, fx = xn, fn
                break
            step *= 0.5
        else:
            break
    return fx <= tol, evals, fx


def bfgs_optimize(f, grad_f, x0: np.ndarray, tol: float = 1e-5, max_evals: int = 4000) -> tuple[bool, int, float, bool]:
    """Return (converged_global, evals, final_f, trapped_local_stationary)."""
    n = len(x0)
    x = x0.copy()
    H = np.eye(n)
    fx = f(x)
    g = grad_f(x)
    evals = 2
    trapped = False
    while evals < max_evals:
        if fx <= tol:
            return True, evals, fx, False
        gn2 = float(np.dot(g, g))
        if gn2 < 1e-18:
            trapped = fx > tol
            break
        p = -H @ g
        pg = float(np.dot(p, g))
        if pg >= 0:
            H = np.eye(n)
            p = -g
            pg = float(np.dot(p, g))
        step = 1.0
        accepted = False
        while step > 1e-10 and evals < max_evals:
            xn = x + step * p
            fn = f(xn)
            evals += 1
            if fn <= fx + 1e-4 * step * pg:
                accepted = True
                break
            step *= 0.5
        if not accepted:
            trapped = fx > tol and gn2 < 1e-8
            break
        gn = grad_f(xn)
        evals += 1
        s = xn - x
        y = gn - g
        sy = float(np.dot(s, y))
        if sy > 1e-12:
            rho = 1.0 / sy
            I = np.eye(n)
            V = I - rho * np.outer(s, y)
            H = V @ H @ V.T + rho * np.outer(s, s)
        x, fx, g = xn, fn, gn
    return fx <= tol, evals, fx, trapped


def nelder_mead(f, x0: np.ndarray, tol: float = 1e-5, max_evals: int = 4000) -> tuple[bool, int, float, np.ndarray]:
    n = len(x0)
    simplex = np.zeros((n + 1, n))
    simplex[0] = x0
    for i in range(n):
        v = x0.copy()
        v[i] = v[i] + (0.25 if abs(v[i]) < 1e-6 else 0.15 * v[i])
        simplex[i + 1] = v
    fvals = np.array([f(v) for v in simplex])
    evals = n + 1

    while evals < max_evals:
        order = np.argsort(fvals)
        simplex = simplex[order]
        fvals = fvals[order]
        if fvals[0] <= tol or np.max(np.abs(simplex - simplex[0])) < 1e-9:
            return bool(fvals[0] <= tol), evals, float(fvals[0]), simplex[0]
        centroid = simplex[:-1].mean(axis=0)
        xr = centroid + 1.0 * (centroid - simplex[-1])
        fr = f(xr)
        evals += 1
        if fvals[0] <= fr < fvals[-2]:
            simplex[-1], fvals[-1] = xr, fr
        elif fr < fvals[0]:
            xe = centroid + 2.0 * (xr - centroid)
            fe = f(xe)
            evals += 1
            if fe < fr:
                simplex[-1], fvals[-1] = xe, fe
            else:
                simplex[-1], fvals[-1] = xr, fr
        else:
            xc = centroid + 0.5 * (simplex[-1] - centroid)
            fc = f(xc)
            evals += 1
            if fc < fvals[-1]:
                simplex[-1], fvals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    simplex[i] = simplex[0] + 0.5 * (simplex[i] - simplex[0])
                    fvals[i] = f(simplex[i])
                    evals += 1
                    if evals >= max_evals:
                        break
    idx = int(np.argmin(fvals))
    return bool(fvals[idx] <= tol), evals, float(fvals[idx]), simplex[idx]


def fd_bfgs_noisy(f_noisy, x0: np.ndarray, h: float = 1e-3, max_evals: int = 800) -> tuple[int, np.ndarray]:
    """Finite-difference BFGS under noisy function evaluations."""
    n = len(x0)
    x = x0.copy()
    H = np.eye(n)
    evals = 0

    def fd_grad(pt: np.ndarray) -> np.ndarray:
        nonlocal evals
        g = np.zeros(n)
        for i in range(n):
            ep = np.zeros(n)
            ep[i] = h
            g[i] = (f_noisy(pt + ep) - f_noisy(pt - ep)) / (2.0 * h)
            evals += 2
        return g

    fx = f_noisy(x)
    evals += 1
    g = fd_grad(x)
    while evals + 2 * n + 4 < max_evals:
        if float(np.dot(g, g)) < 1e-18:
            break
        p = -H @ g
        pg = float(np.dot(p, g))
        if pg >= 0:
            H = np.eye(n)
            p = -g
            pg = float(np.dot(p, g))
        step = 1.0
        accepted = False
        for _ in range(8):
            xn = x + step * p
            fn = f_noisy(xn)
            evals += 1
            if fn < fx:
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break
        gn = fd_grad(xn)
        s = xn - x
        y = gn - g
        sy = float(np.dot(s, y))
        if sy > 1e-10:
            rho = 1.0 / sy
            I = np.eye(n)
            V = I - rho * np.outer(s, y)
            H = V @ H @ V.T + rho * np.outer(s, s)
        x, fx, g = xn, fn, gn
    return evals, x


def run_experiment(n_seeds: int = 12) -> dict:
    d = 6
    weights = np.array([1.0, 2.0, 4.0, 6.0, 8.0, 10.0])
    smooth_methods = ["BFGS", "Armijo_GD", "Nelder_Mead"]
    sm_ok = {m: [] for m in smooth_methods}
    sm_ev = {m: [] for m in smooth_methods}
    sm_err = {m: [] for m in smooth_methods}
    bfgs_trapped = 0

    noisy_err = {"FD_BFGS_Clean": [], "FD_BFGS_Noisy": [], "Nelder_Mead_Noisy": []}
    noisy_ev = {"FD_BFGS_Clean": [], "FD_BFGS_Noisy": [], "Nelder_Mead_Noisy": []}

    for seed in range(n_seeds):
        rng_x = np.random.default_rng(131100 + seed)
        x0_ros = rng_x.uniform(-1.2, 1.8, size=d)

        ok, ev, fv, trapped = bfgs_optimize(rosenbrock, rosenbrock_grad, x0_ros, tol=1e-5, max_evals=4000)
        sm_ok["BFGS"].append(100.0 if ok else 0.0)
        sm_ev["BFGS"].append(ev)
        sm_err["BFGS"].append(fv)
        if trapped:
            bfgs_trapped += 1

        ok, ev, fv = armijo_gd(rosenbrock, rosenbrock_grad, x0_ros, tol=1e-5, max_evals=4000)
        sm_ok["Armijo_GD"].append(100.0 if ok else 0.0)
        sm_ev["Armijo_GD"].append(ev)
        sm_err["Armijo_GD"].append(fv)

        ok, ev, fv, _ = nelder_mead(rosenbrock, x0_ros, tol=1e-5, max_evals=4000)
        sm_ok["Nelder_Mead"].append(100.0 if ok else 0.0)
        sm_ev["Nelder_Mead"].append(ev)
        sm_err["Nelder_Mead"].append(fv)

        # Noisy 6D quadratic stress test (sigma = 0.05)
        x0_q = rng_x.uniform(-2.0, 2.0, size=d)
        true_q = lambda z: float(np.sum(weights * (z ** 2)))

        ev_c, x_clean = fd_bfgs_noisy(true_q, x0_q, max_evals=800)
        noisy_err["FD_BFGS_Clean"].append(true_q(x_clean))
        noisy_ev["FD_BFGS_Clean"].append(ev_c)

        rng_b = np.random.default_rng(231100 + seed * 10 + 1)
        f_nb = lambda z, r=rng_b: true_q(z) + float(r.normal(0.0, 0.05))
        ev_nb, x_nb = fd_bfgs_noisy(f_nb, x0_q, max_evals=800)
        noisy_err["FD_BFGS_Noisy"].append(true_q(x_nb))
        noisy_ev["FD_BFGS_Noisy"].append(ev_nb)

        rng_nm = np.random.default_rng(231100 + seed * 10 + 2)
        f_nm = lambda z, r=rng_nm: true_q(z) + float(r.normal(0.0, 0.05))
        _, ev_nm, _, x_nm = nelder_mead(f_nm, x0_q, tol=1e-9, max_evals=800)
        noisy_err["Nelder_Mead_Noisy"].append(true_q(x_nm))
        noisy_ev["Nelder_Mead_Noisy"].append(ev_nm)

    summary: dict = {"config": {"n_seeds": n_seeds, "dim": d, "noise_sigma": 0.05}, "smooth_rosenbrock": {}, "noisy_quadratic": {}}
    for m in smooth_methods:
        entry = {
            "success_rate_pct": round(float(np.mean(sm_ok[m])), 1),
            "mean_evals": round(float(np.mean(sm_ev[m])), 1),
            "std_evals": round(float(np.std(sm_ev[m], ddof=1)), 1),
            "median_final_f": float(f"{float(np.median(sm_err[m])):.3e}"),
        }
        if m == "BFGS":
            entry["local_min_trap_count"] = bfgs_trapped
        summary["smooth_rosenbrock"][m] = entry

    for m, vals in noisy_err.items():
        summary["noisy_quadratic"][m] = {
            "mean_true_f": float(f"{float(np.mean(vals)):.4e}"),
            "std_true_f": float(f"{float(np.std(vals, ddof=1)):.4e}"),
            "mean_evals": round(float(np.mean(noisy_ev[m])), 1),
        }

    ev_bfgs = summary["smooth_rosenbrock"]["BFGS"]["mean_evals"]
    ev_gd = summary["smooth_rosenbrock"]["Armijo_GD"]["mean_evals"]
    ev_nm = summary["smooth_rosenbrock"]["Nelder_Mead"]["mean_evals"]
    raw_clean = float(np.mean(noisy_err["FD_BFGS_Clean"]))
    raw_nb = float(np.mean(noisy_err["FD_BFGS_Noisy"]))
    raw_nm = float(np.mean(noisy_err["Nelder_Mead_Noisy"]))

    summary["derived"] = {
        "h1_bfgs_success_pct": summary["smooth_rosenbrock"]["BFGS"]["success_rate_pct"],
        "h1_bfgs_local_min_traps": bfgs_trapped,
        "h1_bfgs_eval_cut_vs_nm_pct": round((1.0 - ev_bfgs / ev_nm) * 100.0, 2),
        "h1_bfgs_eval_cut_vs_gd_pct": round((1.0 - ev_bfgs / ev_gd) * 100.0, 2),
        "h2_fd_bfgs_clean_mean_f": float(f"{raw_clean:.3e}"),
        "h2_fd_bfgs_noise_degradation_ratio": float(f"{(raw_nb / max(1e-16, raw_clean)):.2e}"),
        "h2_nm_error_cut_vs_fd_bfgs_noisy_pct": round((1.0 - raw_nm / max(1e-16, raw_nb)) * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.7), dpi=140)

    sm_m = ["BFGS", "Armijo_GD", "Nelder_Mead"]
    sm_lbl = ["BFGS\n(Quasi-Newton)", "Armijo\nGrad Descent", "Nelder-Mead\nSimplex"]
    sm_col = ["#2563eb", "#f59e0b", "#dc2626"]
    evs = [summary["smooth_rosenbrock"][m]["mean_evals"] for m in sm_m]
    ok = [summary["smooth_rosenbrock"][m]["success_rate_pct"] for m in sm_m]
    bars1 = ax1.bar(sm_lbl, evs, color=sm_col)
    max_e = max(evs)
    for b, e, s in zip(bars1, evs, ok):
        ax1.text(b.get_x() + b.get_width() / 2.0, e + max_e * 0.03, f"{e:.0f} ev\n({s:.0f}% ok)", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_ylim(0, max_e * 1.24)
    ax1.set_ylabel("Mean Oracle Calls (Budget = 4000)")
    ax1.set_title("6D Smooth Rosenbrock (f ≤ 1e-5)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    nm_m = ["FD_BFGS_Clean", "FD_BFGS_Noisy", "Nelder_Mead_Noisy"]
    nm_lbl = ["FD-BFGS\n(Noiseless)", "FD-BFGS\n(σ = 0.05)", "Nelder-Mead\n(σ = 0.05)"]
    nm_col = ["#16a34a", "#dc2626", "#2563eb"]
    errs = [summary["noisy_quadratic"][m]["mean_true_f"] for m in nm_m]
    bars2 = ax2.bar(nm_lbl, errs, color=nm_col)
    max_r = max(errs)
    for b, v in zip(bars2, errs):
        lbl = f"{v:.1e}" if v < 1e-3 else f"{v:.3f}"
        ax2.text(b.get_x() + b.get_width() / 2.0, v + max_r * 0.03, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_ylim(0, max_r * 1.22)
    ax2.set_ylabel("True Objective Error f(x_final)")
    ax2.set_title("6D Noisy Quadratic Stress (800 Evals)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Nelder-Mead vs BFGS vs Armijo GD Across Smooth & Noisy Landscapes (12 Seeds, V3)", fontsize=10.8, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    x0 = np.array([-1.2, 1.0])
    ok, ev, fv, trapped = bfgs_optimize(rosenbrock, rosenbrock_grad, x0, tol=1e-6, max_evals=1000)
    assert ok and fv <= 1e-6 and not trapped
    print(f"optim_lab self-test: PASS (2D Rosenbrock BFGS converged in {ev} evals, f={fv:.2e})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
