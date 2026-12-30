#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 21 P15 — V3 Single-Threaded BLAS & O(N) LDL^T Hardened):
Dense SPD Linear System Solvers — Cholesky (LL^T) vs Pivoted LU vs Symmetric Bunch-Kaufman LDL^T
across Well-Conditioned (kappa=1e2), Moderate (kappa=1e6), and Ill-Conditioned (kappa=1e11) SPD Matrices.
"""
import os
# Pin BLAS/OpenMP to 1 thread BEFORE importing NumPy/SciPy to eliminate container thread-pool jitter
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import argparse
import json
import random
import statistics
import time
from pathlib import Path

import numpy as np
from scipy.linalg import cho_factor, cho_solve, lu_factor, lu_solve, ldl, solve_triangular
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {
    "成立": "Supported",
    "有条件成立": "Conditionally Supported",
    "部分成立": "Partially Supported",
    "已否证": "Falsified",
}


def make_spd_matrix(n: int, kappa: float, seed: int):
    rng = np.random.default_rng(seed)
    M = rng.standard_normal((n, n))
    Q, _ = np.linalg.qr(M)
    eigs = np.geomspace(1.0, 1.0 / kappa, n)
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    x_true = rng.standard_normal(n)
    b = A @ x_true
    return A, b, x_true


def solve_cholesky(A, b):
    c, low = cho_factor(A, lower=True, check_finite=False)
    return cho_solve((c, low), b, check_finite=False)


def solve_lu(A, b):
    lu, piv = lu_factor(A, check_finite=False)
    return lu_solve((lu, piv), b, check_finite=False)


def _solve_block_diag_d(d, z):
    """O(N) solver for symmetric block-diagonal D (1x1 and 2x2 blocks from Bunch-Kaufman LDL^T)."""
    n = d.shape[0]
    w = np.empty(n, dtype=np.float64)
    i = 0
    while i < n:
        if i + 1 < n and d[i + 1, i] != 0.0:
            a, b_val, c = d[i, i], d[i + 1, i], d[i + 1, i + 1]
            det = a * c - b_val * b_val
            w[i] = (c * z[i] - b_val * z[i + 1]) / det
            w[i + 1] = (-b_val * z[i] + a * z[i + 1]) / det
            i += 2
        else:
            w[i] = z[i] / d[i, i]
            i += 1
    return w


def solve_ldlt(A, b):
    lu, d, perm = ldl(A, lower=True, check_finite=False)
    pb = b[perm]
    L = lu[perm, :]
    z = solve_triangular(L, pb, lower=True, unit_diagonal=True, check_finite=False)
    w = _solve_block_diag_d(d, z)
    y = solve_triangular(L.T, w, lower=False, unit_diagonal=True, check_finite=False)
    x = np.empty_like(y)
    x[perm] = y
    return x


def rel_residual(A, x, b):
    return float(np.linalg.norm(A @ x - b) / (np.linalg.norm(A, ord=2) * np.linalg.norm(x) + 1e-30))


def _iqr(xs):
    q = statistics.quantiles(xs, n=4)
    return round(q[2] - q[0], 3)


def self_test():
    A, b, x_true = make_spd_matrix(50, 1e4, 42)
    x1 = solve_cholesky(A, b)
    x2 = solve_lu(A, b)
    x3 = solve_ldlt(A, b)
    assert np.linalg.norm(x1 - x_true) / np.linalg.norm(x_true) < 1e-10
    assert np.linalg.norm(x2 - x_true) / np.linalg.norm(x_true) < 1e-10
    assert np.linalg.norm(x3 - x_true) / np.linalg.norm(x_true) < 1e-10
    print(json.dumps({"self_test": "PASS", "rel_err_chol": float(np.linalg.norm(x1 - x_true) / np.linalg.norm(x_true))}))


def run_benchmark(out_dir: Path):
    seeds = list(range(801, 813))  # 12 seeds
    n = 320
    # Warmup LAPACK kernels once
    Aw, bw, _ = make_spd_matrix(n, 10.0, 999)
    solve_cholesky(Aw, bw)
    solve_lu(Aw, bw)
    solve_ldlt(Aw, bw)

    regimes = [
        ("well_cond_1e2", 1e2),
        ("moderate_1e6", 1e6),
        ("ill_cond_1e11", 1e11),
    ]
    summary = {}
    raw_ms = {}

    for name, kappa in regimes:
        t_chol, t_lu, t_ldl = [], [], []
        res_chol, res_lu, res_ldl = [], [], []
        fwd_chol = []
        chol_ok = 0

        for s in seeds:
            A, b, x_true = make_spd_matrix(n, kappa, s)
            norm_xt = float(np.linalg.norm(x_true))
            order = ["chol", "lu", "ldl"]
            random.Random(s + int(np.log10(kappa))).shuffle(order)
            for alg in order:
                t0 = time.perf_counter()
                if alg == "chol":
                    x = solve_cholesky(A, b)
                    t_chol.append((time.perf_counter() - t0) * 1000.0)
                    r = rel_residual(A, x, b)
                    res_chol.append(r)
                    fwd_chol.append(float(np.linalg.norm(x - x_true) / norm_xt))
                    if r < 1e-12:
                        chol_ok += 1
                elif alg == "lu":
                    x = solve_lu(A, b)
                    t_lu.append((time.perf_counter() - t0) * 1000.0)
                    res_lu.append(rel_residual(A, x, b))
                else:
                    x = solve_ldlt(A, b)
                    t_ldl.append((time.perf_counter() - t0) * 1000.0)
                    res_ldl.append(rel_residual(A, x, b))

        mc = statistics.median(t_chol)
        ml = statistics.median(t_lu)
        md = statistics.median(t_ldl)
        summary[name] = {
            "kappa": kappa,
            "chol_median_ms": round(mc, 3),
            "chol_iqr_ms": _iqr(t_chol),
            "lu_median_ms": round(ml, 3),
            "lu_iqr_ms": _iqr(t_lu),
            "ldl_median_ms": round(md, 3),
            "ldl_iqr_ms": _iqr(t_ldl),
            "lu_over_chol_speedup": round(ml / max(mc, 1e-6), 2),
            "chol_median_rel_res": float(f"{statistics.median(res_chol):.3e}"),
            "chol_median_fwd_err": float(f"{statistics.median(fwd_chol):.3e}"),
            "lu_median_rel_res": float(f"{statistics.median(res_lu):.3e}"),
            "ldl_median_rel_res": float(f"{statistics.median(res_ldl):.3e}"),
            "chol_pass_1e12": f"{chol_ok}/12",
        }
        raw_ms[name] = {
            "chol": [round(v, 3) for v in t_chol],
            "lu": [round(v, 3) for v in t_lu],
            "ldl": [round(v, 3) for v in t_ldl],
        }

    h1_pass = all(summary[r[0]]["lu_over_chol_speedup"] >= 1.35 for r in regimes)
    h2_pass = summary["ill_cond_1e11"]["chol_pass_1e12"] == "12/12"

    if h1_pass and h2_pass:
        verdict = "成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Dense SPD Solvers (V3 Single-Thread BLAS + O(N) LDL^T, N=320): Cholesky vs Pivoted LU vs LDL^T",
        "n": n,
        "blas_threads": 1,
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "Across all 3 SPD condition-number regimes (N=320), Cholesky beats Pivoted LU by >=1.35x median speedup.",
            "H2": "On ill-conditioned SPD (kappa=1e11), Cholesky maintains relative residual <1e-12 on 12/12 seeds without breakdown.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "min_lu_over_chol_speedup": min(summary[r[0]]["lu_over_chol_speedup"] for r in regimes),
        },
        "verdict": verdict,
        "summary": summary,
        "raw_ms": raw_ms,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    names = [r[0] for r in regimes]
    xlabels = ["Well-Cond\n(kappa = 1e2)", "Moderate\n(kappa = 1e6)", "Ill-Cond\n(kappa = 1e11)"]
    x = [0, 1, 2]
    w = 0.25

    ax = axes[0]
    b1 = ax.bar([i - w for i in x], [summary[k]["chol_median_ms"] for k in names], w, label="Cholesky (LL^T)", color="#10b981")
    b2 = ax.bar(x, [summary[k]["lu_median_ms"] for k in names], w, label="Pivoted LU", color="#6366f1")
    b3 = ax.bar([i + w for i in x], [summary[k]["ldl_median_ms"] for k in names], w, label="Bunch-Kaufman LDL^T", color="#f59e0b")
    ax.set_ylabel("Median Solve Time (ms, 1-thread BLAS)")
    ax.set_title("Dense SPD Solve Time across 12 Seeds (N=320)")
    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.5)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7.5, xytext=(0, 3), textcoords="offset points")

    ax2 = axes[1]
    r1 = ax2.bar([i - w for i in x], [summary[k]["chol_median_rel_res"] for k in names], w, label="Cholesky (LL^T)", color="#10b981")
    r2 = ax2.bar(x, [summary[k]["lu_median_rel_res"] for k in names], w, label="Pivoted LU", color="#6366f1")
    r3 = ax2.bar([i + w for i in x], [summary[k]["ldl_median_rel_res"] for k in names], w, label="Bunch-Kaufman LDL^T", color="#f59e0b")
    ax2.set_yscale("log")
    ax2.set_ylabel("Median Relative Residual ||Ax-b||/(||A|| ||x||)")
    ax2.set_title("Backward Numerical Stability across Condition Numbers")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=9.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bars in (r1, r2, r3):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.1e}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Dense SPD Solvers Lab (V3) — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
