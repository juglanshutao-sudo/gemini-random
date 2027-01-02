"""Single-threaded V2 benchmark for P03 2D Line Detectors."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from line_detectors import (
    make_line_scene, standard_hough, progressive_probabilistic_hough,
    gradient_hough, sequential_ransac, evaluate_lines,
)

METHODS = [
    ("Standard Hough", "#1f77b4", "o"),
    ("Probabilistic Hough", "#ff7f0e", "s"),
    ("Gradient Hough (PCA)", "#2ca02c", "^"),
    ("Sequential RANSAC", "#d62728", "D"),
]


def _run_method(name: str, pts: np.ndarray, seed: int):
    def _call():
        if name == "Standard Hough":
            return standard_hough(pts, top_k=5)
        if name == "Probabilistic Hough":
            return progressive_probabilistic_hough(pts, top_k=5, seed=seed)
        if name == "Gradient Hough (PCA)":
            return gradient_hough(pts, top_k=5)
        return sequential_ransac(pts, top_k=5, seed=seed)

    _ = _call()
    gc.collect()
    gc.disable()
    try:
        t0 = time.perf_counter()
        out = _call()
        dt = time.perf_counter() - t0
        reps = max(2, min(12, int(0.006 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            out = _call()
        ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return out, ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []

    # Sweep 1: Outlier ratio (harder range to break F1=1.0 ceiling)
    for out_r in [0.15, 0.35, 0.55, 0.72]:
        for seed in seeds:
            pts, gt = make_line_scene(5, 36, noise_sigma=0.028, outlier_ratio=out_r, seed=100 + seed)
            for name, _, _ in METHODS:
                pred, ms = _run_method(name, pts, seed)
                f1, ang_err = evaluate_lines(gt, pred)
                records.append({
                    "sweep": "outlier", "param": out_r, "seed": seed, "method": name,
                    "f1": f1, "ang_err": ang_err if np.isfinite(ang_err) else 0.15, "time_ms": ms,
                })

    # Sweep 2: Positional noise sigma (outlier_ratio=0.40)
    for sg in [0.01, 0.03, 0.055, 0.085]:
        for seed in seeds:
            pts, gt = make_line_scene(5, 36, noise_sigma=sg, outlier_ratio=0.40, seed=200 + seed)
            for name, _, _ in METHODS:
                pred, ms = _run_method(name, pts, seed)
                f1, ang_err = evaluate_lines(gt, pred)
                records.append({
                    "sweep": "noise", "param": sg, "seed": seed, "method": name,
                    "f1": f1, "ang_err": ang_err if np.isfinite(ang_err) else 0.15, "time_ms": ms,
                })

    out_dir = Path(__file__).resolve().parent.parent
    (out_dir / "data").mkdir(exist_ok=True)
    (out_dir / "assets").mkdir(exist_ok=True)
    payload = {"meta": {"seeds": seeds, "threads": os.environ.get("OPENBLAS_NUM_THREADS", "1")}, "records": records}
    (out_dir / "data/benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(records, out_dir / "assets/benchmark.png")
    return payload


def _agg(records, sweep, method, metric):
    params = sorted({r["param"] for r in records if r["sweep"] == sweep})
    med, lo, hi = [], [], []
    for p in params:
        vals = [r[metric] for r in records if r["sweep"] == sweep and r["method"] == method and r["param"] == p]
        q25, q50, q75 = np.percentile(vals, [25, 50, 75])
        med.append(q50); lo.append(q50 - q25); hi.append(q75 - q50)
    return params, np.array(med), np.array([lo, hi])


def plot_results(records, out_path: Path):
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 8.6), dpi=160)
    fig.suptitle("2D Line Detection: Standard vs Probabilistic vs PCA-Gradient Hough vs Sequential RANSAC (V2, Median [Q25, Q75], 5 Seeds)", fontsize=10.5, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "outlier", name, "f1")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("A. Detection F1 vs Clutter Outlier Ratio (sigma=0.028)")
    ax.set_xlabel("Outlier Ratio")
    ax.set_ylabel("Line Detection F1 (higher is better)")
    ax.set_ylim(-0.05, 1.08)
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "noise", name, "f1")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("B. Detection F1 vs Positional Noise (40% Outliers)")
    ax.set_xlabel("Point Noise Std (sigma)")
    ax.set_ylabel("Line Detection F1 (higher is better)")
    ax.set_ylim(-0.05, 1.08)
    ax.grid(alpha=0.25)

    ax = axes[1, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "outlier", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("C. Runtime Scaling vs Outlier Ratio")
    ax.set_xlabel("Outlier Ratio")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    # Panel D: Pareto F1 vs Runtime at 55% outliers — collision-free offsets (R3 P0 fix)
    ax = axes[1, 1]
    offsets = {
        "Standard Hough": (14, 10),
        "Probabilistic Hough": (-26, -36),
        "Gradient Hough (PCA)": (-104, -22),
        "Sequential RANSAC": (-118, -22),
    }
    for name, col, mk in METHODS:
        sub = [r for r in records if r["sweep"] == "outlier" and r["param"] == 0.55 and r["method"] == name]
        ts = [r["time_ms"] for r in sub]
        f1s = [r["f1"] for r in sub]
        ax.scatter(ts, f1s, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(ts)), float(np.median(f1s))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points",
                    fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.set_ylim(-0.05, 1.15)
    ax.margins(x=0.28)
    ax.set_title("D. Accuracy-Speed Pareto (55% Outliers, sigma=0.028)")
    ax.set_xlabel("Runtime (ms, log scale)")
    ax.set_ylabel("Line Detection F1")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
