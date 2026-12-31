"""Multi-seed benchmark & 4-panel visualization for Sylvester solvers (V2: GC-isolated, median+IQR, shared legend)."""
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

from .sylvester_solvers import SOLVERS, generate_stable_sylvester, relative_residual

SEEDS = [11, 22, 33, 44, 55]
SIZES = [8, 16, 24, 36, 48]
COND_SCALES = [1.0, 10.0, 100.0]
INNER_REPEATS = 3


def _robust_stats(vals: List[float]):
    arr = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(arr, [25, 50, 75])
    return float(med), float(med - q25), float(q75 - med)


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup across sizes
    for nw in (12, 36):
        A0, B0, C0, _ = generate_stable_sylvester(nw, 1.0, 0)
        for name, fn in SOLVERS:
            if name == "Kronecker Direct" and nw > 24:
                continue
            fn(A0, B0, C0)

    records = []
    rng = random.Random(42)
    for cond in COND_SCALES:
        for n in SIZES:
            for seed in SEEDS:
                A, B, C, X_true = generate_stable_sylvester(n, cond, seed)
                order = list(SOLVERS)
                rng.shuffle(order)
                for name, fn in order:
                    if name == "Kronecker Direct" and n > 36:
                        continue
                    reps = 1 if (name == "Kronecker Direct" and n >= 36) else INNER_REPEATS
                    gc.collect()
                    gc.disable()
                    try:
                        ts = []
                        X = None
                        for _ in range(reps):
                            t0 = time.perf_counter()
                            X = fn(A, B, C)
                            ts.append((time.perf_counter() - t0) * 1000.0)
                        ms = statistics.median(ts)
                    finally:
                        gc.enable()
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

    summary = {
        "env": {"python": platform.python_version(), "numpy": np.__version__, "inner_repeats": INNER_REPEATS},
        "seeds": SEEDS, "sizes": SIZES, "cond_scales": COND_SCALES, "records": records,
    }
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Bartels-Stewart (Schur)": "#1b9e77",
        "Kronecker Direct": "#d95f02",
        "Smith Doubling": "#7570b3",
        "ADI (Cached-LU Shifts)": "#e7298a",
    }
    markers = {
        "Bartels-Stewart (Schur)": "s",
        "Kronecker Direct": "o",
        "Smith Doubling": "^",
        "ADI (Cached-LU Shifts)": "D",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=160)
    fig.suptitle(
        "Continuous Sylvester Equation AX + XB = C Solver Benchmark — Median ± IQR (5 Seeds)",
        fontsize=13.5, fontweight="bold", y=0.985
    )

    # Panel 1: Wall time vs matrix dimension n (cond_scale=1.0)
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        ns, meds, los, his = [], [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["cond_scale"] == 1.0 and r["solver"] == name and r["n"] == n]
            if vals:
                m, lo, hi = _robust_stats(vals)
                ns.append(n); meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(ns, meds, yerr=[los, his], label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.annotate("Kronecker capped\nat N=36 (O(N^6))", xy=(36, 65), xytext=(23, 25),
                arrowprops=dict(arrowstyle="->", color="#d95f02"), fontsize=8.5, color="#b84a00")
    ax.set_title("A. Runtime Scaling vs Matrix Size N (Scale 1x)")
    ax.set_xlabel("Matrix Dimension N")
    ax.set_ylabel("Wall Time (ms, log)")

    # Panel 2: Backward residual vs spectral spread at N=36 (median + IQR)
    ax = axes[0, 1]
    for name, _ in SOLVERS:
        meds, los, his = [], [], []
        for c in COND_SCALES:
            vals = [max(r["rel_residual"], 1e-17) for r in records if r["cond_scale"] == c and r["solver"] == name and r["n"] == 36]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(COND_SCALES, meds, yerr=[los, his], label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(COND_SCALES)
    ax.set_xticklabels(["Scale 1x", "Scale 10x", "Scale 100x"])
    ax.set_title("B. Backward Residual vs Spectral Spread (N = 36)")
    ax.set_xlabel("Spectral Condition Scale")
    ax.set_ylabel("Relative Residual ||AX+XB-C|| (log)")

    # Panel 3: Forward solution error at N=36 (median + IQR)
    ax = axes[1, 0]
    x = np.arange(len(COND_SCALES))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        meds, los, his = [], [], []
        for c in COND_SCALES:
            vals = [max(r["rel_error"], 1e-17) for r in records if r["cond_scale"] == c and r["solver"] == name and r["n"] == 36]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.bar(x + (idx - 1.5) * w, meds, w, yerr=[los, his], capsize=2, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"Scale {int(c)}x" for c in COND_SCALES])
    ax.set_title("C. Forward Solution Error at N = 36 (Median ± IQR)")
    ax.set_ylabel("Relative Error ||X - X*||_F / ||X*||_F")

    # Panel 4: Pareto frontier at N=36, Scale 10x
    ax = axes[1, 1]
    for name, _ in SOLVERS:
        ts = [r["time_ms"] for r in records if r["cond_scale"] == 10.0 and r["solver"] == name and r["n"] == 36]
        es = [max(r["rel_error"], 1e-17) for r in records if r["cond_scale"] == 10.0 and r["solver"] == name and r["n"] == 36]
        ax.scatter(ts, es, label=name, color=colors[name], marker=markers[name], s=60, alpha=0.85)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("D. Runtime-Accuracy Pareto Frontier (N = 36, Scale 10x)")
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Relative Forward Error (log)")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    fig.tight_layout(rect=[0, 0.01, 1, 0.90])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P02 V2 Sylvester benchmark complete.")
