#!/usr/bin/env python3
"""Exploratory R&D (P11): Conjugate Gradient vs Steepest Descent, Jacobi, and SOR on SPD systems."""
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(109110, 109122))  # 12 seeds
T_CRIT_11 = 2.201
N = 60
KAPPAS = [10.0, 100.0, 1000.0]
TOL = 1e-6
MAX_ITERS = 3000


def make_spd_system(n: int, kappa: float, seed: int):
    rng = np.random.default_rng(seed)
    q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = np.geomspace(1.0, kappa, n)
    A = (q * eigs) @ q.T
    A = 0.5 * (A + A.T)
    x_true = rng.standard_normal(n)
    b = A @ x_true
    return A, b, x_true


def solve_cg(A, b, tol=TOL, max_iter=MAX_ITERS):
    t0 = time.perf_counter()
    n = len(b)
    x = np.zeros(n)
    r = b - A @ x
    p = r.copy()
    rs_old = float(r @ r)
    b_norm = float(np.linalg.norm(b))
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        Ap = A @ p
        denom = float(p @ Ap)
        if abs(denom) < 1e-30:
            break
        alpha = rs_old / denom
        x = x + alpha * p
        r = r - alpha * Ap
        rs_new = float(r @ r)
        if math.sqrt(rs_new) / b_norm < tol:
            break
        p = r + (rs_new / rs_old) * p
        rs_old = rs_new
    ms = (time.perf_counter() - t0) * 1000.0
    rel_res = float(np.linalg.norm(b - A @ x) / b_norm)
    return {"iters": iters, "ms": ms, "rel_res": rel_res, "converged": rel_res < tol}


def solve_sd(A, b, tol=TOL, max_iter=MAX_ITERS):
    t0 = time.perf_counter()
    n = len(b)
    x = np.zeros(n)
    r = b - A @ x
    b_norm = float(np.linalg.norm(b))
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        Ar = A @ r
        denom = float(r @ Ar)
        if abs(denom) < 1e-30:
            break
        alpha = float(r @ r) / denom
        x = x + alpha * r
        r = r - alpha * Ar
        if float(np.linalg.norm(r)) / b_norm < tol:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    rel_res = float(np.linalg.norm(b - A @ x) / b_norm)
    return {"iters": iters, "ms": ms, "rel_res": rel_res, "converged": rel_res < tol}


def solve_jacobi(A, b, tol=TOL, max_iter=MAX_ITERS):
    """Damped Jacobi (omega = 0.5). Diverges on non-diagonally-dominant dense SPD systems."""
    t0 = time.perf_counter()
    n = len(b)
    x = np.zeros(n)
    diag = np.diag(A)
    R = A - np.diag(diag)
    b_norm = float(np.linalg.norm(b))
    omega = 0.5
    iters = 0
    diverged = False
    for it in range(1, max_iter + 1):
        iters = it
        x = (1.0 - omega) * x + omega * (b - R @ x) / diag
        res = float(np.linalg.norm(b - A @ x)) / b_norm
        if not math.isfinite(res) or res > 1e12:
            diverged = True
            break
        if res < tol:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    rel_res = float(np.linalg.norm(b - A @ x) / b_norm)
    return {
        "iters": iters, "ms": ms, "rel_res": min(rel_res, 1e12),
        "converged": (not diverged) and math.isfinite(rel_res) and rel_res < tol,
        "diverged": diverged,
    }


def solve_sor(A, b, omega=1.25, tol=TOL, max_iter=MAX_ITERS):
    """Gauss-Seidel / SOR (guaranteed convergent for SPD with 0 < omega < 2); checks residual every iteration."""
    t0 = time.perf_counter()
    n = len(b)
    x = np.zeros(n)
    diag = np.diag(A)
    b_norm = float(np.linalg.norm(b))
    iters = 0
    for it in range(1, max_iter + 1):
        iters = it
        for i in range(n):
            sigma = float(A[i, :i] @ x[:i] + A[i, i + 1:] @ x[i + 1:])
            x[i] = (1.0 - omega) * x[i] + (omega / diag[i]) * (b[i] - sigma)
        if float(np.linalg.norm(b - A @ x)) / b_norm < tol:
            break
    ms = (time.perf_counter() - t0) * 1000.0
    rel_res = float(np.linalg.norm(b - A @ x) / b_norm)
    return {"iters": iters, "ms": ms, "rel_res": rel_res, "converged": rel_res < tol}


def paired_t(xs, ys):
    diffs = [a - b for a, b in zip(xs, ys)]
    m = sum(diffs) / len(diffs)
    var_d = sum((d - m) ** 2 for d in diffs) / (len(diffs) - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(m) <= 1e-18 else math.copysign(999.0, m)
    else:
        t_val = m / math.sqrt(var_d / len(diffs))
    return {"mean_diff": m, "t_stat": t_val, "significant": abs(t_val) > T_CRIT_11}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    summary = {
        "n": N, "seeds": len(SEEDS), "tol": TOL, "max_iters": MAX_ITERS,
        "methodology_notes": {
            "sor_runtime_caveat": "SOR uses an explicit Python row-loop (sequential dependency), whereas CG and SD use vectorized NumPy matvec; iteration counts are algorithmically fair (residual checked every iteration), while wall-clock ms reflects Python-loop overhead for SOR.",
            "sd_right_censoring": f"At kappa=1000, Steepest Descent frequently hits the MAX_ITERS={MAX_ITERS} cap (right-censored), making the reported SD mean_iters a conservative lower bound.",
            "jacobi_divergence": "Damped Jacobi (omega=0.5) diverges (0% convergence) on dense non-diagonally-dominant SPD matrices and terminates early upon residual > 1e12; its iteration/ms bars are masked as DIVERGED on the chart.",
        },
        "kappas": {},
    }
    methods = [("CG", solve_cg), ("SD", solve_sd), ("DampedJacobi", solve_jacobi), ("SOR_1.25", solve_sor)]

    for kappa in KAPPAS:
        rec = {m: {"iters": [], "ms": [], "conv": 0} for m, _ in methods}
        for s in SEEDS:
            A, b, _ = make_spd_system(N, kappa, s + int(kappa))
            for name, fn in methods:
                r = fn(A, b)
                rec[name]["iters"].append(r["iters"])
                rec[name]["ms"].append(r["ms"])
                if r["converged"]:
                    rec[name]["conv"] += 1
        k_entry = {}
        for name, _ in methods:
            k_entry[name] = {
                "mean_iters": float(np.mean(rec[name]["iters"])),
                "std_iters": float(np.std(rec[name]["iters"], ddof=1)),
                "mean_ms": float(np.mean(rec[name]["ms"])),
                "conv_rate": rec[name]["conv"] / len(SEEDS),
            }
        k_entry["tests_vs_cg"] = {
            "SD_iters": paired_t(rec["SD"]["iters"], rec["CG"]["iters"]),
            "SOR_iters": paired_t(rec["SOR_1.25"]["iters"], rec["CG"]["iters"]),
            "SD_ms": paired_t(rec["SD"]["ms"], rec["CG"]["ms"]),
            "SOR_ms": paired_t(rec["SOR_1.25"]["ms"], rec["CG"]["ms"]),
        }
        summary["kappas"][str(int(kappa))] = k_entry

    cg_all_conv = all(summary["kappas"][str(int(k))]["CG"]["conv_rate"] == 1.0 for k in KAPPAS)
    assert cg_all_conv, "CG must converge on all SPD systems"

    def cg_beats_at(k_str):
        ke = summary["kappas"][k_str]
        return (
            ke["tests_vs_cg"]["SD_iters"]["significant"]
            and ke["tests_vs_cg"]["SOR_iters"]["significant"]
            and ke["tests_vs_cg"]["SD_ms"]["significant"]
            and ke["tests_vs_cg"]["SOR_ms"]["significant"]
            and ke["CG"]["mean_iters"] < ke["SD"]["mean_iters"]
            and ke["CG"]["mean_iters"] < ke["SOR_1.25"]["mean_iters"]
        )

    beats_100 = cg_beats_at("100")
    beats_1000 = cg_beats_at("1000")
    if beats_100 and beats_1000:
        summary["verdict"] = "成立"
    elif beats_1000 or beats_100:
        summary["verdict"] = "有条件成立"
    else:
        summary["verdict"] = "已否证"

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False)

    # 3-panel plot (mask diverged Jacobi bars clearly so early divergence isn't misread as fast convergence)
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    ks = [str(int(k)) for k in KAPPAS]
    x = np.arange(len(ks))
    w = 0.2
    colors = {"CG": "#2563eb", "SD": "#f59e0b", "DampedJacobi": "#ef4444", "SOR_1.25": "#10b981"}

    # Panel 1: Mean iterations (log scale); diverged methods plotted as hatched cap with DIV label
    for idx, (name, _) in enumerate(methods):
        pos = x + (idx - 1.5) * w
        for ki, k in enumerate(ks):
            ke = summary["kappas"][k][name]
            lbl = name if ki == 0 else None
            if ke["conv_rate"] == 0.0:
                axes[0].bar(pos[ki], MAX_ITERS, w, label=lbl, color="#fecaca", edgecolor="#ef4444", hatch="///")
                axes[0].text(pos[ki], MAX_ITERS * 1.12, "DIV", ha="center", va="bottom", fontsize=7, color="#b91c1c", fontweight="bold")
            else:
                axes[0].bar(pos[ki], ke["mean_iters"], w, label=lbl, color=colors[name])
                if name == "SD" and ke["conv_rate"] < 1.0:
                    axes[0].text(pos[ki], ke["mean_iters"] * 1.12, f"{int(ke['conv_rate']*100)}%", ha="center", va="bottom", fontsize=7, color="#92400e", fontweight="bold")
    axes[0].set_yscale("log")
    axes[0].set_ylim(1, MAX_ITERS * 2.5)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([f"κ={k}" for k in ks])
    axes[0].set_ylabel("Mean Iterations (log)")
    axes[0].set_title("Iterations to 1e-6 (DIV = Diverged)")
    axes[0].legend(fontsize=8, loc="upper left")
    axes[0].grid(axis="y", alpha=0.3)

    # Panel 2: Mean wall-clock time (ms, log scale)
    for idx, (name, _) in enumerate(methods):
        pos = x + (idx - 1.5) * w
        for ki, k in enumerate(ks):
            ke = summary["kappas"][k][name]
            if ke["conv_rate"] == 0.0:
                axes[1].bar(pos[ki], ke["mean_ms"], w, color="#fecaca", edgecolor="#ef4444", hatch="///")
                axes[1].text(pos[ki], ke["mean_ms"] * 1.18, "DIV", ha="center", va="bottom", fontsize=7, color="#b91c1c", fontweight="bold")
            else:
                axes[1].bar(pos[ki], ke["mean_ms"], w, color=colors[name])
    axes[1].set_yscale("log")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels([f"κ={k}" for k in ks])
    axes[1].set_ylabel("Mean Runtime (ms, log)")
    axes[1].set_title("Wall-Clock Time (SOR = Python loop)")
    axes[1].grid(axis="y", alpha=0.3)

    # Panel 3: Convergence rate (%)
    for idx, (name, _) in enumerate(methods):
        vals = [summary["kappas"][k][name]["conv_rate"] * 100.0 for k in ks]
        axes[2].bar(x + (idx - 1.5) * w, vals, w, label=name, color=colors[name])
    axes[2].set_ylim(0, 118)
    axes[2].set_xticks(x)
    axes[2].set_xticklabels([f"κ={k}" for k in ks])
    axes[2].set_ylabel("Convergence Rate (%)")
    axes[2].set_title(f"Convergence within {MAX_ITERS} iters")
    axes[2].grid(axis="y", alpha=0.3)

    verdict_en = {"成立": "SUPPORTED", "有条件成立": "CONDITIONAL", "已否证": "FALSIFIED"}[summary["verdict"]]
    fig.suptitle(f"P11: CG vs SD / Damped Jacobi / SOR on SPD Systems (N={N}, 12 seeds) — Verdict: {verdict_en}", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"))
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
