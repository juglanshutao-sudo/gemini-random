"""Run multi-seed 1D Optimization benchmark and plot 4-panel chart."""
from __future__ import annotations
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .solvers import golden_section, fibonacci_search, brent_minimize, nelder_mead_1d, make_1d_problem

ROOT = Path(__file__).resolve().parents[1]
REGIMES = ["Smooth_Quadratic", "Flat_Quartic_x4", "Skewed_Exp", "Narrow_Valley_Cosh"]
METHODS = ["GoldenSection", "Fibonacci", "BrentParabolic", "NelderMead1D"]
COLORS = {"GoldenSection": "#7f7f7f", "Fibonacci": "#1f77b4", "BrentParabolic": "#2ca02c", "NelderMead1D": "#ff7f0e"}


def run_benchmark(seeds: int = 10) -> dict:
    rows = []
    summary = {"seeds": seeds, "regimes": {}, "tol_sweep": {}}
    for reg in REGIMES:
        summary["regimes"][reg] = {}
        by_m = {m: [] for m in METHODS}
        for s in range(seeds):
            f, a, b, x_star = make_1d_problem(reg, seed=300 + s)
            res = {
                "GoldenSection": golden_section(f, a, b, tol=1e-8),
                "Fibonacci": fibonacci_search(f, a, b, tol=1e-8),
                "BrentParabolic": brent_minimize(f, a, b, tol=1e-8),
                "NelderMead1D": nelder_mead_1d(f, a, b, tol=1e-8),
            }
            for m, r in res.items():
                err = abs(r.x_best - x_star)
                by_m[m].append((r.fevals, err, r.wall_ms))
                rows.append({"regime": reg, "seed": s, "method": m, "fevals": r.fevals, "x_err": err, "wall_ms": r.wall_ms})
        for m in METHODS:
            fe = [t[0] for t in by_m[m]]
            er = [t[1] for t in by_m[m]]
            wm = [t[2] for t in by_m[m]]
            summary["regimes"][reg][m] = {
                "median_fevals": round(float(np.median(fe)), 1),
                "iqr_fevals": [round(float(np.percentile(fe, 25)), 1), round(float(np.percentile(fe, 75)), 1)],
                "median_x_err": float(f"{np.median(er):.3e}"),
                "median_wall_ms": round(float(np.median(wm)), 4),
            }
    for tol in (1e-2, 1e-4, 1e-6, 1e-8, 1e-10):
        tkey = f"{tol:.0e}"
        summary["tol_sweep"][tkey] = {}
        for m, fn in [("GoldenSection", golden_section), ("Fibonacci", fibonacci_search), ("BrentParabolic", brent_minimize), ("NelderMead1D", nelder_mead_1d)]:
            fes = []
            for s in range(6):
                f, a, b, _ = make_1d_problem("Skewed_Exp", seed=400 + s)
                fes.append(fn(f, a, b, tol=tol).fevals)
            summary["tol_sweep"][tkey][m] = round(float(np.median(fes)), 1)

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

    # Panel A: Function Evaluations
    ax = axes[0, 0]
    for i, m in enumerate(METHODS):
        vals = [summary["regimes"][r][m]["median_fevals"] for r in REGIMES]
        lo = [max(0.0, v - summary["regimes"][r][m]["iqr_fevals"][0]) for v, r in zip(vals, REGIMES)]
        hi = [max(0.0, summary["regimes"][r][m]["iqr_fevals"][1] - v) for v, r in zip(vals, REGIMES)]
        ax.bar(x + (i - 1.5) * w, vals, w, yerr=[lo, hi], capsize=2.5, label=m, color=COLORS[m], alpha=0.9)
    ax.set_title("A. Function Evaluations to tol=1e-8 (Median +/- IQR, Lower Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Function Evaluations")
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Final |x - x*| Error (log)
    ax = axes[0, 1]
    for i, m in enumerate(METHODS):
        vals = [max(summary["regimes"][r][m]["median_x_err"], 1e-16) for r in REGIMES]
        ax.bar(x + (i - 1.5) * w, vals, w, label=m, color=COLORS[m], alpha=0.9)
    ax.set_yscale("log")
    ax.axhline(1e-8, color="black", linestyle="--", linewidth=0.9, alpha=0.7)
    ax.set_title("B. Final Solution Error |x_best - x*| (log, Lower Better)")
    ax.set_xticks(x)
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Median |x - x*|")
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Tolerance Sweep on Skewed_Exp
    ax = axes[1, 0]
    tkeys = list(summary["tol_sweep"].keys())
    tvals = [float(k) for k in tkeys]
    for m in METHODS:
        ys = [summary["tol_sweep"][k][m] for k in tkeys]
        ax.plot(tvals, ys, marker="o", linewidth=2, color=COLORS[m], label=m)
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_title("C. Function Evaluations vs Target Tolerance (Skewed_Exp)")
    ax.set_xlabel("Target Tolerance (tighter -> right)")
    ax.set_ylabel("Median Function Evals")
    ax.legend(fontsize=8.5)
    ax.grid(True, alpha=0.25)

    # Panel D: Brent Eval Reduction vs Golden Section
    ax = axes[1, 1]
    ratios = [summary["regimes"][r]["GoldenSection"]["median_fevals"] / summary["regimes"][r]["BrentParabolic"]["median_fevals"] for r in REGIMES]
    bars = ax.bar(REGIMES, ratios, color="#2ca02c", alpha=0.9)
    for b, v in zip(bars, ratios):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.03, f"{v:.2f}x", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax.set_ylim(0, max(ratios) * 1.2)
    ax.axhline(1.0, color="black", linestyle="--", linewidth=0.9)
    ax.set_title("D. Brent Parabolic Eval Reduction vs Golden-Section")
    ax.set_xticklabels(REGIMES, rotation=12, fontsize=9)
    ax.set_ylabel("Eval Reduction Factor (x)")
    ax.grid(axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("1D Derivative-Free Optimization: Golden-Section vs Fibonacci vs Brent Parabolic vs Nelder-Mead (10 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))
