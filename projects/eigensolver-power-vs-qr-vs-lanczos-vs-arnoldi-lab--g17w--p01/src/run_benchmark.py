"""Benchmark for Symmetric Eigenvalue Solvers: Accuracy, Lanczos Orthogonality Loss & Runtime Scaling."""
from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
from scipy.linalg import eigh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from eigensolvers import (
    power_iteration_topk,
    qr_wilkinson_eigenvalues,
    lanczos_topk,
    generate_symmetric_spectrum,
)


def main():
    out_dir = Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["well_separated", "clustered_top", "geometric_stiff"]
    seeds = [11, 22, 33, 44, 55, 66]
    k_top = 5
    n_reg = 100

    metrics = {
        "metadata": {"n_reg": n_reg, "k_top": k_top, "seeds": seeds, "lanczos_steps": 40},
        "regimes": {},
        "orthogonality_sweep": {"Plain Lanczos": [], "Reorth Lanczos": []},
        "scaling_ms": {m: [] for m in ["Power Iter (k=5)", "Wilkinson QR (Full)", "Lanczos (Plain)", "Lanczos (Reorth)", "SciPy eigh (LAPACK)"]},
    }

    for reg in regimes:
        metrics["regimes"][reg] = {}
        for m in ["Power Iter (k=5)", "Wilkinson QR (Full)", "Lanczos (Plain)", "Lanczos (Reorth)", "SciPy eigh (LAPACK)"]:
            errs, ms_list = [], []
            for sd in seeds:
                A, true_eigs = generate_symmetric_spectrum(reg, n=n_reg, seed=sd)
                t0 = time.perf_counter()
                if m == "Power Iter (k=5)":
                    vals, _ = power_iteration_topk(A, k=k_top, max_iter=500, seed=sd)
                elif m == "Wilkinson QR (Full)":
                    vals = qr_wilkinson_eigenvalues(A)[:k_top]
                elif m == "Lanczos (Plain)":
                    vals, _, _ = lanczos_topk(A, m_steps=40, k=k_top, reorthogonalize=False, seed=sd)
                elif m == "Lanczos (Reorth)":
                    vals, _, _ = lanczos_topk(A, m_steps=40, k=k_top, reorthogonalize=True, seed=sd)
                else:
                    vals = eigh(A, eigvals_only=True)[::-1][:k_top]
                ms_list.append((time.perf_counter() - t0) * 1000.0)
                rel_err = float(np.max(np.abs(vals - true_eigs[:k_top])) / (abs(true_eigs[0]) + 1e-15))
                errs.append(max(1e-16, rel_err))
            metrics["regimes"][reg][m] = {
                "rel_err_median": float(f"{float(np.median(errs)):.6e}"),
                "rel_err_p25": float(f"{float(np.percentile(errs, 25)):.6e}"),
                "rel_err_p75": float(f"{float(np.percentile(errs, 75)):.6e}"),
                "runtime_median_ms": round(float(np.median(ms_list)), 4),
            }

    # Panel B: Lanczos Orthogonality Loss ||Q^T Q - I||_max vs Krylov dimension m on geometric_stiff (n=120)
    A_stiff, _ = generate_symmetric_spectrum("geometric_stiff", n=120, seed=101)
    m_grid = [5, 10, 15, 20, 30, 40, 50, 60]
    for m_step in m_grid:
        _, _, st_p = lanczos_topk(A_stiff, m_steps=m_step, k=5, reorthogonalize=False, seed=101)
        _, _, st_r = lanczos_topk(A_stiff, m_steps=m_step, k=5, reorthogonalize=True, seed=101)
        metrics["orthogonality_sweep"]["Plain Lanczos"].append({"m": m_step, "orth_loss": float(f"{max(1e-16, st_p['orth_loss']):.6e}")})
        metrics["orthogonality_sweep"]["Reorth Lanczos"].append({"m": m_step, "orth_loss": float(f"{max(1e-16, st_r['orth_loss']):.6e}")})

    # Panel C: Runtime Scaling vs Matrix Dimension n
    ns = [40, 80, 120, 160, 200]
    for n in ns:
        A_s, _ = generate_symmetric_spectrum("well_separated", n=n, seed=7)
        for m in metrics["scaling_ms"]:
            ts = []
            for r in range(5):
                t0 = time.perf_counter()
                if m == "Power Iter (k=5)":
                    power_iteration_topk(A_s, k=5, max_iter=200, seed=7 + r)
                elif m == "Wilkinson QR (Full)":
                    qr_wilkinson_eigenvalues(A_s)
                elif m == "Lanczos (Plain)":
                    lanczos_topk(A_s, m_steps=30, k=5, reorthogonalize=False, seed=7 + r)
                elif m == "Lanczos (Reorth)":
                    lanczos_topk(A_s, m_steps=30, k=5, reorthogonalize=True, seed=7 + r)
                else:
                    eigh(A_s, eigvals_only=True)
                ts.append((time.perf_counter() - t0) * 1000.0)
            metrics["scaling_ms"][m].append({
                "n": n, "median_ms": round(float(np.median(ts)), 4),
                "p25_ms": round(float(np.percentile(ts, 25)), 4),
                "p75_ms": round(float(np.percentile(ts, 75)), 4),
            })

    (out_dir / "eigen_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.size": 9.2, "axes.grid": True, "grid.alpha": 0.28})
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 5.0), dpi=160)
    colors = {
        "Power Iter (k=5)": "#dc2626",
        "Wilkinson QR (Full)": "#d97706",
        "Lanczos (Plain)": "#7c3aed",
        "Lanczos (Reorth)": "#059669",
        "SciPy eigh (LAPACK)": "#2563eb",
    }
    markers = {"Power Iter (k=5)": "o", "Wilkinson QR (Full)": "s", "Lanczos (Plain)": "v", "Lanczos (Reorth)": "^", "SciPy eigh (LAPACK)": "D"}

    # Panel A: Relative Top-5 Eigenvalue Error across Regimes
    ax = axes[0]
    reg_labels = ["Well-Separated", "Clustered Top", "Geometric Stiff\n(κ=1e6)"]
    xpos = np.arange(len(regimes))
    methods = list(colors.keys())
    for i, m in enumerate(methods):
        med = [metrics["regimes"][r][m]["rel_err_median"] for r in regimes]
        ax.plot(xpos + (i - 2) * 0.12, med, marker=markers[m], ls="none", ms=7.5, color=colors[m], label=m)
    ax.set_yscale("log")
    ax.set_ylim(1e-17, 1e1)
    ax.set_xticks(xpos)
    ax.set_xticklabels(reg_labels)
    ax.set_title("A. Top-5 Relative Eigenvalue Error (n=100, log)")
    ax.set_ylabel("max |λ̂−λ| / |λ₁| (log, Median)")
    ax.legend(fontsize=7.3, loc="lower left")

    # Panel B: Lanczos Orthogonality Loss vs Krylov Dim m
    ax = axes[1]
    for name, col, mk in [("Plain Lanczos", "#7c3aed", "v"), ("Reorth Lanczos", "#059669", "^")]:
        rows = metrics["orthogonality_sweep"][name]
        ax.plot([r["m"] for r in rows], [r["orth_loss"] for r in rows], marker=mk, color=col, lw=2.0, label=name)
    ax.set_yscale("log")
    ax.set_ylim(1e-17, 1e1)
    ax.set_title("B. Lanczos Loss of Orthogonality ||QᵀQ−I||∞ (κ=1e6)")
    ax.set_xlabel("Krylov Subspace Dimension m")
    ax.set_ylabel("Max Orthogonality Error (log)")
    ax.legend(fontsize=8.0, loc="center right")

    # Panel C: Runtime Scaling vs Matrix Dimension n
    ax = axes[2]
    for m in methods:
        rows = metrics["scaling_ms"][m]
        xs = [r["n"] for r in rows]
        med = [r["median_ms"] for r in rows]
        p25 = [r["p25_ms"] for r in rows]
        p75 = [r["p75_ms"] for r in rows]
        ax.plot(xs, med, marker=markers[m], color=colors[m], lw=1.9, label=m)
        ax.fill_between(xs, p25, p75, color=colors[m], alpha=0.14)
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_title("C. Single-Thread Runtime vs Dimension n (log, IQR)")
    ax.set_xlabel("Matrix Dimension n")
    ax.set_ylabel("Runtime (ms, log)")
    ax.legend(fontsize=7.2, loc="upper left")

    fig.suptitle("Symmetric Eigenvalue Solvers: Spectral Accuracy, Lanczos Orthogonality & Scaling", fontsize=12.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "eigen_benchmark.png")
    plt.close(fig)
    print("P01 benchmark complete.")


if __name__ == "__main__":
    main()
