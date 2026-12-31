"""Multi-seed benchmark & 4-panel visualization for Sylvester AX+XB=C solvers."""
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

from .sylvester_solvers import SOLVERS, generate_stable_sylvester, relative_residual

SEEDS = [11, 22, 33, 44, 55]
SIZES = [8, 16, 24, 36, 48]
COND_SCALES = [1.0, 10.0, 100.0]


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup
    A0, B0, C0, _ = generate_stable_sylvester(10, 1.0, 0)
    for _, fn in SOLVERS:
        fn(A0, B0, C0)

    records = []
    for cond in COND_SCALES:
        for n in SIZES:
            for seed in SEEDS:
                A, B, C, X_true = generate_stable_sylvester(n, cond, seed)
                for name, fn in SOLVERS:
                    # Kronecker O(n^6) is capped at n <= 36 to keep wall time reasonable
                    if name == "Kronecker Direct" and n > 36:
                        continue
                    t0 = time.perf_counter()
                    X = fn(A, B, C)
                    ms = (time.perf_counter() - t0) * 1000.0
                    rel_res = relative_residual(A, B, C, X)
                    rel_err = float(np.linalg.norm(X - X_true, "fro") / (np.linalg.norm(X_true, "fro") + 1e-15))
                    records.append({
                        "cond_scale": cond,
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

    summary = {"seeds": SEEDS, "sizes": SIZES, "cond_scales": COND_SCALES, "records": records}
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Bartels-Stewart (Schur)": "#1b9e77",
        "Kronecker Direct": "#d95f02",
        "Smith Doubling": "#7570b3",
        "ADI (Cyclic Shifts)": "#e7298a",
    }
    markers = {
        "Bartels-Stewart (Schur)": "s",
        "Kronecker Direct": "o",
        "Smith Doubling": "^",
        "ADI (Cyclic Shifts)": "D",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=160)
    fig.suptitle(
        "Continuous Sylvester Equation AX + XB = C Solver Benchmark (5 Seeds)",
        fontsize=14, fontweight="bold", y=0.98
    )

    # Panel 1: Wall time vs matrix dimension n (cond_scale=1.0)
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        ns, means, stds = [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["cond_scale"] == 1.0 and r["solver"] == name and r["n"] == n]
            if vals:
                ns.append(n)
                means.append(statistics.mean(vals))
                stds.append(statistics.stdev(vals) if len(vals) > 1 else 0.0)
        ax.errorbar(ns, means, yerr=stds, label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_title("A. Runtime Scaling vs Matrix Size N (Well-Conditioned)")
    ax.set_xlabel("Matrix Dimension N")
    ax.set_ylabel("Wall Time (ms, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 2: Relative residual vs condition scale at n=36
    ax = axes[0, 1]
    for name, _ in SOLVERS:
        means = [
            statistics.mean([max(r["rel_residual"], 1e-17) for r in records if r["cond_scale"] == c and r["solver"] == name and r["n"] == 36])
            for c in COND_SCALES
        ]
        ax.plot(COND_SCALES, means, label=name, color=colors[name], marker=markers[name], linewidth=2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("B. Backward Residual vs Spectral Spread (N = 36)")
    ax.set_xlabel("Spectral Condition Scale")
    ax.set_ylabel("Relative Residual ||AX+XB-C|| (log)")
    ax.legend(loc="lower right", fontsize=8.5, frameon=True)

    # Panel 3: Forward error ||X - X_true|| / ||X_true|| at n=36 across condition scales
    ax = axes[1, 0]
    x = np.arange(len(COND_SCALES))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        vals = [
            statistics.mean([max(r["rel_error"], 1e-17) for r in records if r["cond_scale"] == c and r["solver"] == name and r["n"] == 36])
            for c in COND_SCALES
        ]
        ax.bar(x + (idx - 1.5) * w, vals, w, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"Scale {int(c)}x" for c in COND_SCALES])
    ax.set_title("C. Forward Solution Error at N = 36")
    ax.set_ylabel("Relative Error ||X - X*||_F / ||X*||_F")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 4: Accuracy vs Runtime Pareto frontier at N=36, cond=10.0
    ax = axes[1, 1]
    for name, _ in SOLVERS:
        ts = [r["time_ms"] for r in records if r["cond_scale"] == 10.0 and r["solver"] == name and r["n"] == 36]
        es = [max(r["rel_error"], 1e-17) for r in records if r["cond_scale"] == 10.0 and r["solver"] == name and r["n"] == 36]
        ax.scatter(ts, es, label=name, color=colors[name], marker=markers[name], s=60, alpha=0.85)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("D. Runtime-Accuracy Pareto Frontier (N = 36, Scale 10x)")
    ax.set_xlabel("Wall Time (ms, log scale)")
    ax.set_ylabel("Relative Forward Error (log scale)")
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)

    fig.tight_layout(rect=[0, 0.01, 1, 0.95])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P02 Sylvester benchmark complete.")
