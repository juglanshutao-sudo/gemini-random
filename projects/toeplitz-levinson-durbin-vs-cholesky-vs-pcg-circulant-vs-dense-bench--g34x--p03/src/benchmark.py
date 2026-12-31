"""Multi-seed benchmark & 4-panel visualization for SPD Toeplitz solvers."""
from __future__ import annotations
import csv
import json
import os
import statistics
import time
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .toeplitz_solvers import SOLVERS, generate_spd_toeplitz, toeplitz_matvec_fft

SEEDS = [17, 29, 41, 53, 67]
SIZES = [128, 256, 512, 1024, 2048]
RHOS = [0.6, 0.85, 0.96]


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup
    cw, bw, _ = generate_spd_toeplitz(64, "kac_murdock", 0.8, 1)
    for _, fn in SOLVERS:
        fn(cw, bw)

    records = []
    for rho in RHOS:
        for n in SIZES:
            for seed in SEEDS:
                c, b, x_true = generate_spd_toeplitz(n, "kac_murdock", rho, seed)
                b_norm = float(np.linalg.norm(b)) + 1e-15
                x_norm = float(np.linalg.norm(x_true)) + 1e-15
                for name, fn in SOLVERS:
                    t0 = time.perf_counter()
                    x = fn(c, b)
                    ms = (time.perf_counter() - t0) * 1000.0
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

    csv_path = os.path.join(out_dir, "data", "benchmark_raw.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    summary = {"seeds": SEEDS, "sizes": SIZES, "rhos": RHOS, "records": records}
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Levinson-Durbin O(n^2)": "#1b9e77",
        "Strang-Circulant PCG": "#7570b3",
        "Dense Cholesky": "#e7298a",
        "Dense LU": "#d95f02",
    }
    markers = {
        "Levinson-Durbin O(n^2)": "s",
        "Strang-Circulant PCG": "^",
        "Dense Cholesky": "D",
        "Dense LU": "o",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=160)
    fig.suptitle(
        "SPD Toeplitz Linear System T x = b Solver Benchmark (Kac-Murdock-Szego, 5 Seeds)",
        fontsize=14, fontweight="bold", y=0.98
    )

    # Panel 1: Runtime scaling vs N at rho=0.85
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        means = [statistics.mean([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == name and r["n"] == n]) for n in SIZES]
        stds = [statistics.stdev([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == name and r["n"] == n]) for n in SIZES]
        ax.errorbar(SIZES, means, yerr=stds, label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_title("A. Runtime Scaling vs Dimension N (rho = 0.85)")
    ax.set_xlabel("System Dimension N (log2 scale)")
    ax.set_ylabel("Wall Time (ms, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 2: Runtime at N=2048 across correlation rho
    ax = axes[0, 1]
    x = np.arange(len(RHOS))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        vals = [statistics.mean([r["time_ms"] for r in records if r["rho"] == rho and r["solver"] == name and r["n"] == max(SIZES)]) for rho in RHOS]
        ax.bar(x + (idx - 1.5) * w, vals, w, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"rho = {r}" for r in RHOS])
    ax.set_title(f"B. Conditioning Sensitivity at N = {max(SIZES):,}")
    ax.set_ylabel("Wall Time (ms, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 3: Relative residual at N=2048 across rho
    ax = axes[1, 0]
    for idx, (name, _) in enumerate(SOLVERS):
        vals = [statistics.mean([max(r["rel_residual"], 1e-17) for r in records if r["rho"] == rho and r["solver"] == name and r["n"] == max(SIZES)]) for rho in RHOS]
        ax.bar(x + (idx - 1.5) * w, vals, w, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"rho = {r}" for r in RHOS])
    ax.set_title(f"C. Relative Residual ||Tx - b|| / ||b|| at N = {max(SIZES):,}")
    ax.set_ylabel("Relative Residual (log scale)")
    ax.legend(loc="lower right", fontsize=8.5, frameon=True)

    # Panel 4: Speedup over Dense LU vs N (rho=0.85)
    ax = axes[1, 1]
    lu_means = [statistics.mean([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == "Dense LU" and r["n"] == n]) for n in SIZES]
    for name, _ in SOLVERS:
        if name == "Dense LU":
            continue
        means = [statistics.mean([r["time_ms"] for r in records if r["rho"] == 0.85 and r["solver"] == name and r["n"] == n]) for n in SIZES]
        speedups = [lu / m for lu, m in zip(lu_means, means)]
        ax.plot(SIZES, speedups, label=f"{name} vs LU", color=colors[name], marker=markers[name], linewidth=2)
    ax.axhline(1.0, color="#555555", linestyle="--", linewidth=1)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_title("D. Speedup Over Dense LU (rho = 0.85)")
    ax.set_xlabel("System Dimension N (log2 scale)")
    ax.set_ylabel("Speedup Factor (x, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    fig.tight_layout(rect=[0, 0.01, 1, 0.95])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P03 Toeplitz benchmark complete.")
