"""Multi-seed benchmark runner and 4-panel Matplotlib visualizer for P03."""
from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .polymul import mul_schoolbook, mul_karatsuba, mul_fft, mul_ntt, NTT_MOD

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
ASSETS_DIR = ROOT / "assets"
METHODS = [
    ("Schoolbook", mul_schoolbook, "#7f7f7f"),
    ("Karatsuba", mul_karatsuba, "#1f77b4"),
    ("FFT_float64", mul_fft, "#ff7f0e"),
    ("NTT_998244353", mul_ntt, "#2ca02c"),
]


def run_benchmark(seeds: int = 6) -> dict:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    degrees = [32, 64, 128, 256, 512, 1024]
    rows = []

    for deg in degrees:
        for seed in range(seeds):
            rng = np.random.default_rng(3000 + deg * 10 + seed)
            a = rng.integers(0, 500, size=deg).tolist()
            b = rng.integers(0, 500, size=deg).tolist()
            truth = mul_karatsuba(a, b)
            for m_name, fn, _ in METHODS:
                t0 = time.perf_counter()
                out = fn(a, b)
                dt = (time.perf_counter() - t0) * 1000.0
                max_err = max(abs(x - y) for x, y in zip(out, truth))
                rows.append({
                    "experiment": "scaling",
                    "degree": deg,
                    "coeff_max": 500,
                    "seed": seed,
                    "method": m_name,
                    "wall_time_ms": round(dt, 4),
                    "max_abs_err": int(max_err),
                })

    # Dynamic range precision stress test (n=256)
    coeff_ranges = [100, 1000, 10000, 100000, 1000000]
    precision_rows = []
    for cmax in coeff_ranges:
        for seed in range(seeds):
            rng = np.random.default_rng(4000 + cmax + seed)
            a = rng.integers(0, cmax, size=256).tolist()
            b = rng.integers(0, cmax, size=256).tolist()
            truth = mul_karatsuba(a, b)
            for m_name, fn, _ in METHODS:
                t0 = time.perf_counter()
                out = fn(a, b)
                dt = (time.perf_counter() - t0) * 1000.0
                if m_name == "NTT_998244353":
                    max_err = max(abs(x - (y % NTT_MOD)) for x, y in zip(out, truth))
                else:
                    max_err = max(abs(x - y) for x, y in zip(out, truth))
                precision_rows.append({
                    "experiment": "precision",
                    "degree": 256,
                    "coeff_max": cmax,
                    "seed": seed,
                    "method": m_name,
                    "wall_time_ms": round(dt, 4),
                    "max_abs_err": int(max_err),
                })

    all_rows = rows + precision_rows
    with open(RESULTS_DIR / "raw_trials.csv", "w", newline="") as f:
        w_csv = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w_csv.writeheader()
        w_csv.writerows(all_rows)

    summary = {"seeds": seeds, "scaling_ms": {}, "precision_max_err": {}}
    for deg in degrees:
        summary["scaling_ms"][str(deg)] = {}
        for m_name, _, _ in METHODS:
            sub = [r["wall_time_ms"] for r in rows if r["degree"] == deg and r["method"] == m_name]
            summary["scaling_ms"][str(deg)][m_name] = round(float(np.median(sub)), 4)

    for cmax in coeff_ranges:
        summary["precision_max_err"][str(cmax)] = {}
        for m_name, _, _ in METHODS:
            sub = [r["max_abs_err"] for r in precision_rows if r["coeff_max"] == cmax and r["method"] == m_name]
            summary["precision_max_err"][str(cmax)][m_name] = int(np.max(sub))

    with open(RESULTS_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    _plot(summary, degrees, coeff_ranges)
    return summary


def _plot(summary: dict, degrees: list[int], coeff_ranges: list[int]):
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.5), dpi=150)
    fig.suptitle("Polynomial Multiplication: Schoolbook vs Karatsuba vs FFT vs NTT (6 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Log-log scaling
    ax = axes[0, 0]
    for m_name, _, color in METHODS:
        ys = [summary["scaling_ms"][str(d)][m_name] for d in degrees]
        ax.loglog(degrees, ys, marker="o", label=m_name, color=color, linewidth=2.0)
    ax.set_xlabel("Polynomial Degree n")
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("A. Asymptotic Scaling (Log-Log)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)

    # Panel B: Speedup vs Schoolbook
    ax = axes[0, 1]
    for m_name, _, color in METHODS[1:]:
        ys = [summary["scaling_ms"][str(d)]["Schoolbook"] / max(summary["scaling_ms"][str(d)][m_name], 1e-6) for d in degrees]
        ax.plot(degrees, ys, marker="s", label=f"{m_name} vs Schoolbook", color=color, linewidth=2.0)
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Polynomial Degree n")
    ax.set_ylabel("Speedup Factor (x)")
    ax.set_title("B. Empirical Crossover & Speedup over Schoolbook")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)

    # Panel C: Max Integer Error vs Coefficient Dynamic Range
    ax = axes[1, 0]
    for m_name, _, color in METHODS:
        ys = [max(summary["precision_max_err"][str(c)][m_name], 0.1) for c in coeff_ranges]
        ax.loglog(coeff_ranges, ys, marker="D", label=m_name, color=color, linewidth=2.0)
    ax.set_xlabel("Max Input Coefficient Magnitude")
    ax.set_ylabel("Max Absolute Error (0.1 = Exact 0)")
    ax.set_title("C. Exactness vs Float64 FFT Rounding Drift (n=256)")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=8)

    # Panel D: Bar comparison at n=1024
    ax = axes[1, 1]
    names = [m[0] for m in METHODS]
    colors = [m[2] for m in METHODS]
    vals = [summary["scaling_ms"]["1024"][m] for m in names]
    bars = ax.bar(names, vals, color=colors, alpha=0.9)
    for b_bar, v in zip(bars, vals):
        ax.text(b_bar.get_x() + b_bar.get_width() / 2, v * 1.03, f"{v:.2f}ms", ha="center", va="bottom", fontsize=9)
    ax.set_ylabel("Median Wall Time (ms)")
    ax.set_title("D. Runtime Breakdown at n = 1024")
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
