"""Batch 17 P01 V2 Benchmark: Symmetric & Non-Symmetric Eigensolvers (Single-Thread)."""
from __future__ import annotations

import gc
import json
import time
from pathlib import Path
import numpy as np
from scipy.linalg import eigh as scipy_eigh
from scipy.sparse.linalg import eigsh as scipy_eigsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from eigensolvers import (
    arnoldi_topk,
    lanczos_topk,
    make_nonsymmetric_regime,
    make_symmetric_regime,
    power_iteration_topk,
    qr_wilkinson_eigenvalues,
)

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def _timed(fn):
    gc.disable()
    t0 = time.perf_counter()
    res = fn()
    dt_ms = (time.perf_counter() - t0) * 1000.0
    gc.enable()
    return res, dt_ms


def run_benchmark() -> None:
    k_top = 5
    n_reg = 100
    m_krylov = 40
    max_iter_pow = 500
    seeds = list(range(10, 18))  # 8 seeds
    regimes = ["well_separated", "clustered_top", "geometric_stiff"]
    solvers = [
        "Power Iter (k=5)",
        "Wilkinson QR (Givens)",
        "Lanczos (Plain)",
        "Lanczos (Reorth)",
        "Arnoldi (Reorth)",
        "SciPy eigsh (ARPACK)",
        "SciPy eigh (Full)",
    ]

    # Warmup
    A_w, _ = make_symmetric_regime(40, "well_separated", 0)
    _ = scipy_eigh(A_w, eigvals_only=True)
    _ = qr_wilkinson_eigenvalues(A_w)
    _ = lanczos_topk(A_w, k=5, m_steps=25, reorth=True, seed=0)

    regime_stats = {}
    for reg in regimes:
        per_solver = {s: {"err": [], "ms": [], "resid": []} for s in solvers}
        for s_idx, seed in enumerate(seeds):
            A, true_eigs = make_symmetric_regime(n_reg, reg, seed)
            norm_a = float(np.linalg.norm(A, ord="fro"))

            (v_p, vec_p, _), t_p = _timed(lambda: power_iteration_topk(A, k=k_top, max_iter=max_iter_pow, seed=seed))
            (v_q, _), t_q = _timed(lambda: qr_wilkinson_eigenvalues(A))
            (v_lp, vec_lp, _), t_lp = _timed(lambda: lanczos_topk(A, k=k_top, m_steps=m_krylov, reorth=False, seed=seed))
            (v_lr, vec_lr, _), t_lr = _timed(lambda: lanczos_topk(A, k=k_top, m_steps=m_krylov, reorth=True, seed=seed))
            (v_ar, _), t_ar = _timed(lambda: arnoldi_topk(A, k=k_top, m_steps=m_krylov, seed=seed))
            v_es, t_es = _timed(lambda: np.sort(scipy_eigsh(A, k=k_top, which="LA", return_eigenvectors=False))[::-1])
            v_sp, t_sp = _timed(lambda: np.sort(scipy_eigh(A, eigvals_only=True))[::-1])

            def _max_resid(vals, vecs):
                if vecs is None:
                    return None
                rs = [float(np.linalg.norm(A @ vecs[:, i] - vals[i] * vecs[:, i])) / max(norm_a, 1e-30) for i in range(len(vals))]
                return max(rs)

            runs = [
                ("Power Iter (k=5)", v_p, t_p, _max_resid(v_p, vec_p)),
                ("Wilkinson QR (Givens)", v_q[:k_top], t_q, None),
                ("Lanczos (Plain)", v_lp, t_lp, _max_resid(v_lp, vec_lp)),
                ("Lanczos (Reorth)", v_lr, t_lr, _max_resid(v_lr, vec_lr)),
                ("Arnoldi (Reorth)", np.real(v_ar), t_ar, None),
                ("SciPy eigsh (ARPACK)", v_es, t_es, None),
                ("SciPy eigh (Full)", v_sp[:k_top], t_sp, None),
            ]
            for name, vals, dt, res in runs:
                rel_err = float(np.max(np.abs(vals - true_eigs[:k_top]) / np.maximum(np.abs(true_eigs[:k_top]), 1e-12)))
                per_solver[name]["err"].append(max(rel_err, 1e-16))
                per_solver[name]["ms"].append(dt)
                if res is not None:
                    per_solver[name]["resid"].append(res)

        regime_stats[reg] = {}
        for name in solvers:
            ea = np.array(per_solver[name]["err"])
            ta = np.array(per_solver[name]["ms"])
            ra = np.array(per_solver[name]["resid"]) if per_solver[name]["resid"] else None
            regime_stats[reg][name] = {
                "rel_err_median": float(np.median(ea)),
                "rel_err_p25": float(np.percentile(ea, 25)),
                "rel_err_p75": float(np.percentile(ea, 75)),
                "runtime_median_ms": float(np.median(ta)),
                "backward_resid_median": float(np.median(ra)) if ra is not None else None,
            }

    # Non-symmetric Arnoldi verification (8 seeds)
    nonsym_errs = []
    for seed in seeds:
        A_ns, true_ns = make_nonsymmetric_regime(n_reg, seed)
        v_ns, _ = arnoldi_topk(A_ns, k=k_top, m_steps=m_krylov, seed=seed)
        err_ns = float(np.max(np.abs(v_ns - true_ns[:k_top]) / np.maximum(np.abs(true_ns[:k_top]), 1e-12)))
        nonsym_errs.append(max(err_ns, 1e-16))

    # Panel B: Multi-seed (8 seeds) Lanczos Orthogonality Loss at matched n=100
    m_grid = [10, 15, 20, 25, 30, 40, 50, 60]
    orth_plain_med, orth_plain_p25, orth_plain_p75 = [], [], []
    orth_reorth_med, orth_reorth_p25, orth_reorth_p75 = [], [], []
    for m in m_grid:
        lp_vals, lr_vals = [], []
        for seed in seeds:
            A_o, _ = make_symmetric_regime(n_reg, "well_separated", seed)
            _, _, mp = lanczos_topk(A_o, k=5, m_steps=m, reorth=False, seed=seed)
            _, _, mr = lanczos_topk(A_o, k=5, m_steps=m, reorth=True, seed=seed)
            lp_vals.append(max(mp["orth_loss"], 1e-16))
            lr_vals.append(max(mr["orth_loss"], 1e-16))
        orth_plain_med.append(float(np.median(lp_vals)))
        orth_plain_p25.append(float(np.percentile(lp_vals, 25)))
        orth_plain_p75.append(float(np.percentile(lp_vals, 75)))
        orth_reorth_med.append(float(np.median(lr_vals)))
        orth_reorth_p25.append(float(np.percentile(lr_vals, 25)))
        orth_reorth_p75.append(float(np.percentile(lr_vals, 75)))

    # Panel C: Log-log runtime scaling with IDENTICAL budgets as Panel A across 4 seeds
    ns = [40, 80, 120, 160, 200]
    scaling = {s: [] for s in solvers}
    for n in ns:
        buf = {s: [] for s in solvers}
        for seed in seeds[:4]:
            A_s, _ = make_symmetric_regime(n, "well_separated", seed)
            _, t_p = _timed(lambda: power_iteration_topk(A_s, k=k_top, max_iter=max_iter_pow, seed=seed))
            _, t_q = _timed(lambda: qr_wilkinson_eigenvalues(A_s))
            _, t_lp = _timed(lambda: lanczos_topk(A_s, k=k_top, m_steps=m_krylov, reorth=False, seed=seed))
            _, t_lr = _timed(lambda: lanczos_topk(A_s, k=k_top, m_steps=m_krylov, reorth=True, seed=seed))
            _, t_ar = _timed(lambda: arnoldi_topk(A_s, k=k_top, m_steps=m_krylov, seed=seed))
            _, t_es = _timed(lambda: scipy_eigsh(A_s, k=k_top, which="LA", return_eigenvectors=False))
            _, t_sp = _timed(lambda: scipy_eigh(A_s, eigvals_only=True))
            for name, dt in [
                ("Power Iter (k=5)", t_p),
                ("Wilkinson QR (Givens)", t_q),
                ("Lanczos (Plain)", t_lp),
                ("Lanczos (Reorth)", t_lr),
                ("Arnoldi (Reorth)", t_ar),
                ("SciPy eigsh (ARPACK)", t_es),
                ("SciPy eigh (Full)", t_sp),
            ]:
                buf[name].append(dt)
        for s in solvers:
            scaling[s].append(float(np.median(buf[s])))

    slopes = {}
    log_n = np.log(np.array(ns, dtype=np.float64))
    for s in solvers:
        slope, _ = np.polyfit(log_n, np.log(np.array(scaling[s], dtype=np.float64)), 1)
        slopes[s] = round(float(slope), 2)

    metrics = {
        "n_reg": n_reg,
        "k_top": k_top,
        "seeds": len(seeds),
        "m_krylov": m_krylov,
        "max_iter_pow": max_iter_pow,
        "regimes": regime_stats,
        "nonsymmetric_arnoldi_rel_err_median": float(np.median(nonsym_errs)),
        "orth_sweep": {
            "m": m_grid,
            "plain_median": orth_plain_med,
            "plain_p25": orth_plain_p25,
            "plain_p75": orth_plain_p75,
            "reorth_median": orth_reorth_med,
            "reorth_p25": orth_reorth_p25,
            "reorth_p75": orth_reorth_p75,
        },
        "scaling_ns": ns,
        "scaling_ms": scaling,
        "scaling_loglog_slopes": slopes,
    }
    (RESULTS_DIR / "eigen_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # V2 Publication-Grade 3-Panel Chart (shared external legend, IQR bars, log-log scaling)
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.4), dpi=160)
    colors = {
        "Power Iter (k=5)": "#d97706",
        "Wilkinson QR (Givens)": "#2563eb",
        "Lanczos (Plain)": "#dc2626",
        "Lanczos (Reorth)": "#16a34a",
        "Arnoldi (Reorth)": "#7c3aed",
        "SciPy eigsh (ARPACK)": "#0891b2",
        "SciPy eigh (Full)": "#374151",
    }
    markers = {
        "Power Iter (k=5)": "s",
        "Wilkinson QR (Givens)": "D",
        "Lanczos (Plain)": "x",
        "Lanczos (Reorth)": "o",
        "Arnoldi (Reorth)": "P",
        "SciPy eigsh (ARPACK)": "v",
        "SciPy eigh (Full)": "^",
    }

    # Panel A: Grouped dot-and-whisker with IQR error bars, NO legend inside axes
    ax = axes[0]
    x = np.arange(len(regimes))
    reg_labels = ["Well-Separated", "Clustered Top", "Geometric Stiff\n(kappa=1e6)"]
    offsets = np.linspace(-0.30, 0.30, len(solvers))
    handles = []
    for idx, s in enumerate(solvers):
        meds = np.array([regime_stats[r][s]["rel_err_median"] for r in regimes])
        p25 = np.array([regime_stats[r][s]["rel_err_p25"] for r in regimes])
        p75 = np.array([regime_stats[r][s]["rel_err_p75"] for r in regimes])
        yerr = np.vstack([np.maximum(meds - p25, 0.0), np.maximum(p75 - meds, 0.0)])
        h = ax.errorbar(
            x + offsets[idx], meds, yerr=yerr, fmt=markers[s], color=colors[s],
            markersize=6.5, capsize=2.5, elinewidth=1.2, label=s
        )
        handles.append(h)
    for xv in (0.5, 1.5):
        ax.axvline(xv, color="#e5e7eb", linewidth=1.0, zorder=0)
    ax.set_yscale("log")
    ax.set_ylim(5e-17, 1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_labels, fontsize=9)
    ax.set_ylabel("Max Top-5 Relative Error (log, Median & IQR)")
    ax.set_title("A. Top-5 Accuracy Across Spectral Regimes")
    ax.grid(True, which="major", axis="y", alpha=0.25)

    # Panel B: Lanczos Orthogonality Loss (8 seeds) with eps_mach & sqrt(eps) reference lines
    ax = axes[1]
    ax.plot(m_grid, orth_plain_med, "-x", color="#dc2626", linewidth=2, label="Lanczos (Plain)")
    ax.fill_between(m_grid, orth_plain_p25, orth_plain_p75, color="#dc2626", alpha=0.15)
    ax.plot(m_grid, orth_reorth_med, "-o", color="#16a34a", linewidth=2, label="Lanczos (Full Reorth)")
    ax.fill_between(m_grid, orth_reorth_p25, orth_reorth_p75, color="#16a34a", alpha=0.15)
    ax.axhline(2.22e-16, color="#6b7280", linestyle=":", linewidth=1.1, label="eps_mach (2.2e-16)")
    ax.axhline(1.49e-8, color="#9ca3af", linestyle="--", linewidth=1.1, label="sqrt(eps) (1.5e-8)")
    ax.set_yscale("log")
    ax.set_ylim(5e-17, 10.0)
    ax.set_xlabel("Krylov Subspace Steps m (n=100, 8 seeds)")
    ax.set_ylabel("||Q^T Q - I||_F (log, Median & IQR)")
    ax.set_title("B. Lanczos Orthogonality Collapse vs Reorth")
    ax.grid(True, which="major", alpha=0.25)
    ax.legend(fontsize=7.5, loc="center right", framealpha=0.92)

    # Panel C: Log-log runtime scaling with fitted slopes
    ax = axes[2]
    for s in solvers:
        ax.loglog(
            ns, scaling[s], marker=markers[s], color=colors[s], linewidth=1.8,
            label=f"{s} (slope={slopes[s]:.2f})"
        )
    ax.set_xlabel("Matrix Dimension n (log)")
    ax.set_ylabel("Single-Thread Runtime (ms, log)")
    ax.set_title("C. Runtime Scaling (Matched Budgets, log-log)")
    ax.grid(True, which="both", alpha=0.22)
    ax.legend(fontsize=7.0, loc="upper left", framealpha=0.92)

    fig.suptitle(
        f"Batch 17 P01 V2 — Symmetric & Non-Symmetric Eigensolvers (n={n_reg}, k={k_top}, {len(seeds)} seeds; Arnoldi non-sym err={metrics['nonsymmetric_arnoldi_rel_err_median']:.1e})",
        fontsize=11.5, fontweight="bold", y=0.98
    )
    fig.legend(
        handles, solvers, loc="lower center", ncol=4, fontsize=8.2,
        frameon=True, bbox_to_anchor=(0.5, 0.01)
    )
    plt.tight_layout(rect=[0, 0.09, 1, 0.94])
    fig.savefig(RESULTS_DIR / "eigen_benchmark.png", dpi=160)
    plt.close(fig)
    print("P01 V2 benchmark complete.")


if __name__ == "__main__":
    run_benchmark()
