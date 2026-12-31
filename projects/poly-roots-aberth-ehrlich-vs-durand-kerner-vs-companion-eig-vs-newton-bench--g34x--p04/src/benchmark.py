"""Multi-seed benchmark & 4-panel visualization for polynomial root finders (V2: GC-isolated, median+IQR, shared legend)."""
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
import matplotlib.ticker as ticker
import numpy as np

from .poly_solvers import SOLVERS, generate_polynomial, hausdorff_root_error, max_poly_residual

SEEDS = [3, 13, 23, 37, 47]
DEGREES = [8, 14, 20, 28, 36]
FAMILIES = ["unit_circle", "chebyshev_like", "clustered"]
INNER_REPEATS = 5


def _robust_stats(vals: List[float]):
    arr = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(arr, [25, 50, 75])
    return float(med), float(med - q25), float(q75 - med)


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup across degrees
    for dw in (8, 28):
        cw, _ = generate_polynomial(dw, "unit_circle", 1)
        for _, fn in SOLVERS:
            fn(cw)

    records = []
    rng = random.Random(77)
    for fam in FAMILIES:
        for deg in DEGREES:
            for seed in SEEDS:
                coeffs, exact = generate_polynomial(deg, fam, seed)
                order = list(SOLVERS)
                rng.shuffle(order)
                for name, fn in order:
                    gc.collect()
                    gc.disable()
                    try:
                        ts = []
                        roots = None
                        for _ in range(INNER_REPEATS):
                            t0 = time.perf_counter()
                            roots = fn(coeffs)
                            ts.append((time.perf_counter() - t0) * 1000.0)
                        ms = statistics.median(ts)
                    finally:
                        gc.enable()
                    herr = hausdorff_root_error(roots, exact)
                    pres = max_poly_residual(coeffs, roots)
                    records.append({
                        "family": fam,
                        "degree": deg,
                        "seed": seed,
                        "solver": name,
                        "time_ms": round(ms, 4),
                        "hausdorff_error": herr,
                        "poly_residual": pres,
                    })

    csv_path = os.path.join(out_dir, "data", "benchmark_raw.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    summary = {
        "env": {"python": platform.python_version(), "numpy": np.__version__, "inner_repeats": INNER_REPEATS},
        "seeds": SEEDS, "degrees": DEGREES, "families": FAMILIES, "records": records,
    }
    with open(os.path.join(out_dir, "data", "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    _plot_benchmark(records, os.path.join(out_dir, "assets", "benchmark.png"))
    return summary


def _plot_benchmark(records: List[Dict], out_png: str) -> None:
    colors = {
        "Aberth-Ehrlich (Cubic)": "#1b9e77",
        "Durand-Kerner (Quad)": "#7570b3",
        "Companion Matrix QR": "#d95f02",
        "Newton-Horner Deflation": "#e7298a",
    }
    markers = {
        "Aberth-Ehrlich (Cubic)": "s",
        "Durand-Kerner (Quad)": "^",
        "Companion Matrix QR": "o",
        "Newton-Horner Deflation": "D",
    }
    linestyles = {
        "Aberth-Ehrlich (Cubic)": "-",
        "Durand-Kerner (Quad)": "--",
        "Companion Matrix QR": ":",
        "Newton-Horner Deflation": "-.",
    }
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.8), dpi=160)
    fig.suptitle(
        "Polynomial Root-Finding Benchmark — Median ± IQR (5 Seeds × 5 Repeats)",
        fontsize=13.5, fontweight="bold", y=0.985
    )

    # Panel 1: Runtime vs Degree (unit_circle, median + IQR — guaranteed > 0 on log scale!)
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        meds, los, his = [], [], []
        for d in DEGREES:
            vals = [r["time_ms"] for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == d]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(DEGREES, meds, yerr=[los, his], label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_xticks(DEGREES)
    ax.set_title("A. Runtime Scaling vs Degree (Unit Circle)")
    ax.set_xlabel("Polynomial Degree d")
    ax.set_ylabel("Wall Time (ms, log)")

    # Panel 2: Hausdorff Root Error on Clustered Roots (distinct linestyles for overlapping curves)
    ax = axes[0, 1]
    for name, _ in SOLVERS:
        meds, los, his = [], [], []
        for d in DEGREES:
            vals = [max(r["hausdorff_error"], 1e-16) for r in records if r["family"] == "clustered" and r["solver"] == name and r["degree"] == d]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.errorbar(DEGREES, meds, yerr=[los, his], label=name, color=colors[name], marker=markers[name],
                    linestyle=linestyles[name], linewidth=2, capsize=3, alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(DEGREES)
    ax.set_title("B. Hausdorff Root Error on Clustered Pairs (Median ± IQR)")
    ax.set_xlabel("Polynomial Degree d")
    ax.set_ylabel("Hausdorff Distance (log)")

    # Panel 3: Normalized Polynomial Residual across families at d=28
    ax = axes[1, 0]
    x = np.arange(len(FAMILIES))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        meds, los, his = [], [], []
        for fam in FAMILIES:
            vals = [max(r["poly_residual"], 1e-17) for r in records if r["family"] == fam and r["solver"] == name and r["degree"] == 28]
            m, lo, hi = _robust_stats(vals)
            meds.append(m); los.append(lo); his.append(hi)
        ax.bar(x + (idx - 1.5) * w, meds, w, yerr=[los, his], capsize=2, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Unit Circle", "Chebyshev-Like", "Clustered Pairs"])
    ax.set_title("C. Backward Polynomial Residual at d = 28 (Median ± IQR)")
    ax.set_ylabel("Max |P(z)| / ||c||_1 (log)")

    # Panel 4: Speed-Accuracy scatter at d=28 (unit_circle)
    ax = axes[1, 1]
    for name, _ in SOLVERS:
        ts = [r["time_ms"] for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == 28]
        es = [max(r["hausdorff_error"], 1e-16) for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == 28]
        ax.scatter(ts, es, label=name, color=colors[name], marker=markers[name], s=60, alpha=0.85)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_formatter(ticker.FormatStrFormatter("%.2g"))
    ax.set_title("D. Speed-Accuracy Tradeoff at d = 28 (Unit Circle)")
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Hausdorff Root Error (log)")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.945), ncol=4, frameon=True, fontsize=9.5)
    fig.tight_layout(rect=[0, 0.01, 1, 0.90])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P04 V2 Polynomial root-finding benchmark complete.")
