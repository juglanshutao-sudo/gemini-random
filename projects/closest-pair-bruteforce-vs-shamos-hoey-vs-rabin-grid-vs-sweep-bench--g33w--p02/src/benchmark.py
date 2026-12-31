"""Run multi-seed 2D Closest-Pair benchmark and plot 4-panel chart."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .solvers import brute_force_cp, shamos_hoey_dc, sweep_line_x, rabin_grid_cp, make_points

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["Uniform_Square", "Thin_Vertical_Strip", "Clustered_Gaussian", "Lattice_Jitter"]
METHODS = ["BruteForce", "ShamosHoey_DC", "SweepLine_X", "RabinGrid"]
COLORS = {"BruteForce": "#7f7f7f", "ShamosHoey_DC": "#1f77b4", "SweepLine_X": "#ff7f0e", "RabinGrid": "#2ca02c"}


def run_benchmark(n: int = 400, seeds: int = 8) -> dict:
    rows = []
    summary = {"n": n, "seeds": seeds, "regimes": {}, "scaling_ms": {}}
    for reg in REGIMES:
        summary["regimes"][reg] = {}
        by_m = {m: [] for m in METHODS}
        for s in range(seeds):
            pts = make_points(reg, n=n, seed=200 + s)
            res = {
                "BruteForce": brute_force_cp(pts),
                "ShamosHoey_DC": shamos_hoey_dc(pts),
                "SweepLine_X": sweep_line_x(pts),
                "RabinGrid": rabin_grid_cp(pts, seed=s),
            }
            ref = res["BruteForce"].dist
            for m, r in res.items():
                assert abs(r.dist - ref) < 1e-9, f"Mismatch in {m}: {r.dist} vs {ref}"
                by_m[m].append(r)
                rows.append({"regime": reg, "seed": s, "method": m, "dist_evals": r.dist_evals, "wall_ms": r.wall_ms})
        for m in METHODS:
            ev = [r.dist_evals for r in by_m[m]]
            wm = [r.wall_ms for r in by_m[m]]
            summary["regimes"][reg][m] = {
                "median_evals": int(np.median(ev)),
                "median_wall_ms": round(float(np.median(wm)), 3),
                "iqr_wall_ms": [round(float(np.percentile(wm, 25)), 3), round(float(np.percentile(wm, 75)), 3)],
            }
    sizes = [100, 200, 400, 800, 1200]
    for sz in sizes:
        summary["scaling_ms"][str(sz)] = {}
        for m in METHODS:
            wms = []
            for s in range(4):
                pts = make_points("Uniform_Square", n=sz, seed=500 + s)
                fn = {"BruteForce": brute_force_cp, "ShamosHoey_DC": shamos_hoey_dc, "SweepLine_X": sweep_line_x, "RabinGrid": lambda p: rabin_grid_cp(p, seed=s)}[m]
                wms.append(fn(pts).wall_ms)
            summary["scaling_ms"][str(sz)][m] = round(float(np.median(wms)), 3)

    (ROOT / "results").mkdir(parents=True, exist_ok=True)
    with (ROOT / "results/raw_trials.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (ROOT / "results/summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    plot_benchmark(summary)
    return summary


def plot_benchmark(summary: dict) -> None:
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    x = np.arange(len(REGIMES))
    w = 0.19

    # Panel A: Distance Evaluations (log)
    ax = axes[0, 0]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["median_evals"] for r in REGIMES]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("A. Pairwise Distance Evaluations (N=400, log, Lower Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Median Distance Evals")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Wall-Clock Time across Regimes (log)
    ax = axes[0, 1]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["median_wall_ms"] for r in REGIMES]
        lo = [max(0.0, v - summary["regimes"][r][m]["iqr_wall_ms"][0]) for v, r in zip(vals, REGIMES)]
        hi = [max(0.0, summary["regimes"][r][m]["iqr_wall_ms"][1] - v) for v, r in zip(vals, REGIMES)]
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=[lo, hi], capsize=2.5, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.set_title("B. Wall-Clock Runtime Across Geometries (N=400, Median +/- IQR)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Wall Time (ms)")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Scaling N=100..1200
    ax = axes[1, 0]
    sizes = [int(k) for k in summary["scaling_ms"].keys()]
    for m in METHODS:
        ys = [summary["scaling_ms"][str(sz)][m] for sz in sizes]
        slope = np.polyfit(np.log(sizes), np.log(ys), 1)[0]
        ax.plot(sizes, ys, marker="o", linewidth=2, color=COLORS[m], label=f"{m} (m={slope:.2f})")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(sizes)
    ax.set_xticklabels([str(s) for s in sizes])
    ax.xaxis.set_minor_formatter(plt.NullFormatter())
    ax.set_title("C. Uniform-Square Scaling & Empirical Slope (N=100..1200)")
    ax.set_xlabel("Point Count N")
    ax.set_ylabel("Median Wall Time (ms)")
    ax.legend(fontsize=8.5, loc="upper left")
    ax.grid(True, which="both", alpha=0.22)

    # Panel D: Speedup over BruteForce at N=1200
    ax = axes[1, 1]
    bf = summary["scaling_ms"]["1200"]["BruteForce"]
    fast_m = ["ShamosHoey_DC", "SweepLine_X", "RabinGrid"]
    sp = [bf / summary["scaling_ms"]["1200"][m] for m in fast_m]
    bars = ax.bar(fast_m, sp, color=[COLORS[m] for m in fast_m], alpha=0.9)
    for b, v in zip(bars, sp):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.03, f"{v:.1f}x", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, max(sp) * 1.18)
    ax.set_title("D. Speedup over BruteForce at N=1200 (Uniform Square)")
    ax.set_ylabel("Speedup Factor (x)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("2D Closest-Pair of Points: BruteForce vs Shamos-Hoey D&C vs X-Sweep vs Rabin Spatial Grid", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
