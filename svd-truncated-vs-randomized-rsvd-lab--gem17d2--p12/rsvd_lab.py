#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): Low-Rank Matrix Approximation —
Exact Truncated SVD vs Randomized SVD (q=0) vs Randomized SVD (q=2 power iterations) vs Uniform Column Sampling.

Preregistered Hypotheses:
- H1 (Fast-Decay Spectrum 300×200, rank k=12, oversampling p=8, 12 seeds):
  rSVD (q=2) achieves <= 1.0% excess relative Frobenius error over Exact Truncated SVD
  AND achieves >= 2.0× wall-clock speedup over Exact SVD.
- H2 (Slow-Decay Spectrum σ_i = i^-0.5, 300×200, k=12):
  rSVD (q=0) suffers >= 5.0% excess relative Frobenius error over Exact SVD,
  while rSVD (q=2) cuts that excess error by >= 50%.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def exact_truncated_svd(A: np.ndarray, k: int) -> np.ndarray:
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    return (U[:, :k] * s[:k]) @ Vt[:k, :]


def randomized_svd(A: np.ndarray, k: int, p: int, q: int, rng: np.random.Generator) -> np.ndarray:
    n = A.shape[1]
    Omega = rng.standard_normal((n, k + p))
    Y = A @ Omega
    Q, _ = np.linalg.qr(Y, mode="reduced")
    for _ in range(q):
        Z, _ = np.linalg.qr(A.T @ Q, mode="reduced")
        Q, _ = np.linalg.qr(A @ Z, mode="reduced")
    B = Q.T @ A
    Ub, sb, Vtb = np.linalg.svd(B, full_matrices=False)
    return (Q @ (Ub[:, :k] * sb[:k])) @ Vtb[:k, :]


def uniform_col_approx(A: np.ndarray, k: int, p: int, rng: np.random.Generator) -> np.ndarray:
    idx = rng.choice(A.shape[1], size=k + p, replace=False)
    Q, _ = np.linalg.qr(A[:, idx], mode="reduced")
    B = Q.T @ A
    Ub, sb, Vtb = np.linalg.svd(B, full_matrices=False)
    return (Q @ (Ub[:, :k] * sb[:k])) @ Vtb[:k, :]


def make_matrix(m: int, n: int, spectrum: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    U, _ = np.linalg.qr(rng.standard_normal((m, n)), mode="reduced")
    V, _ = np.linalg.qr(rng.standard_normal((n, n)), mode="reduced")
    return (U * spectrum) @ V.T


def run_experiment(n_seeds: int = 12) -> dict:
    m, n, k, p = 300, 200, 12, 8
    idx = np.arange(1, n + 1, dtype=np.float64)
    specs = {
        "fast_decay": 10.0 ** (-0.15 * (idx - 1.0)),
        "slow_decay": idx ** (-0.5),
    }
    methods = ["Exact_SVD", "rSVD_q2", "rSVD_q0", "ColSample"]
    err_rec = {r: {meth: [] for meth in methods} for r in specs}
    ms_rec = {r: {meth: [] for meth in methods} for r in specs}

    for seed in range(n_seeds):
        rng = np.random.default_rng(171200 + seed)
        for rname, spec in specs.items():
            A = make_matrix(m, n, spec, rng)
            normA = float(np.linalg.norm(A, "fro"))

            t0 = time.perf_counter()
            A_ex = exact_truncated_svd(A, k)
            ms_rec[rname]["Exact_SVD"].append((time.perf_counter() - t0) * 1000.0)
            err_rec[rname]["Exact_SVD"].append(float(np.linalg.norm(A - A_ex, "fro")) / normA)

            t0 = time.perf_counter()
            A_q2 = randomized_svd(A, k, p, 2, rng)
            ms_rec[rname]["rSVD_q2"].append((time.perf_counter() - t0) * 1000.0)
            err_rec[rname]["rSVD_q2"].append(float(np.linalg.norm(A - A_q2, "fro")) / normA)

            t0 = time.perf_counter()
            A_q0 = randomized_svd(A, k, p, 0, rng)
            ms_rec[rname]["rSVD_q0"].append((time.perf_counter() - t0) * 1000.0)
            err_rec[rname]["rSVD_q0"].append(float(np.linalg.norm(A - A_q0, "fro")) / normA)

            t0 = time.perf_counter()
            A_cs = uniform_col_approx(A, k, p, rng)
            ms_rec[rname]["ColSample"].append((time.perf_counter() - t0) * 1000.0)
            err_rec[rname]["ColSample"].append(float(np.linalg.norm(A - A_cs, "fro")) / normA)

    summary: dict = {"config": {"n_seeds": n_seeds, "m": m, "n": n, "k": k, "p": p}, "regimes": {}}
    for rname in specs:
        summary["regimes"][rname] = {
            meth: {
                "mean_rel_frob_err": round(float(np.mean(err_rec[rname][meth])), 6),
                "mean_ms": round(float(np.mean(ms_rec[rname][meth])), 3),
            }
            for meth in methods
        }
    fd = summary["regimes"]["fast_decay"]
    sd = summary["regimes"]["slow_decay"]
    ex_fast = fd["Exact_SVD"]["mean_rel_frob_err"]
    q2_fast_excess_pct = ((fd["rSVD_q2"]["mean_rel_frob_err"] - ex_fast) / ex_fast) * 100.0
    ex_slow = sd["Exact_SVD"]["mean_rel_frob_err"]
    q0_slow_excess_pct = ((sd["rSVD_q0"]["mean_rel_frob_err"] - ex_slow) / ex_slow) * 100.0
    q2_slow_excess_pct = ((sd["rSVD_q2"]["mean_rel_frob_err"] - ex_slow) / ex_slow) * 100.0
    summary["derived"] = {
        "h1_fast_rsvd_q2_excess_err_pct": round(q2_fast_excess_pct, 4),
        "h1_fast_rsvd_q2_speedup_x": round(fd["Exact_SVD"]["mean_ms"] / max(1e-6, fd["rSVD_q2"]["mean_ms"]), 2),
        "h2_slow_rsvd_q0_excess_err_pct": round(q0_slow_excess_pct, 2),
        "h2_slow_rsvd_q2_excess_err_pct": round(q2_slow_excess_pct, 2),
        "h2_slow_q2_excess_reduction_pct": round((1.0 - q2_slow_excess_pct / max(1e-9, q0_slow_excess_pct)) * 100.0, 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [("Exact_SVD", "#2563eb", "Exact\nSVD"), ("rSVD_q2", "#16a34a", "rSVD\n(q=2)"), ("rSVD_q0", "#f59e0b", "rSVD\n(q=0)"), ("ColSample", "#dc2626", "Column\nSample")]
    y1 = [summary["regimes"]["slow_decay"][m]["mean_rel_frob_err"] for m, _, _ in methods]
    b1 = ax1.bar([l for _, _, l in methods], y1, color=[c for _, c, _ in methods])
    for b, v in zip(b1, y1):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.006, f"{v:.4f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax1.set_ylim(0, max(y1) * 1.18)
    ax1.set_ylabel("Relative Frobenius Error ||A − Â||_F / ||A||_F")
    ax1.set_title("Slow-Decay Spectrum (σᵢ = i⁻⁰·⁵, k = 12)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    y2 = [summary["regimes"]["fast_decay"][m]["mean_ms"] for m, _, _ in methods]
    b2 = ax2.bar([l for _, _, l in methods], y2, color=[c for _, c, _ in methods])
    for b, v in zip(b2, y2):
        ax2.text(b.get_x() + b.get_width() / 2, v + max(y2) * 0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.set_ylim(0, max(y2) * 1.2)
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_title("Wall-Clock Runtime (300×200 Matrix, k = 12, p = 8)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Low-Rank Approximation: Exact SVD vs Randomized SVD Power Iterations (12 Seeds)", fontsize=10.4, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(7)
    A = make_matrix(80, 50, 10.0 ** (-0.2 * np.arange(50)), rng)
    e_ex = np.linalg.norm(A - exact_truncated_svd(A, 8), "fro") / np.linalg.norm(A, "fro")
    e_q2 = np.linalg.norm(A - randomized_svd(A, 8, 6, 2, rng), "fro") / np.linalg.norm(A, "fro")
    assert e_q2 <= e_ex * 1.05, f"rSVD q=2 error {e_q2} too far from exact {e_ex}"
    print(f"rsvd_lab self-test: PASS (Exact={e_ex:.4e}, rSVD_q2={e_q2:.4e})")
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
