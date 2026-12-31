import csv, gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.spatial_interp import SOLVERS, make_terrain_field

COLORS = {
    "Ordinary Kriging": "#0072B2",
    "Thin-Plate Spline (TPS)": "#009E73",
    "IDW (p=2)": "#D55E00",
    "Delaunay Linear": "#CC79A7",
}
MARKERS = {
    "Ordinary Kriging": "o",
    "Thin-Plate Spline (TPS)": "^",
    "IDW (p=2)": "s",
    "Delaunay Linear": "D",
}
LINES = {
    "Ordinary Kriging": "-",
    "Thin-Plate Spline (TPS)": "-.",
    "IDW (p=2)": "--",
    "Delaunay Linear": ":",
}


def time_fn(fn, pts, vals, query, repeats=7):
    fn(pts, vals, query)
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            out = fn(pts, vals, query)
            times.append((time.perf_counter() - t0) * 1e3)
    finally:
        gc.enable()
    q25, q50, q75 = np.percentile(times, [25, 50, 75])
    return out, float(q50), float(q75 - q25)


def asym_q(vals):
    q25, q50, q75 = np.percentile(vals, [25, 50, 75])
    return float(q50), max(float(q50 - q25), 0.0), max(float(q75 - q50), 0.0)


def run_benchmark():
    seeds = [17, 29, 43, 61, 79]
    counts = [40, 80, 160, 320]
    records = []

    for m in counts:
        for seed in seeds:
            pts, vals, query, q_true = make_terrain_field(m, seed, grid_n=25)
            for name, fn in SOLVERS.items():
                pred, t_med, t_iqr = time_fn(fn, pts, vals, query)
                diff = pred - q_true
                rmse = float(np.sqrt(np.mean(diff ** 2)))
                max_err = float(np.max(np.abs(diff)))
                records.append({
                    "m": m, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "rmse": rmse, "max_err": max_err,
                })

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)
    with open(root / "data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "seeds": seeds, "counts": counts, "query_points": 625,
                "noise_std": 0.015, "kriging_nugget": 2.25e-4, "tps_reg": 2.25e-4,
            },
            "records": records,
        }, f, indent=2)
    with open(root / "data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_benchmark(records, counts, root / "assets/benchmark.png")
    print(f"P03 Spatial Interp V2 benchmark complete: {len(records)} records")


def plot_benchmark(records, counts, out_path):
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=160)
    axA, axB, axC, axD = axes.flat
    names = list(SOLVERS.keys())

    for name in names:
        ys, lo, hi = [], [], []
        for m in counts:
            med, dl, dh = asym_q([r["rmse"] for r in records if r["m"] == m and r["solver"] == name])
            ys.append(med); lo.append(dl); hi.append(dh)
        axA.errorbar(counts, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axA.set_xscale("log", base=2); axA.set_yscale("log")
    axA.set_xticks(counts); axA.set_xticklabels([str(c) for c in counts])
    axA.set_title("A. Terrain Reconstruction RMSE vs Sample Count M")
    axA.set_xlabel("Scattered Sample Count M"); axA.set_ylabel("Grid RMSE (log)")

    for name in names:
        ys, lo, hi = [], [], []
        for m in counts:
            med, dl, dh = asym_q([r["max_err"] for r in records if r["m"] == m and r["solver"] == name])
            ys.append(med); lo.append(dl); hi.append(dh)
        axB.errorbar(counts, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axB.set_xscale("log", base=2); axB.set_yscale("log")
    axB.set_xticks(counts); axB.set_xticklabels([str(c) for c in counts])
    axB.set_title("B. Worst-Case L∞ Error vs Sample Count M")
    axB.set_xlabel("Scattered Sample Count M"); axB.set_ylabel("Max Absolute Error (log)")

    for name in names:
        ys, lo, hi = [], [], []
        for m in counts:
            med, dl, dh = asym_q([r["time_ms"] for r in records if r["m"] == m and r["solver"] == name])
            ys.append(med); lo.append(dl); hi.append(dh)
        axC.errorbar(counts, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axC.set_xscale("log", base=2); axC.set_yscale("log")
    axC.set_xticks(counts); axC.set_xticklabels([str(c) for c in counts])
    axC.set_title("C. Fit + 625-Point Predict Wall Time")
    axC.set_xlabel("Scattered Sample Count M"); axC.set_ylabel("Wall Time (ms, log)")

    # Panel D: clean separation so Ordinary Kriging does not cross TPS cluster
    offsets = {
        "Ordinary Kriging": (-55, 22),
        "Thin-Plate Spline (TPS)": (-105, -20),
        "IDW (p=2)": (14, 10),
        "Delaunay Linear": (14, -14),
    }
    for name in names:
        sub = [r for r in records if r["m"] == 320 and r["solver"] == name]
        xs = [r["time_ms"] for r in sub]
        ys = [r["rmse"] for r in sub]
        axD.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], s=48, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[name]
        axD.annotate(
            name, (mx, my), xytext=(dx, dy), textcoords="offset points",
            color=COLORS[name], fontweight="bold", fontsize=8.5,
            arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8, alpha=0.7),
        )
    axD.set_xscale("log"); axD.set_yscale("log")
    axD.margins(x=0.25, y=0.35)
    axD.set_title("D. Speed vs Accuracy Pareto (M = 320 Samples)")
    axD.set_xlabel("Wall Time (ms, log)"); axD.set_ylabel("Grid RMSE (log)")

    handles, labels = axA.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("2D Scattered Spatial Interpolation Benchmark — Median [Q25, Q75] (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
