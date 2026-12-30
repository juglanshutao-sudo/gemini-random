#!/usr/bin/env python3
"""P11 Exploratory R&D: Richardson, GMRES, BiCGSTAB, and NormalEq-CG on non-symmetric linear systems (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3701, 3713))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def make_nonsym(rng, n=40):
    # Strongly non-symmetric diagonally-shifted matrix with moderate condition number
    M = rng.standard_normal((n, n)) / math.sqrt(n)
    # Add skew-symmetric convection-like term + shift so eigenvalues have positive real part
    A = 3.2 * np.eye(n) + 0.9 * M + 1.1 * (M - M.T)
    b = rng.standard_normal(n)
    return A, b

def solve_richardson(A, b, omega=0.22, tol=1e-6, max_matvec=200):
    x = np.zeros_like(b)
    bn = np.linalg.norm(b) + 1e-15
    mv = 0
    for _ in range(max_matvec):
        r = b - A @ x; mv += 1
        rel = float(np.linalg.norm(r) / bn)
        if rel < tol: return x, mv, rel
        x = x + omega * r
    return x, mv, float(np.linalg.norm(b - A @ x) / bn)

def solve_gmres(A, b, tol=1e-6, max_matvec=200):
    n = len(b)
    bn = np.linalg.norm(b) + 1e-15
    m = min(n, max_matvec)
    V = np.zeros((n, m + 1))
    H = np.zeros((m + 1, m))
    V[:, 0] = b / bn
    mv = 0
    for j in range(m):
        w = A @ V[:, j]; mv += 1
        for i in range(j + 1):
            H[i, j] = float(V[:, i] @ w)
            w = w - H[i, j] * V[:, i]
        H[j + 1, j] = float(np.linalg.norm(w))
        if H[j + 1, j] > 1e-14:
            V[:, j + 1] = w / H[j + 1, j]
        e1 = np.zeros(j + 2); e1[0] = bn
        y, *_ = np.linalg.lstsq(H[:j + 2, :j + 1], e1, rcond=None)
        res = float(np.linalg.norm(H[:j + 2, :j + 1] @ y - e1) / bn)
        if res < tol:
            x = V[:, :j + 1] @ y
            return x, mv, float(np.linalg.norm(b - A @ x) / bn)
    e1 = np.zeros(m + 1); e1[0] = bn
    y, *_ = np.linalg.lstsq(H[:m + 1, :m], e1, rcond=None)
    x = V[:, :m] @ y
    return x, mv, float(np.linalg.norm(b - A @ x) / bn)

def solve_bicgstab(A, b, tol=1e-6, max_matvec=200):
    x = np.zeros_like(b)
    r = b.copy()  # x=0 => r=b (0 matvecs)
    r_hat = r.copy()
    bn = np.linalg.norm(b) + 1e-15
    rho_old = alpha = omega = 1.0
    v = np.zeros_like(b); p = np.zeros_like(b)
    mv = 0
    while mv < max_matvec:
        rho = float(r_hat @ r)
        if abs(rho) < 1e-30: break
        beta = (rho / rho_old) * (alpha / omega)
        p = r + beta * (p - omega * v)
        v = A @ p; mv += 1
        alpha = rho / float(r_hat @ v + 1e-30)
        s = r - alpha * v
        if float(np.linalg.norm(s) / bn) < tol:
            x = x + alpha * p
            return x, mv, float(np.linalg.norm(b - A @ x) / bn)
        t = A @ s; mv += 1
        omega = float((t @ s) / (t @ t + 1e-30))
        x = x + alpha * p + omega * s
        r = s - omega * t
        if float(np.linalg.norm(r) / bn) < tol:
            return x, mv, float(np.linalg.norm(b - A @ x) / bn)
        rho_old = rho
    return x, mv, float(np.linalg.norm(b - A @ x) / bn)

def solve_ne_cg(A, b, tol=1e-6, max_matvec=200):
    # CG on normal equations A^T A x = A^T b (2 matvecs per iteration)
    x = np.zeros_like(b)
    bn = np.linalg.norm(b) + 1e-15
    res = b.copy()  # x=0 => b - A@x = b (0 matvecs)
    r = A.T @ res; mv = 1
    p = r.copy()
    rs = float(r @ r)
    while mv < max_matvec:
        Ap = A @ p; AtAp = A.T @ Ap; mv += 2
        alpha = rs / float(p @ AtAp + 1e-30)
        x = x + alpha * p
        res = res - alpha * Ap  # exact residual update without extra A@x
        r = r - alpha * AtAp
        rel = float(np.linalg.norm(res) / bn)
        if rel < tol:
            return x, mv, rel
        rs_new = float(r @ r)
        p = r + (rs_new / (rs + 1e-30)) * p
        rs = rs_new
    return x, mv, float(np.linalg.norm(b - A @ x) / bn)

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Richardson", "NormalEq-CG", "BiCGSTAB", "GMRES"]
    mvs = {m: [] for m in methods}
    resids = {m: [] for m in methods}
    conds = []

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        A, b = make_nonsym(rng, n=40)
        conds.append(float(np.linalg.cond(A)))
        for m, fn in [
            ("Richardson", solve_richardson),
            ("NormalEq-CG", solve_ne_cg),
            ("BiCGSTAB", solve_bicgstab),
            ("GMRES", solve_gmres),
        ]:
            _, mv, rel = fn(A, b)
            mvs[m].append(mv)
            resids[m].append(rel)

    t_gm_bi, d_gm_bi = paired_t(mvs["GMRES"], mvs["BiCGSTAB"])
    t_gm_ne, d_gm_ne = paired_t(mvs["GMRES"], mvs["NormalEq-CG"])
    t_bi_ne, d_bi_ne = paired_t(mvs["BiCGSTAB"], mvs["NormalEq-CG"])

    # H1: GMRES beats BiCGSTAB and NormalEq-CG in matvec count to reach 1e-6 residual
    if t_gm_bi < -T_CRIT and t_gm_ne < -T_CRIT and np.mean(resids["GMRES"]) < 1e-5:
        verdict = "成立"
    elif t_gm_ne < -T_CRIT or t_bi_ne < -T_CRIT:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-37f4",
        "slot": "P11",
        "seeds": SEEDS,
        "mean_cond_A": round(float(np.mean(conds)), 2),
        "mean_matvecs": {m: round(float(np.mean(mvs[m])), 2) for m in methods},
        "std_matvecs": {m: round(float(np.std(mvs[m], ddof=1)), 2) for m in methods},
        "mean_rel_resid": {m: float(f"{np.mean(resids[m]):.2e}") for m in methods},
        "paired_t_matvecs": {
            "GMRES_vs_BiCGSTAB": {"t": round(t_gm_bi, 3), "mean_diff": round(d_gm_bi, 2)},
            "GMRES_vs_NormalEqCG": {"t": round(t_gm_ne, 3), "mean_diff": round(d_gm_ne, 2)},
            "BiCGSTAB_vs_NormalEqCG": {"t": round(t_bi_ne, 3), "mean_diff": round(d_bi_ne, 2)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("CONDITIONAL" if verdict == "有条件成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, ax = plt.subplots(figsize=(7.8, 4.4), dpi=130)
    ms = [np.mean(mvs[m]) for m in methods]
    ss = [np.std(mvs[m], ddof=1) for m in methods]
    colors = ["#6e7681", "#ffa657", "#58a6ff", "#3fb950"]
    bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
    top = max(m + s for m, s in zip(ms, ss))
    ax.set_ylim(0, top * 1.26)
    for b_bar, val, err in zip(bars, ms, ss):
        ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.035, f"{val:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Matrix-Vector Products (MatVecs) to 1e-6")
    ax.set_title(f"P11 Non-Symmetric Linear Solvers (Verdict: {summary['verdict_en']})", fontsize=11, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        A, b = make_nonsym(np.random.default_rng(1), n=16)
        x_ex = np.linalg.solve(A, b)
        for fn in (solve_gmres, solve_bicgstab, solve_ne_cg):
            x, mv, rel = fn(A, b)
            assert rel < 1e-5 and np.linalg.norm(x - x_ex) < 1e-4
        print("[PASS] P11 non-symmetric Krylov solver self-test")
        sys.exit(0)
    run_benchmark()
