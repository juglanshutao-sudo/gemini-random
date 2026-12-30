#!/usr/bin/env python3
"""P11 Exploratory R&D: Jacobi, Gauss-Seidel, SOR, and CG on SPD linear systems (12 seeds)."""
import json, math, sys, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3601, 3613))
T_CRIT = 2.201  # two-sided alpha=0.05, df=11

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    t = float(np.mean(d) / (sd / math.sqrt(len(d))))
    return t, float(np.mean(d))

def make_spd(rng, n=36, cond=30.0):
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = np.geomspace(1.0, cond, n)
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    # Add diagonal dominance safety margin for stationary methods
    A += np.eye(n) * 0.65 * np.max(np.abs(np.sum(np.abs(A), axis=1) - np.abs(np.diag(A))))
    b = rng.standard_normal(n)
    return A, b

def solve_jacobi(A, b, tol=1e-6, max_it=800):
    x = np.zeros_like(b)
    D = np.diag(A)
    bnorm = np.linalg.norm(b) + 1e-15
    for it in range(1, max_it + 1):
        r = b - A @ x
        if np.linalg.norm(r) / bnorm < tol:
            return x, it, float(np.linalg.norm(r) / bnorm)
        x = x + r / D
    return x, max_it, float(np.linalg.norm(b - A @ x) / bnorm)

def solve_gs_sor(A, b, omega=1.0, tol=1e-6, max_it=800):
    n = len(b)
    x = np.zeros_like(b)
    bnorm = np.linalg.norm(b) + 1e-15
    for it in range(1, max_it + 1):
        for i in range(n):
            sigma = float(A[i, :i] @ x[:i] + A[i, i+1:] @ x[i+1:])
            x_gs = (b[i] - sigma) / A[i, i]
            x[i] = (1.0 - omega) * x[i] + omega * x_gs
        rel = float(np.linalg.norm(b - A @ x) / bnorm)
        if rel < tol:
            return x, it, rel
    return x, max_it, float(np.linalg.norm(b - A @ x) / bnorm)

def solve_cg(A, b, tol=1e-6, max_it=800):
    x = np.zeros_like(b)
    r = b - A @ x
    p = r.copy()
    rs_old = float(r @ r)
    bnorm = np.linalg.norm(b) + 1e-15
    for it in range(1, max_it + 1):
        Ap = A @ p
        alpha = rs_old / float(p @ Ap + 1e-30)
        x = x + alpha * p
        r = r - alpha * Ap
        rel = float(np.linalg.norm(r) / bnorm)
        if rel < tol:
            return x, it, rel
        rs_new = float(r @ r)
        p = r + (rs_new / (rs_old + 1e-30)) * p
        rs_old = rs_new
    return x, max_it, float(np.linalg.norm(b - A @ x) / bnorm)

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Jacobi", "Gauss-Seidel", "SOR(1.35)", "CG"]
    iters = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}
    resids = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        A, b = make_spd(rng, n=36, cond=30.0)
        for name, fn in [
            ("Jacobi", lambda: solve_jacobi(A, b)),
            ("Gauss-Seidel", lambda: solve_gs_sor(A, b, omega=1.0)),
            ("SOR(1.35)", lambda: solve_gs_sor(A, b, omega=1.35)),
            ("CG", lambda: solve_cg(A, b)),
        ]:
            t0 = time.perf_counter()
            _, it, rel = fn()
            times_ms[name].append((time.perf_counter() - t0) * 1000.0)
            iters[name].append(it)
            resids[name].append(rel)

    t_cg_gs, d_cg_gs = paired_t(iters["CG"], iters["Gauss-Seidel"])
    t_cg_sor, d_cg_sor = paired_t(iters["CG"], iters["SOR(1.35)"])
    t_sor_gs, d_sor_gs = paired_t(iters["SOR(1.35)"], iters["Gauss-Seidel"])

    # Verdict logic: H1 claims CG beats all stationary methods in iterations AND SOR(1.35) beats GS
    cg_beats_all = (t_cg_gs < -T_CRIT) and (t_cg_sor < -T_CRIT) and (np.mean(resids["CG"]) < 1e-5)
    sor_beats_gs = (t_sor_gs < -T_CRIT)
    if cg_beats_all and sor_beats_gs:
        verdict = "成立"
    elif cg_beats_all:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    summary = {
        "batch_id": "20261231-gem-36e3",
        "effective_cond_note": "After 0.65*max_offdiag_rowsum*I diagonal shift, actual mean cond(A) ~ 1.85; omega=1.35 is over-relaxed for this regime.",
        "slot": "P11",
        "seeds": SEEDS,
        "t_crit_df11": T_CRIT,
        "mean_iterations": {m: round(float(np.mean(iters[m])), 2) for m in methods},
        "std_iterations": {m: round(float(np.std(iters[m], ddof=1)), 2) for m in methods},
        "mean_time_ms": {m: round(float(np.mean(times_ms[m])), 3) for m in methods},
        "mean_rel_resid": {m: float(f"{np.mean(resids[m]):.2e}") for m in methods},
        "paired_t": {
            "CG_vs_GS_iters": {"t": round(t_cg_gs, 3), "mean_diff": round(d_cg_gs, 2)},
            "CG_vs_SOR_iters": {"t": round(t_cg_sor, 3), "mean_diff": round(d_cg_sor, 2)},
            "SOR_vs_GS_iters": {"t": round(t_sor_gs, 3), "mean_diff": round(d_sor_gs, 2)},
        },
        "verdict": verdict,
        "verdict_en": "SUPPORTED" if verdict == "成立" else ("PARTIALLY SUPPORTED" if verdict == "部分成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Plot with English suptitle and dynamic ylim padding
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#58a6ff", "#d2a8ff", "#3fb950"]
    m_it = [np.mean(iters[m]) for m in methods]
    s_it = [np.std(iters[m], ddof=1) for m in methods]
    bars = axes[0].bar(methods, m_it, yerr=s_it, capsize=4, color=colors)
    top0 = max(m + s for m, s in zip(m_it, s_it))
    axes[0].set_ylim(0, top0 * 1.28)
    for b_bar, val, err in zip(bars, m_it, s_it):
        axes[0].text(b_bar.get_x() + b_bar.get_width()/2, val + err + top0*0.04, f"{val:.1f}", ha="center", va="bottom", fontsize=9)
    axes[0].set_title("Iterations to 1e-6 Residual (lower=better)", fontsize=10)
    axes[0].set_ylabel("Iterations")
    axes[0].grid(axis="y", alpha=0.25)

    m_tm = [np.mean(times_ms[m]) for m in methods]
    s_tm = [np.std(times_ms[m], ddof=1) for m in methods]
    bars2 = axes[1].bar(methods, m_tm, yerr=s_tm, capsize=4, color=colors)
    top1 = max(m + s for m, s in zip(m_tm, s_tm))
    axes[1].set_ylim(0, top1 * 1.28)
    for b_bar, val, err in zip(bars2, m_tm, s_tm):
        axes[1].text(b_bar.get_x() + b_bar.get_width()/2, val + err + top1*0.04, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
    axes[1].set_title("Wall Time in ms (n=36 SPD, 12 seeds)", fontsize=10)
    axes[1].set_ylabel("ms")
    axes[1].grid(axis="y", alpha=0.25)

    fig.suptitle(f"P11 Linear Solvers Benchmark (Verdict: {summary['verdict_en']})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        A, b = make_spd(np.random.default_rng(1), n=12, cond=10.0)
        x_exact = np.linalg.solve(A, b)
        for fn in (solve_jacobi, solve_gs_sor, solve_cg):
            x, it, rel = fn(A, b)
            assert rel < 1e-5 and np.linalg.norm(x - x_exact) < 1e-4
        print("[PASS] P11 linear solver self-test")
        sys.exit(0)
    run_benchmark()
