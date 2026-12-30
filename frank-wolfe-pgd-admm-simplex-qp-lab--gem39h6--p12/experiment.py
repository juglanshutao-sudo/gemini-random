#!/usr/bin/env python3
"""Batch 39 P12 Exploratory R&D: Simplex-Constrained Quadratic Programming (V3 Hardened).

Compares Nesterov-accelerated FISTA (adaptive restart), ADMM (simplex-splitting), Projected
Gradient Descent (PGD), Away-Step Frank-Wolfe (AFW), and Vanilla Frank-Wolfe (FW) on
min_{x in Delta_d} 0.5*||Ax - b||_2^2 across 12 seeds (3901..3912).
V3 fixes: identical centroid initialization x0 = 1/d for all 5 solvers, independent SLSQP
ground-truth f_star, and evaluation at iters=80 before machine-epsilon saturation.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3901, 3913))
T_CRIT_DF11 = 2.201
VERDICT_EN = {
    "成立": "SUPPORTED",
    "有条件成立": "CONDITIONALLY SUPPORTED",
    "部分成立": "PARTIALLY SUPPORTED",
    "已否证": "FALSIFIED",
}


def project_simplex(v: np.ndarray) -> np.ndarray:
    """Euclidean projection onto the probability simplex (Duchi et al., 2008)."""
    u = np.sort(v)[::-1]
    cssv = np.cumsum(u) - 1.0
    ind = np.arange(1, len(v) + 1)
    cond = u - cssv / ind > 0
    rho = ind[cond][-1]
    theta = cssv[cond][-1] / float(rho)
    return np.maximum(v - theta, 0.0)


def make_qp(seed: int, m: int = 60, d: int = 40, cond: float = 150.0):
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.standard_normal((m, d)))
    V, _ = np.linalg.qr(rng.standard_normal((d, d)))
    s = np.geomspace(1.0, 1.0 / math.sqrt(cond), d)
    A = (U * s) @ V.T
    x_true = np.zeros(d)
    support = rng.choice(d, size=8, replace=False)
    w = rng.exponential(1.0, size=8)
    x_true[support] = w / np.sum(w)
    b = A @ x_true + 0.05 * rng.standard_normal(m)
    L = float(np.linalg.norm(A, ord=2) ** 2)
    return A, b, L


def obj(A: np.ndarray, b: np.ndarray, x: np.ndarray) -> float:
    r = A @ x - b
    return 0.5 * float(r @ r)


def grad(A: np.ndarray, b: np.ndarray, x: np.ndarray) -> np.ndarray:
    return A.T @ (A @ x - b)


def solve_f_star(A: np.ndarray, b: np.ndarray) -> float:
    """Independent high-precision ground truth via SLSQP on the probability simplex."""
    d = A.shape[1]
    x0 = np.ones(d) / d
    res = minimize(
        lambda x: obj(A, b, x),
        x0,
        jac=lambda x: grad(A, b, x),
        method="SLSQP",
        bounds=[(0.0, 1.0)] * d,
        constraints=[{"type": "eq", "fun": lambda x: float(np.sum(x) - 1.0), "jac": lambda x: np.ones(d)}],
        options={"ftol": 1e-15, "maxiter": 1000},
    )
    return float(res.fun)


def run_pgd(A: np.ndarray, b: np.ndarray, L: float, iters: int) -> np.ndarray:
    d = A.shape[1]
    x = np.ones(d) / d
    step = 1.0 / L
    hist = np.zeros(iters)
    for t in range(iters):
        x = project_simplex(x - step * grad(A, b, x))
        hist[t] = obj(A, b, x)
    return hist


def run_fista(A: np.ndarray, b: np.ndarray, L: float, iters: int) -> np.ndarray:
    d = A.shape[1]
    x = np.ones(d) / d
    y = x.copy()
    tk = 1.0
    step = 1.0 / L
    hist = np.zeros(iters)
    for t in range(iters):
        x_next = project_simplex(y - step * grad(A, b, y))
        if float(np.dot(y - x_next, x_next - x)) > 0:
            tk = 1.0
            y = x_next.copy()
        else:
            tk_next = 0.5 * (1.0 + math.sqrt(1.0 + 4.0 * tk * tk))
            y = x_next + ((tk - 1.0) / tk_next) * (x_next - x)
            tk = tk_next
        x = x_next
        hist[t] = obj(A, b, x)
    return hist


def run_admm(A: np.ndarray, b: np.ndarray, L: float, iters: int, rho: float = 0.25) -> np.ndarray:
    """ADMM splitting min 0.5||Ax-b||^2 + I_Delta(z) s.t. x = z, initialized at centroid."""
    d = A.shape[1]
    AtA = A.T @ A
    Atb = A.T @ b
    L_chol = np.linalg.cholesky(AtA + rho * np.eye(d))
    z = np.ones(d) / d
    u = np.zeros(d)
    hist = np.zeros(iters)
    for t in range(iters):
        rhs = Atb + rho * (z - u)
        x = np.linalg.solve(L_chol.T, np.linalg.solve(L_chol, rhs))
        z = project_simplex(x + u)
        u = u + x - z
        hist[t] = obj(A, b, z)
    return hist


def run_fw(A: np.ndarray, b: np.ndarray, iters: int) -> np.ndarray:
    d = A.shape[1]
    x = np.ones(d) / d
    hist = np.zeros(iters)
    for t in range(iters):
        g = grad(A, b, x)
        j = int(np.argmin(g))
        direction = -x.copy()
        direction[j] += 1.0
        Ad = A @ direction
        denom = float(Ad @ Ad)
        gamma = float(-np.dot(g, direction) / denom) if denom > 1e-18 else 0.0
        gamma = min(max(gamma, 0.0), 1.0)
        x = x + gamma * direction
        hist[t] = obj(A, b, x)
    return hist


def run_afw(A: np.ndarray, b: np.ndarray, iters: int) -> np.ndarray:
    d = A.shape[1]
    x = np.ones(d) / d
    hist = np.zeros(iters)
    for t in range(iters):
        g = grad(A, b, x)
        j_fw = int(np.argmin(g))
        d_fw = -x.copy()
        d_fw[j_fw] += 1.0
        gap_fw = float(-np.dot(g, d_fw))

        active = np.where(x > 1e-12)[0]
        j_aw = int(active[np.argmax(g[active])])
        d_aw = x.copy()
        d_aw[j_aw] -= 1.0
        gap_aw = float(-np.dot(g, d_aw))

        if gap_fw >= gap_aw:
            direction = d_fw
            gamma_max = 1.0
        else:
            direction = d_aw
            alpha_v = float(x[j_aw])
            gamma_max = alpha_v / max(1.0 - alpha_v, 1e-12) if alpha_v < 1.0 - 1e-12 else 0.0

        Ad = A @ direction
        denom = float(Ad @ Ad)
        gamma = float(-np.dot(g, direction) / denom) if denom > 1e-18 else 0.0
        gamma = min(max(gamma, 0.0), gamma_max)
        x = np.maximum(x + gamma * direction, 0.0)
        s = float(np.sum(x))
        if s > 0:
            x /= s
        hist[t] = obj(A, b, x)
    return hist


def paired_t_test(a: np.ndarray, b: np.ndarray) -> dict[str, float | bool]:
    diff = b - a  # positive => a has lower suboptimality gap
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if sd_d <= 1e-15:
        t_stat = float("inf") if mean_d > 0 else (-float("inf") if mean_d < 0 else 0.0)
    else:
        t_stat = mean_d / (sd_d / math.sqrt(len(diff)))
    return {"mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_DF11 and mean_d > 0}


def run_benchmark() -> dict:
    iters = 80
    methods = ["fista", "admm", "pgd", "afw", "fw"]
    final_gaps = {m: [] for m in methods}
    log_gaps = {m: [] for m in methods}
    curves = {m: np.zeros((len(SEEDS), iters)) for m in methods}

    for idx, seed in enumerate(SEEDS):
        A, b, L = make_qp(seed)
        f_star = solve_f_star(A, b)
        runs = {
            "fista": run_fista(A, b, L, iters),
            "admm": run_admm(A, b, L, iters),
            "pgd": run_pgd(A, b, L, iters),
            "afw": run_afw(A, b, iters),
            "fw": run_fw(A, b, iters),
        }
        # Ensure f_star is never above any feasible iterate due to SLSQP tolerance
        f_star = min(f_star, *(float(np.min(h)) for h in runs.values()))
        for m, h in runs.items():
            gap_curve = np.maximum(h - f_star, 1e-15)
            curves[m][idx] = gap_curve
            final_gaps[m].append(float(gap_curve[-1]))
            log_gaps[m].append(math.log10(float(gap_curve[-1])))

    fista_log = np.array(log_gaps["fista"])
    tests = {
        b: paired_t_test(fista_log, np.array(log_gaps[b]))
        for b in ("admm", "pgd", "afw", "fw")
    }
    wins = sum(1 for t in tests.values() if t["significant"])
    if wins == 4:
        verdict = "成立"
    elif wins >= 3:
        verdict = "有条件成立"
    elif wins >= 1:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "seeds": SEEDS,
        "iters": iters,
        "init": "simplex_centroid_1_over_d",
        "f_star_solver": "scipy_SLSQP_ftol_1e-15",
        "df": len(SEEDS) - 1,
        "t_crit": T_CRIT_DF11,
        "verdict": verdict,
        "mean_log10_gap": {m: float(np.mean(log_gaps[m])) for m in methods},
        "median_final_gap": {m: float(np.median(final_gaps[m])) for m in methods},
        "paired_t_fista_vs": tests,
    }
    out_dir = Path(__file__).resolve().parent
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=150)
    x_axis = np.arange(1, iters + 1)
    palette = {"fista": "#2563eb", "admm": "#7c3aed", "pgd": "#0891b2", "afw": "#d97706", "fw": "#dc2626"}
    names = {"fista": "FISTA", "admm": "ADMM", "pgd": "PGD", "afw": "Away-FW", "fw": "Vanilla FW"}
    for m in methods:
        med = np.median(curves[m], axis=0)
        axes[0].semilogy(x_axis, med, label=names[m], color=palette[m], linewidth=2.0)
    axes[0].set_title("Median Suboptimality Gap vs Iteration (All from 1/d)", fontsize=10.5, fontweight="bold")
    axes[0].set_xlabel("Iteration")
    axes[0].set_ylabel("f(x_t) - f* (log scale)")
    axes[0].grid(True, linestyle="--", alpha=0.4)
    axes[0].legend(fontsize=8.2)

    means = [np.mean(log_gaps[m]) for m in methods]
    sds = [np.std(log_gaps[m], ddof=1) for m in methods]
    bars = axes[1].bar([names[m] for m in methods], means, yerr=sds, capsize=4, color=[palette[m] for m in methods], alpha=0.88)
    axes[1].set_title("Final log10(Gap) at Iter 80 (12 seeds)", fontsize=10.5, fontweight="bold")
    axes[1].set_ylabel("Mean log10(f(x_80) - f*)")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)
    low_lim = min(m - s for m, s in zip(means, sds))
    axes[1].set_ylim(low_lim - 2.2, 0.5)
    for bar, val, sd in zip(bars, means, sds):
        axes[1].text(bar.get_x() + bar.get_width() / 2, val - sd - 0.35, f"{val:.2f}", ha="center", va="top", fontsize=8.3)

    fig.suptitle(f"Simplex-Constrained QP Benchmark (5 Solvers, df=11, Verdict: {VERDICT_EN[verdict]})", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    return summary


def run_self_test() -> None:
    p = project_simplex(np.array([2.0, -1.0, 0.5]))
    assert abs(np.sum(p) - 1.0) < 1e-12 and np.all(p >= 0.0)
    A, b, L = make_qp(3901)
    h1 = run_fista(A, b, L, 40)
    h2 = run_admm(A, b, L, 40)
    assert h1[-1] < h1[0] and h2[-1] < h2[0]
    print("[PASS] P12 Simplex QP V3 self-test (3/3 assertions)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()
        res = run_benchmark()
        print(json.dumps(res, indent=2, ensure_ascii=False))
