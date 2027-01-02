#!/usr/bin/env python3
"""Exploratory R&D: 2D Geometric Multigrid V-Cycle vs Red-Black SOR, Gauss-Seidel, and Weighted Jacobi
for 2D Poisson equation across 3 grid resolutions (17x17, 33x33, 65x65; 12 seeds)."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(11301, 11313))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def residual_norm(u: np.ndarray, f: np.ndarray, h: float) -> float:
    r = f[1:-1, 1:-1] - (4.0 * u[1:-1, 1:-1] - u[:-2, 1:-1] - u[2:, 1:-1] - u[1:-1, :-2] - u[1:-1, 2:]) / (h * h)
    return float(np.linalg.norm(r))

def rb_sor_sweep(u: np.ndarray, f: np.ndarray, h: float, omega: float = 1.0) -> None:
    h2 = h * h
    n = u.shape[0]
    for parity in (0, 1):
        i = np.arange(1, n - 1)[:, None]
        j = np.arange(1, n - 1)[None, :]
        mask = ((i + j) % 2 == parity)
        nb = u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]
        gs = 0.25 * (nb + h2 * f[1:-1, 1:-1])
        u[1:-1, 1:-1] = np.where(mask, (1.0 - omega) * u[1:-1, 1:-1] + omega * gs, u[1:-1, 1:-1])

def weighted_jacobi_sweep(u: np.ndarray, f: np.ndarray, h: float, omega: float = 2.0 / 3.0) -> None:
    h2 = h * h
    nb = u[:-2, 1:-1] + u[2:, 1:-1] + u[1:-1, :-2] + u[1:-1, 2:]
    gs = 0.25 * (nb + h2 * f[1:-1, 1:-1])
    u[1:-1, 1:-1] = (1.0 - omega) * u[1:-1, 1:-1] + omega * gs

def restrict_fw(r: np.ndarray) -> np.ndarray:
    if r.shape[0] != r.shape[1] or (r.shape[0] - 1) % 2 != 0:
        raise ValueError(f"restrict_fw requires square (2m+1)x(2m+1) grid, got {r.shape}")
    nc = (r.shape[0] - 1) // 2 + 1
    rc = np.zeros((nc, nc), dtype=float)
    rc[1:-1, 1:-1] = (
        4.0 * r[2:-2:2, 2:-2:2]
        + 2.0 * (r[1:-3:2, 2:-2:2] + r[3:-1:2, 2:-2:2] + r[2:-2:2, 1:-3:2] + r[2:-2:2, 3:-1:2])
        + (r[1:-3:2, 1:-3:2] + r[1:-3:2, 3:-1:2] + r[3:-1:2, 1:-3:2] + r[3:-1:2, 3:-1:2])
    ) / 16.0
    return rc

def prolong_bilinear(ec: np.ndarray) -> np.ndarray:
    nf = 2 * (ec.shape[0] - 1) + 1
    ef = np.zeros((nf, nf), dtype=float)
    ef[0::2, 0::2] = ec
    ef[1::2, 0::2] = 0.5 * (ec[:-1, :] + ec[1:, :])
    ef[0::2, 1::2] = 0.5 * (ec[:, :-1] + ec[:, 1:])
    ef[1::2, 1::2] = 0.25 * (ec[:-1, :-1] + ec[:-1, 1:] + ec[1:, :-1] + ec[1:, 1:])
    return ef

def v_cycle(u: np.ndarray, f: np.ndarray, h: float, nu1: int = 2, nu2: int = 2) -> None:
    if u.shape[0] <= 5:
        for _ in range(30):
            rb_sor_sweep(u, f, h, omega=1.0)
        return
    for _ in range(nu1):
        rb_sor_sweep(u, f, h, omega=1.0)
    r = np.zeros_like(u)
    r[1:-1, 1:-1] = f[1:-1, 1:-1] - (4.0 * u[1:-1, 1:-1] - u[:-2, 1:-1] - u[2:, 1:-1] - u[1:-1, :-2] - u[1:-1, 2:]) / (h * h)
    rc = restrict_fw(r)
    ec = np.zeros_like(rc)
    v_cycle(ec, rc, 2.0 * h, nu1, nu2)
    u[1:-1, 1:-1] += prolong_bilinear(ec)[1:-1, 1:-1]
    for _ in range(nu2):
        rb_sor_sweep(u, f, h, omega=1.0)

def paired_t(a: list[float], b: list[float]) -> tuple[float, float, bool]:
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-12 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(d))
    return mean_d, t_stat, abs(t_stat) > T_CRIT_11

def main() -> None:
    grids = [("grid_17x17", 17), ("grid_33x33", 33), ("grid_65x65", 65)]
    methods = ["Multigrid-V", "RB-SOR", "Gauss-Seidel", "Weighted-Jacobi"]
    # Conservative matched work units: 12 V-cycles (~80 fine-grid WU incl. residual/transfer) vs 80 smoother sweeps
    n_vcycles = 12
    n_sweeps = 80

    raw_logres = {g: {m: [] for m in methods} for g, _ in grids}
    for gname, N in grids:
        h = 1.0 / (N - 1)
        omega_opt = 2.0 / (1.0 + math.sin(math.pi * h))
        x = np.linspace(0, 1, N)
        X, Y = np.meshgrid(x, x)
        for seed in SEEDS:
            rng = np.random.default_rng(seed + N)
            f = np.zeros((N, N))
            for k1 in range(1, 5):
                for k2 in range(1, 5):
                    amp = rng.normal(0, 1.0 / (k1 + k2))
                    f += amp * np.sin(k1 * np.pi * X) * np.sin(k2 * np.pi * Y)
            f += rng.normal(0, 0.25, size=(N, N))
            f[0, :] = f[-1, :] = f[:, 0] = f[:, -1] = 0.0
            r0 = residual_norm(np.zeros((N, N)), f, h) + 1e-30

            u = np.zeros((N, N))
            for _ in range(n_vcycles):
                v_cycle(u, f, h)
            raw_logres[gname]["Multigrid-V"].append(math.log10(max(residual_norm(u, f, h) / r0, 1e-16)))

            u = np.zeros((N, N))
            for _ in range(n_sweeps):
                rb_sor_sweep(u, f, h, omega=omega_opt)
            raw_logres[gname]["RB-SOR"].append(math.log10(max(residual_norm(u, f, h) / r0, 1e-16)))

            u = np.zeros((N, N))
            for _ in range(n_sweeps):
                rb_sor_sweep(u, f, h, omega=1.0)
            raw_logres[gname]["Gauss-Seidel"].append(math.log10(max(residual_norm(u, f, h) / r0, 1e-16)))

            u = np.zeros((N, N))
            for _ in range(n_sweeps):
                weighted_jacobi_sweep(u, f, h, omega=2.0 / 3.0)
            raw_logres[gname]["Weighted-Jacobi"].append(math.log10(max(residual_norm(u, f, h) / r0, 1e-16)))

    summary = {}
    all_win = True
    any_win = False
    for gname, N in grids:
        means = {m: float(np.mean(raw_logres[gname][m])) for m in methods}
        stds = {m: float(np.std(raw_logres[gname][m], ddof=1)) for m in methods}
        tests = {}
        win_g = True
        for base in ("RB-SOR", "Gauss-Seidel", "Weighted-Jacobi"):
            md, ts, sig = paired_t(raw_logres[gname]["Multigrid-V"], raw_logres[gname][base])
            better = bool(md < 0 and sig)
            tests[f"MG_vs_{base}"] = {"mean_diff_log10res": round(md, 4), "t_stat": round(ts, 2), "significant": sig, "mg_better": better}
            if not better:
                win_g = False
        all_win = all_win and win_g
        any_win = any_win or win_g
        summary[gname] = {"N": N, "mean_log10_rel_res": {k: round(v, 3) for k, v in means.items()}, "std_log10_rel_res": {k: round(v, 3) for k, v in stds.items()}, "paired_t": tests, "mg_beats_all": win_g}

    verdict = "成立" if all_win else ("有条件成立" if any_win else "已否证")
    out = {
        "project": "multigrid-vcycle-vs-sor-gauss-seidel-jacobi-lab--gem113k0--p12",
        "seeds": len(SEEDS),
        "work_budget": {"v_cycles": n_vcycles, "approx_vcycle_wu": 80, "smoother_sweeps": n_sweeps},
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    for ax, (gname, N) in zip(axes, grids):
        ys = [-summary[gname]["mean_log10_rel_res"][m] for m in methods]
        es = [summary[gname]["std_log10_rel_res"][m] for m in methods]
        bars = ax.bar(methods, ys, yerr=es, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(f"Grid {N}×{N} (~80 WU Budget)", fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Residual Reduction -log10(||r||/||b||)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8, rotation=12)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(y + e for y, e in zip(ys, es)) * 1.22 + 0.6
        ax.set_ylim(0, ymax)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + ymax * 0.025, f"{y:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"P12: Geometric Multigrid V-Cycle vs RB-SOR / GS / Jacobi (12 Seeds, 80 WU) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.2, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close(fig)
    print(f"P12 DONE verdict={verdict} means_65={summary['grid_65x65']['mean_log10_rel_res']}")

if __name__ == "__main__":
    main()
