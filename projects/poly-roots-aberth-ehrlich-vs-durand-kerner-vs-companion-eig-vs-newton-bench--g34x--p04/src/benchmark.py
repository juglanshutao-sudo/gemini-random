"""Multi-seed benchmark & 4-panel visualization for polynomial root-finding solvers."""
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

from .poly_solvers import SOLVERS, generate_polynomial, hausdorff_root_error, max_poly_residual

SEEDS = [3, 13, 23, 37, 47]
DEGREES = [8, 14, 20, 28, 36]
FAMILIES = ["unit_circle", "chebyshev_like", "clustered"]


def run_benchmark(out_dir: str) -> Dict:
    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    # Warmup
    cw, _ = generate_polynomial(8, "unit_circle", 1)
    for _, fn in SOLVERS:
        fn(cw)

    records = []
    for fam in FAMILIES:
        for deg in DEGREES:
            for seed in SEEDS:
                coeffs, exact = generate_polynomial(deg, fam, seed)
                for name, fn in SOLVERS:
                    t0 = time.perf_counter()
                    roots = fn(coeffs)
                    ms = (time.perf_counter() - t0) * 1000.0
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

    summary = {"seeds": SEEDS, "degrees": DEGREES, "families": FAMILIES, "records": records}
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
    plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.5), dpi=160)
    fig.suptitle(
        "Polynomial Root-Finding Benchmark — Aberth vs Durand-Kerner vs Companion QR vs Newton (5 Seeds)",
        fontsize=13.5, fontweight="bold", y=0.98
    )

    # Panel 1: Runtime vs Degree (unit_circle)
    ax = axes[0, 0]
    for name, _ in SOLVERS:
        means = [statistics.mean([r["time_ms"] for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == d]) for d in DEGREES]
        stds = [statistics.stdev([r["time_ms"] for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == d]) for d in DEGREES]
        ax.errorbar(DEGREES, means, yerr=stds, label=name, color=colors[name], marker=markers[name], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_title("A. Runtime Scaling vs Polynomial Degree (Unit Circle)")
    ax.set_xlabel("Polynomial Degree d")
    ax.set_ylabel("Wall Time (ms, log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 2: Hausdorff Root Error vs Degree (clustered roots)
    ax = axes[0, 1]
    for name, _ in SOLVERS:
        means = [statistics.mean([max(r["hausdorff_error"], 1e-16) for r in records if r["family"] == "clustered" and r["solver"] == name and r["degree"] == d]) for d in DEGREES]
        ax.plot(DEGREES, means, label=name, color=colors[name], marker=markers[name], linewidth=2)
    ax.set_yscale("log")
    ax.set_title("B. Hausdorff Root Error on Clustered Roots")
    ax.set_xlabel("Polynomial Degree d")
    ax.set_ylabel("Hausdorff Distance (log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 3: Max Polynomial Residual across families at degree=28
    ax = axes[1, 0]
    x = np.arange(len(FAMILIES))
    w = 0.19
    for idx, (name, _) in enumerate(SOLVERS):
        vals = [statistics.mean([max(r["poly_residual"], 1e-16) for r in records if r["family"] == fam and r["solver"] == name and r["degree"] == 28]) for fam in FAMILIES]
        ax.bar(x + (idx - 1.5) * w, vals, w, label=name, color=colors[name], alpha=0.9)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels(["Unit Circle", "Chebyshev-Like", "Clustered Pairs"])
    ax.set_title("C. Normalized Polynomial Residual at d = 28")
    ax.set_ylabel("Max |P(z)| / ||c||_1 (log scale)")
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Panel 4: Runtime vs Accuracy scatter at d=28 (unit_circle)
    ax = axes[1, 1]
    for name, _ in SOLVERS:
        ts = [r["time_ms"] for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == 28]
        es = [max(r["hausdorff_error"], 1e-16) for r in records if r["family"] == "unit_circle" and r["solver"] == name and r["degree"] == 28]
        ax.scatter(ts, es, label=name, color=colors[name], marker=markers[name], s=60, alpha=0.85)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("D. Speed-Accuracy Tradeoff at d = 28 (Unit Circle)")
    ax.set_xlabel("Wall Time (ms, log scale)")
    ax.set_ylabel("Hausdorff Root Error (log scale)")
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)

    fig.tight_layout(rect=[0, 0.01, 1, 0.95])
    fig.savefig(out_png)
    plt.close(fig)


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_benchmark(base)
    print("P04 Polynomial root-finding benchmark complete.")
