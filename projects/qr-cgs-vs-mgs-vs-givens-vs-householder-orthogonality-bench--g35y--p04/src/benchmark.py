"""Run P04 QR Factorization Orthogonality & Speed Benchmark."""
from __future__ import annotations
import csv
import gc
import json
import statistics
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.qr_solvers import SOLVERS

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [7, 13, 19, 29, 37]
SIZES = [16, 32, 48, 64]
COND_NUMS = [1e2, 1e6, 1e10]


def _make_cond_matrix(n: int, kappa: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    U, _ = np.linalg.qr(rng.standard_normal((n, n)))
    V, _ = np.linalg.qr(rng.standard_normal((n, n)))
    s = np.geomspace(1.0, 1.0 / kappa, n)
    return (U * s) @ V.T


def _time_fn(fn, A) -> float:
    fn(A)
    times = []
    for _ in range(3):
        gc.collect(); gc.disable()
        t0 = time.perf_counter()
        fn(A)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return statistics.median(times)


def run() -> None:
    records = []
    for kappa in COND_NUMS:
        for n in SIZES:
            if kappa != 1e6 and n != 48:
                continue
            for seed in SEEDS:
                A = _make_cond_matrix(n, kappa, seed)
                anorm = float(np.linalg.norm(A, "fro"))
                for name, fn in SOLVERS.items():
                    t_ms = _time_fn(fn, A)
                    Q, R = fn(A)
                    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(n), "fro"))
                    recon_err = float(np.linalg.norm(A - Q @ R, "fro") / max(anorm, 1e-15))
                    records.append({
                        "n": n,
                        "kappa": kappa,
                        "seed": seed,
                        "solver": name,
                        "time_ms": round(t_ms, 5),
                        "orth_err": orth_err,
                        "recon_err": recon_err,
                    })

    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"seeds": SEEDS, "sizes": SIZES, "cond_nums": COND_NUMS, "records": records}, indent=2),
        encoding="utf-8",
    )
    plot_results(records)


def _med_iqr(vals):
    arr = np.asarray(vals, dtype=np.float64)
    med = float(np.median(arr))
    q1, q3 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
    return med, max(0.0, med - q1), max(0.0, q3 - med)


def plot_results(records) -> None:
    colors = {
        "Classical GS (CGS)": "#D55E00",
        "Modified GS (MGS)": "#0072B2",
        "Givens Rotations": "#CC79A7",
        "Householder Reflect.": "#009E73",
    }
    markers = {
        "Classical GS (CGS)": "o",
        "Modified GS (MGS)": "^",
        "Givens Rotations": "D",
        "Householder Reflect.": "s",
    }
    solvers = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("QR Factorization Orthogonality & Runtime Benchmark — Median ± IQR (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Orthogonality Loss ||Q^T Q - I||_F vs Condition Number at N=48
    ax = axes[0, 0]
    for s in solvers:
        ys, lo, hi = [], [], []
        for k in COND_NUMS:
            sub = [max(r["orth_err"], 1e-17) for r in records if r["n"] == 48 and r["kappa"] == k and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(min(dlo, med * 0.9)); hi.append(dhi)
        ax.errorbar(COND_NUMS, ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linewidth=2, capsize=3, label=s)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title("A. Loss of Orthogonality ||QᵀQ − I||_F vs κ(A) (N = 48)")
    ax.set_xlabel("Condition Number κ(A) (log)"); ax.set_ylabel("||QᵀQ − I||_F (log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Wall-Time Scaling vs Matrix Dimension N at κ=1e6
    ax = axes[0, 1]
    for s in solvers:
        ys, lo, hi = [], [], []
        for n in SIZES:
            sub = [r["time_ms"] for r in records if r["kappa"] == 1e6 and r["n"] == n and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_title("B. Wall-Time Scaling vs Matrix Size N (κ = 10⁶)")
    ax.set_xlabel("Dimension N"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel C: Backward Reconstruction Residual ||A - QR|| / ||A|| at N=48
    ax = axes[1, 0]
    x_pos = np.arange(len(COND_NUMS))
    w = 0.19
    for idx, s in enumerate(solvers):
        ys, lo, hi = [], [], []
        for k in COND_NUMS:
            sub = [max(r["recon_err"], 1e-17) for r in records if r["n"] == 48 and r["kappa"] == k and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(min(dlo, med * 0.9)); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.5) * w, ys, w, yerr=[lo, hi], color=colors[s], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels(["κ = 10²", "κ = 10⁶", "κ = 10¹⁰"])
    ax.set_title("C. Backward Reconstruction Error ||A − QR||_F / ||A||_F (N = 48)")
    ax.set_ylabel("Relative Residual (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Runtime vs Orthogonality Pareto Frontier at N=48, κ=1e10
    ax = axes[1, 1]
    for s in solvers:
        sub = [r for r in records if r["n"] == 48 and r["kappa"] == 1e10 and r["solver"] == s]
        ax.scatter([r["time_ms"] for r in sub], [max(r["orth_err"], 1e-17) for r in sub],
                   color=colors[s], marker=markers[s], s=60, alpha=0.85)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title("D. Speed vs Orthogonality Pareto Frontier (N = 48, κ = 10¹⁰)")
    ax.set_xlabel("Wall Time (ms, log)"); ax.set_ylabel("||QᵀQ − I||_F (log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
