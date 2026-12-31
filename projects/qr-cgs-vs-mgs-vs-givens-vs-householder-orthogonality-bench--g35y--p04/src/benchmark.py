"""Run P04 V2 QR Factorization Benchmark (mathtext, visible Givens, annotated Pareto, randomized order)."""
from __future__ import annotations
import csv
import gc
import json
import os
import platform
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


def _time_fn(fn, A):
    Q, R = fn(A)
    times = []
    for _ in range(3):
        gc.collect(); gc.disable()
        t0 = time.perf_counter()
        Q, R = fn(A)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return statistics.median(times), Q, R


def run() -> None:
    records = []
    rng_order = np.random.default_rng(2026)
    names = list(SOLVERS.keys())
    for kappa in COND_NUMS:
        for n in SIZES:
            if kappa != 1e6 and n != 48:
                continue
            for seed in SEEDS:
                A = _make_cond_matrix(n, kappa, seed)
                anorm = float(np.linalg.norm(A, "fro"))
                order = list(names)
                rng_order.shuffle(order)
                for name in order:
                    t_ms, Q, R = _time_fn(SOLVERS[name], A)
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

    meta = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.platform(),
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
    }
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"metadata": meta, "seeds": SEEDS, "sizes": SIZES, "cond_nums": COND_NUMS, "records": records}, indent=2),
        encoding="utf-8",
    )
    plot_results(records)


def _med_iqr(vals, floor: float = 1e-17):
    arr = np.asarray(vals, dtype=np.float64)
    med = max(float(np.median(arr)), floor)
    q1 = max(float(np.percentile(arr, 25)), floor)
    q3 = max(float(np.percentile(arr, 75)), floor)
    return med, max(0.0, med - q1), max(0.0, q3 - med)


def plot_results(records) -> None:
    colors = {
        "Classical GS (CGS)": "#D55E00",
        "Modified GS (MGS)": "#0072B2",
        "Givens Rotations": "#CC79A7",
        "Householder Reflect.": "#009E73",
    }
    markers = {"Classical GS (CGS)": "o", "Modified GS (MGS)": "^", "Givens Rotations": "D", "Householder Reflect.": "s"}
    solvers = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("QR Factorization Orthogonality & Runtime Benchmark — Per-Seed Median ± IQR (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Loss of Orthogonality with visible Givens (dashed + hollow diamond)
    ax = axes[0, 0]
    for s in solvers:
        ys, lo, hi = [], [], []
        for k in COND_NUMS:
            sub = [max(r["orth_err"], 1e-17) for r in records if r["n"] == 48 and r["kappa"] == k and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub, 1e-17)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ls = "--" if s == "Givens Rotations" else "-"
        mfc = "none" if s == "Givens Rotations" else colors[s]
        ms = 9 if s == "Givens Rotations" else 6
        zord = 5 if s == "Givens Rotations" else 3
        ax.errorbar(COND_NUMS, ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linestyle=ls,
                    markerfacecolor=mfc, markersize=ms, markeredgewidth=1.8, linewidth=2, capsize=3, zorder=zord, label=s)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title(r"A. Loss of Orthogonality $\|Q^\top Q - I\|_F$ vs $\kappa(A)$ ($N = 48$)")
    ax.set_xlabel(r"Condition Number $\kappa(A)$ (log)"); ax.set_ylabel(r"$\|Q^\top Q - I\|_F$ (log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Log-Log Wall-Time Scaling vs Matrix Size N
    ax = axes[0, 1]
    for s in solvers:
        ys, lo, hi = [], [], []
        for n in SIZES:
            sub = [r["time_ms"] for r in records if r["kappa"] == 1e6 and r["n"] == n and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub, 1e-4)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linewidth=2, capsize=3)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES); ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_title(r"B. Wall-Time Scaling vs Matrix Size $N$ ($\kappa = 10^6$)")
    ax.set_xlabel(r"Dimension $N$ (log)"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel C: Backward Reconstruction Residual in Contextual [1e-16, 1e-14] Range
    ax = axes[1, 0]
    x_pos = np.arange(len(COND_NUMS))
    for idx, s in enumerate(solvers):
        ys, lo, hi = [], [], []
        for k in COND_NUMS:
            sub = [max(r["recon_err"], 1e-17) for r in records if r["n"] == 48 and r["kappa"] == k and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub, 1e-17)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(x_pos + (idx - 1.5) * 0.12, ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linestyle="none", markersize=7, capsize=3)
    ax.axhline(2.22e-16, color="#444444", linestyle=":", linewidth=1.2)
    ax.text(0.02, 2.45e-16, r"IEEE-754 $\epsilon$ ($2.22\times 10^{-16}$)", fontsize=8.5, color="#444444")
    ax.set_yscale("log"); ax.set_ylim(1e-16, 1e-14)
    ax.set_xticks(x_pos); ax.set_xticklabels([r"$\kappa = 10^2$", r"$\kappa = 10^6$", r"$\kappa = 10^{10}$"])
    ax.set_title(r"C. Backward Residual $\|A - QR\|_F / \|A\|_F$ ($N = 48$)")
    ax.set_ylabel("Relative Residual (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Annotated Speed vs Orthogonality Pareto Frontier
    ax = axes[1, 1]
    short = {"Classical GS (CGS)": "CGS", "Modified GS (MGS)": "MGS", "Givens Rotations": "Givens", "Householder Reflect.": "Householder"}
    for s in solvers:
        sub = [r for r in records if r["n"] == 48 and r["kappa"] == 1e10 and r["solver"] == s]
        xs = [r["time_ms"] for r in sub]
        ys = [max(r["orth_err"], 1e-17) for r in sub]
        ax.scatter(xs, ys, color=colors[s], marker=markers[s], s=60, alpha=0.88)
        mx, my = statistics.median(xs), statistics.median(ys)
        dx = -58 if s == "Givens Rotations" else 8
        dy = -14 if s == "Classical GS (CGS)" else 8
        ax.annotate(short[s], (mx, my), textcoords="offset points", xytext=(dx, dy), fontsize=9, fontweight="bold", color=colors[s])
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_title(r"D. Speed vs Orthogonality Pareto Frontier ($N = 48, \kappa = 10^{10}$)")
    ax.set_xlabel("Wall Time (ms, log)"); ax.set_ylabel(r"$\|Q^\top Q - I\|_F$ (log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
