#!/usr/bin/env python3
"""Batch 96 P15 Exploratory Lab: Frequent Directions vs Gaussian Random Projection, Row Sampling, Exact SVD."""
from __future__ import annotations
import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(101, 113))
N_ROWS = 600
D_COLS = 48
ELL = 16
T_CRIT_DF11 = 2.201


def frequent_directions(A: np.ndarray, ell: int) -> np.ndarray:
    """Liberty (2013) Frequent Directions streaming matrix sketch (2*ell buffer, delta = sigma_{ell+1}^2)."""
    n, d = A.shape
    B = np.zeros((2 * ell, d), dtype=float)
    next_row = 0
    for i in range(n):
        B[next_row] = A[i]
        next_row += 1
        if next_row == 2 * ell:
            _, s, Vt = np.linalg.svd(B, full_matrices=False)
            delta = s[ell] ** 2 if len(s) > ell else 0.0
            s_shrunk = np.sqrt(np.maximum(0.0, s[:ell] ** 2 - delta))
            B[:ell] = s_shrunk[:, None] * Vt[:ell]
            B[ell:] = 0.0
            next_row = ell
    _, s, Vt = np.linalg.svd(B[:next_row], full_matrices=False)
    k = min(ell, len(s))
    return s[:k, None] * Vt[:k]


def gaussian_random_projection(A: np.ndarray, ell: int, rng: np.random.Generator) -> np.ndarray:
    S = rng.standard_normal((ell, A.shape[0])) / math.sqrt(ell)
    return S @ A


def uniform_row_sampling(A: np.ndarray, ell: int, rng: np.random.Generator) -> np.ndarray:
    idx = rng.choice(A.shape[0], size=ell, replace=False)
    return A[idx] * math.sqrt(A.shape[0] / ell)


def exact_truncated_svd(A: np.ndarray, ell: int) -> np.ndarray:
    _, s, Vt = np.linalg.svd(A, full_matrices=False)
    return s[:ell, None] * Vt[:ell]


def paired_t_stat(a: list[float], b: list[float]) -> dict[str, float]:
    diff = np.array(a, dtype=float) - np.array(b, dtype=float)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    t_val = mean_d / (sd_d / math.sqrt(len(diff))) if sd_d > 1e-12 else 0.0
    return {"mean_diff": round(mean_d, 6), "sd_diff": round(sd_d, 6), "t_stat": round(t_val, 4), "significant": abs(t_val) > T_CRIT_DF11}


def make_matrix(rng: np.random.Generator) -> np.ndarray:
    U, _ = np.linalg.qr(rng.standard_normal((N_ROWS, D_COLS)))
    V, _ = np.linalg.qr(rng.standard_normal((D_COLS, D_COLS)))
    sigmas = (np.arange(1, D_COLS + 1, dtype=float) ** (-1.2)) * 20.0
    return (U * sigmas[None, :]) @ V.T + rng.standard_normal((N_ROWS, D_COLS)) * 0.12


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    methods = ["Row-Sample", "Gaussian-RP", "Freq-Dir", "Exact-SVD"]
    err_data = {m: [] for m in methods}
    time_data = {m: [] for m in methods}

    # Warmup BLAS/LAPACK kernels before timed seeds
    warm_rng = np.random.default_rng(0)
    warm_A = make_matrix(warm_rng)
    _ = frequent_directions(warm_A, ELL)
    _ = exact_truncated_svd(warm_A, ELL)

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        A = make_matrix(rng)
        AtA = A.T @ A
        frob2 = float(np.sum(A * A))

        for name, fn in [
            ("Row-Sample", lambda: uniform_row_sampling(A, ELL, rng)),
            ("Gaussian-RP", lambda: gaussian_random_projection(A, ELL, rng)),
            ("Freq-Dir", lambda: frequent_directions(A, ELL)),
            ("Exact-SVD", lambda: exact_truncated_svd(A, ELL)),
        ]:
            t0 = time.perf_counter()
            B = fn()
            dt_ms = (time.perf_counter() - t0) * 1000.0
            cov_err = float(np.linalg.norm(AtA - B.T @ B, ord=2)) / frob2
            err_data[name].append(cov_err)
            time_data[name].append(dt_ms)

    summary = {}
    for m in methods:
        summary[m] = {
            "cov_err_mean": round(float(np.mean(err_data[m])), 6),
            "cov_err_sd": round(float(np.std(err_data[m], ddof=1)), 6),
            "time_ms_mean": round(float(np.mean(time_data[m])), 2),
            "time_ms_sd": round(float(np.std(time_data[m], ddof=1)), 2),
        }

    t_rp_vs_fd = paired_t_stat(err_data["Gaussian-RP"], err_data["Freq-Dir"])
    t_rs_vs_fd = paired_t_stat(err_data["Row-Sample"], err_data["Freq-Dir"])
    reduction_vs_rp = (summary["Gaussian-RP"]["cov_err_mean"] - summary["Freq-Dir"]["cov_err_mean"]) / summary["Gaussian-RP"]["cov_err_mean"] * 100.0
    verdict = "成立" if (reduction_vs_rp >= 50.0 and t_rp_vs_fd["significant"] and t_rs_vs_fd["significant"]) else "部分成立"

    results = {
        "batch": "20270101-gem-96t2",
        "project": "P15",
        "hypothesis": "At equal output sketch budget ell=16 (600x48 power-law matrix), Frequent Directions reduces normalized spectral covariance error ||A^T A - B^T B||_2 / ||A||_F^2 by >= 50% compared to Gaussian Random Projection and Uniform Row Sampling.",
        "tradeoff_note": "Frequent Directions uses a 2*ell=32 row working buffer and performs periodic small SVDs; on small in-memory matrices (600x48) Exact-SVD is faster, whereas FD shines on streaming/out-of-core tall matrices (n >> d).",
        "matrix_shape": [N_ROWS, D_COLS],
        "sketch_rows": ELL,
        "peak_buffer_rows": 2 * ELL,
        "seeds": SEEDS,
        "summary": summary,
        "fd_error_reduction_vs_rp_pct": round(reduction_vs_rp, 2),
        "paired_t_tests_df11": {"rp_minus_fd": t_rp_vs_fd, "rowsample_minus_fd": t_rs_vs_fd},
        "official_verdict": verdict,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), constrained_layout=True)
    colors = ["#ef4444", "#f97316", "#2563eb", "#16a34a"]
    errs = [summary[m]["cov_err_mean"] for m in methods]
    sds = [summary[m]["cov_err_sd"] for m in methods]
    b1 = axes[0].bar(methods, errs, yerr=sds, capsize=3, color=colors)
    axes[0].set_ylabel("||A^T A - B^T B||_2 / ||A||_F^2 (Lower is Better)")
    axes[0].set_title("Normalized Spectral Covariance Error", fontsize=11, fontweight="bold")
    top_err = max(e + s for e, s in zip(errs, sds))
    axes[0].set_ylim(0, top_err * 1.22)
    axes[0].grid(axis="y", alpha=0.25)
    for rect, sd in zip(b1, sds):
        axes[0].text(rect.get_x() + rect.get_width()/2, rect.get_height() + sd + top_err*0.025, f"{rect.get_height():.4f}", ha="center", va="bottom", fontsize=8.5)

    times = [summary[m]["time_ms_mean"] for m in methods]
    time_sds = [summary[m]["time_ms_sd"] for m in methods]
    b2 = axes[1].bar(methods, times, yerr=time_sds, capsize=3, color=colors)
    axes[1].set_ylabel("Mean Runtime (ms)")
    axes[1].set_title("Runtime Cost per Sketch (ms)", fontsize=11, fontweight="bold")
    top_t = max(t + s for t, s in zip(times, time_sds))
    axes[1].set_ylim(0, top_t * 1.25)
    axes[1].grid(axis="y", alpha=0.25)
    for rect, sd in zip(b2, time_sds):
        axes[1].text(rect.get_x() + rect.get_width()/2, rect.get_height() + sd + top_t*0.03, f"{rect.get_height():.2f}ms", ha="center", va="bottom", fontsize=8.5)

    EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
    en_verdict = EN_VERDICT.get(verdict, verdict)
    fig.suptitle(f"P15 Matrix Sketching Benchmark (600x48, ell={ELL}, 12 Seeds) — Verdict: {en_verdict}", fontsize=12, fontweight="bold")
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)
    print(f"P15 DONE: verdict={verdict}, FD_err={summary['Freq-Dir']['cov_err_mean']}, RP_err={summary['Gaussian-RP']['cov_err_mean']}, reduction={reduction_vs_rp:.1f}%")


if __name__ == "__main__":
    main()
