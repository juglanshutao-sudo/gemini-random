import csv, gc, json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.line_detectors import (
    generate_line_scene, standard_hough, probabilistic_hough,
    gradient_hough, sequential_ransac, match_lines_f1,
)

PALETTE = {
    "Standard Hough": ("#0072B2", "o", "-"),
    "Probabilistic Hough": ("#D55E00", "s", "--"),
    "Gradient Hough": ("#009E73", "^", "-."),
    "Sequential RANSAC": ("#CC79A7", "D", ":"),
}


def timed_call(fn, repeats=3):
    fn()
    times = []
    out = None
    for _ in range(repeats):
        gc.collect()
        t0 = time.perf_counter()
        out = fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    return out, float(np.median(times))


def run_benchmark():
    os.makedirs("data", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    seeds = [11, 22, 33, 44, 55]
    records = []

    # Sweep 1: Outlier ratio at K=5 lines
    for eta in [0.1, 0.3, 0.5, 0.7]:
        for seed in seeds:
            pts, norms, gt = generate_line_scene(n_lines=5, pts_per_line=70, outlier_ratio=eta, seed=seed + int(eta * 100))
            solvers = {
                "Standard Hough": lambda p=pts: standard_hough(p, 5),
                "Probabilistic Hough": lambda p=pts, sd=seed: probabilistic_hough(p, 5, sample_frac=0.35, seed=sd),
                "Gradient Hough": lambda p=pts, nm=norms: gradient_hough(p, nm, 5, half_win=3),
                "Sequential RANSAC": lambda p=pts, sd=seed: sequential_ransac(p, 5, inlier_thresh=2.2, n_trials=220, seed=sd),
            }
            for name, fn in solvers.items():
                est, t_ms = timed_call(fn, repeats=3)
                f1, ang_err = match_lines_f1(gt, est)
                records.append({
                    "sweep": "outlier", "k": 5, "outlier_ratio": eta, "n_pts": len(pts), "seed": seed,
                    "solver": name, "time_ms": t_ms, "f1": f1, "ang_err_deg": ang_err,
                })

    # Sweep 2: Number of lines K at outlier_ratio=0.35
    for k in [2, 4, 6, 8]:
        for seed in seeds:
            pts, norms, gt = generate_line_scene(n_lines=k, pts_per_line=70, outlier_ratio=0.35, seed=seed + k * 31)
            solvers = {
                "Standard Hough": lambda p=pts, kk=k: standard_hough(p, kk),
                "Probabilistic Hough": lambda p=pts, kk=k, sd=seed: probabilistic_hough(p, kk, sample_frac=0.35, seed=sd),
                "Gradient Hough": lambda p=pts, nm=norms, kk=k: gradient_hough(p, nm, kk, half_win=3),
                "Sequential RANSAC": lambda p=pts, kk=k, sd=seed: sequential_ransac(p, kk, inlier_thresh=2.2, n_trials=220, seed=sd),
            }
            for name, fn in solvers.items():
                est, t_ms = timed_call(fn, repeats=3)
                f1, ang_err = match_lines_f1(gt, est)
                records.append({
                    "sweep": "lines", "k": k, "outlier_ratio": 0.35, "n_pts": len(pts), "seed": seed,
                    "solver": name, "time_ms": t_ms, "f1": f1, "ang_err_deg": ang_err,
                })

    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P03 Hough vs RANSAC benchmark complete: {len(records)} records")


def _qstats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return med, max(0.0, med - q25), max(0.0, q75 - med)


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("2D Multi-Line Detection Benchmark (Hough Family vs RANSAC) — Median [Q25, Q75] (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    solvers = list(PALETTE.keys())

    # Panel A: F1 vs Outlier Ratio
    ax = axes[0, 0]
    etas = [0.1, 0.3, 0.5, 0.7]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for et in etas:
            m, l, h = _qstats([r["f1"] for r in records if r["sweep"] == "outlier" and r["outlier_ratio"] == et and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(etas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_title("A. Line Recovery F1 vs Outlier Ratio (K = 5)")
    ax.set_xlabel("Uniform Outlier Ratio η")
    ax.set_ylabel("F1 Score (higher better)")
    ax.set_xticks(etas)
    ax.set_ylim(-0.05, 1.08)
    ax.grid(True, alpha=0.3)

    # Panel B: Angular Error vs Outlier Ratio
    ax = axes[0, 1]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for et in etas:
            m, l, h = _qstats([r["ang_err_deg"] for r in records if r["sweep"] == "outlier" and r["outlier_ratio"] == et and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(etas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_title("B. Mean Angular Error (°) vs Outlier Ratio")
    ax.set_xlabel("Uniform Outlier Ratio η")
    ax.set_ylabel("Angular Error (deg, lower better)")
    ax.set_xticks(etas)
    ax.grid(True, alpha=0.3)

    # Panel C: Wall Time vs Line Count K
    ax = axes[1, 0]
    ks = [2, 4, 6, 8]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for k in ks:
            m, l, h = _qstats([r["time_ms"] for r in records if r["sweep"] == "lines" and r["k"] == k and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(ks, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("C. Wall-Time Scaling vs Ground-Truth Line Count K")
    ax.set_xlabel("Number of Lines K (η = 0.35)")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.set_xticks(ks)
    ax.grid(True, alpha=0.3)

    # Panel D: Pareto at K=5, outlier_ratio=0.5
    ax = axes[1, 1]
    offsets = {
        "Gradient Hough": (14, -18),
        "Probabilistic Hough": (14, 14),
        "Standard Hough": (-96, -20),
        "Sequential RANSAC": (-108, 12),
    }
    for s in solvers:
        c, mk, _ = PALETTE[s]
        pts = [r for r in records if r["sweep"] == "outlier" and r["outlier_ratio"] == 0.5 and r["solver"] == s]
        xs = [r["time_ms"] for r in pts]
        ys = [r["ang_err_deg"] for r in pts]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[s]
        ax.annotate(s, (mx, my), xytext=(dx, dy), textcoords="offset points",
                    color=c, fontweight="bold", fontsize=9.5,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.9, alpha=0.75))
    ax.set_xscale("log")
    ax.margins(x=0.25, y=0.22)
    ax.set_title("D. Speed vs Angular Accuracy Pareto (K = 5, η = 0.5)")
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Angular Error (deg, lower better)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    plt.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
