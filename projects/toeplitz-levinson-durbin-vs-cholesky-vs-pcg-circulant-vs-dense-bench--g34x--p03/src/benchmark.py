"""Multi-seed benchmark & 4-panel visualization for SPD Toeplitz solvers (V2: per-size warmup, median+IQR, shared legend)."""
from __future__ import annotations
import csv
import gc
import json
import os
import platform
import random
import statistics
import time
from typing import Dict, List

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .toeplitz_solvers import SOLVERS, generate_spd_toeplitz, toeplitz_matvec_fft

SEEDS = [17, 29, 41, 53, 67]
SIZES = [128, 256, 512, 1024, 2048]
RHOS = [0.6, 0.85, 0.96]
INNER_REPEATS = 3


def _robust_stats(vals: List[float]):
    arr = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(arr, [25, 50, 75])
    return float(med), float(med - q25), float(q75 - med)


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Full per-size warmup to eliminate cold-start/BLAS JIT spikes
    for nw in SIZES:
        cw, bw, _ = generate_spd_toeplitz(nw, "kac_murdock", 0.85, 1)
        for _, fn in SOLVERS:
            fn(cw, bw)

    records = []
    rng = random.Random(99)
    # Interleave rhos & solvers so no rho suffers cold-start bias
    configs = [(rho, n, seed) for n in SIZES for rho in RHOS for seed in SEEDS]
    rng.shuffle(configs)
    for rho, n, seed in configs:
        c, b, x_true = generate_spd_toeplitz(n, "kac_murdock", rho, seed)
        b_norm = float(np.linalg.norm(b)) + 1e-15
        x_norm = float(np.linalg.norm(x_true)) + 1e-15
        order = list(SOLVERS)
        rng.shuffle(order)
        for name, fn in order:
            reps = 1 if (n >= 2048 and "Dense" in name) else INNER_REPEATS
            gc.collect()
            gc.disable()
            try:
                ts = []
                x = None
                for _ in range(reps):
                    t0 = time.perf_counter()
                    x = fn(c, b)
                    ts.append((time.perf_counter() - t0) * 1000.0)
                ms = statistics.median(ts)
            finally:
                gc.enable()
            rel_res = float(np.linalg.norm(toeplitz_matvec_fft(c, x) - b) / b_norm)
            rel_err = float(np.linalg.norm(x - x_true) / x_norm)
            records.append({
                "rho": rho,
                "n": n,
                "seed": seed,
                "solver": name,
                "time_ms": round(ms, 4),
                "rel_residual": rel_res,
                "rel_error": rel_err,
            })

    records.sort(key=lambda r: (r["rho"], r["n"], r["seed"], r["solver"]))
    csv_path = os.path.join(out_dir, "data", "benchmark_raw.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    summary = {
        "env": {"python": platform.python_version(), "numpy": np.__version__, "inner_repeats": INNER_REPEATS},
        "seeds": SEEDS, "sizes": SIZES, "rhos": RHOS, "records": records,
    }
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Levinson-Durbin": "#1b9e77",
        "Strang-Circulant PCG": "#7570b3",
        "Dense Cholesky": "#e7298a",
        "Dense LU": "#d95f02",
    }
    markers = {
        "Levinson-Durbin": "s",
        "Strang-Circulant PCG": "^",
        "Dense Cholesky": "D",
        "Dense LU": "o",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=160)
    fig.suptitle(
        r"SPD Toeplitz Linear System $Tx = b$ Benchmark — Median $\pm$ IQR (5 Seeds)",
        fontsize=13.5, fontweight="bold", y=0.985
    )

    # Panel 1: Runtime scaling vs N at rho=0.85
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        meds, los, his = [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == name and r["n"] == n]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(SIZES, meds, yerr=[los, his], label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_title(r"A. Runtime Scaling vs Dimension $N$ ($\rho = 0.85$)")
    ax.set_xlabel(r"System Dimension $N$ ($\log_2$ scale)")
    ax.set_ylabel("Wall Time (ms, log)")

    # Panel 2: Conditioning sensitivity at N=2048
    ax = axes[0, 1]
    x = np.arange(len(RHOS))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        meds, los, his = [], [], []
        for rho in RHOS:
            vals = [r["time_ms"] for r in records if r["rho"] == rho and r["solver"] == name and r["n"] == max(SIZES)]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.bar(x + (idx - 1.5) * w, meds, w, yerr=[los, his], capsize=2, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([rf"$\rho = {r}$" for r in RHOS])
    ax.set_title(f"B. Conditioning Sensitivity at N = {max(SIZES):,} (Median ± IQR)")
    ax.set_ylabel("Wall Time (ms, log)")

    # Panel 3: Relative residual at N=2048
    ax = axes[1, 0]
    for idx, (name, _) in enumerate(SOLVERS):
        meds, los, his = [], [], []
        for rho in RHOS:
            vals = [max(r["rel_residual"], 1e-17) for r in records if r["rho"] == rho and r["solver"] == name and r["n"] == max(SIZES)]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.bar(x + (idx - 1.5) * w, meds, w, yerr=[los, his], capsize=2, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([rf"$\rho = {r}$" for r in RHOS])
    ax.set_title(f"C. Relative Residual ||Tx - b|| / ||b|| at N = {max(SIZES):,}")
    ax.set_ylabel("Relative Residual (log)")

    # Panel 4: Median Speedup over Dense LU vs N (rho=0.85)
    ax = axes[1, 1]
    lu_meds = [statistics.median([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == "Dense LU" and r["n"] == n]) for n in SIZES]
    for name, _ in SOLVERS:
        if name == "Dense LU":
            continue
        meds = [statistics.median([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == name and r["n"] == n]) for n in SIZES]
        speedups = [lu / m for lu, m in zip(lu_meds, meds)]
        ax.plot(SIZES, speedups, label=name, color=colors[name], marker=markers[name], linewidth=2)
    ax.axhline(1.0, color="#555555", linestyle="--", linewidth=1)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_title(r"D. Median Speedup Over Dense LU ($\rho = 0.85$)")
    ax.set_xlabel(r"System Dimension $N$ ($\log_2$ scale)")
    ax.set_ylabel("Speedup Factor (×, log)")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    fig.tight_layout(rect=[0, 0.01, 1, 0.90])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P03 V2 Toeplitz benchmark complete.")
