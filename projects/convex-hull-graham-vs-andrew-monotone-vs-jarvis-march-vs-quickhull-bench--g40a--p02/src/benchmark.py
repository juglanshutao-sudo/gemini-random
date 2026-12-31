"""Single-threaded benchmark for P02 2D Convex Hull Engines."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, NullFormatter

from convex_hulls import make_point_cloud, graham_scan, andrew_monotone_chain, jarvis_march, quickhull, hull_area

METHODS = [
    ("Andrew Monotone", "#1f77b4", "o", andrew_monotone_chain),
    ("Graham Scan", "#ff7f0e", "s", graham_scan),
    ("Quickhull", "#2ca02c", "^", quickhull),
    ("Jarvis March", "#d62728", "D", jarvis_march),
]


def _timed(fn, pts):
    h = fn(pts)
    gc.collect(); gc.disable()
    try:
        t0 = time.perf_counter()
        h = fn(pts)
        dt = time.perf_counter() - t0
        reps = max(2, min(20, int(0.006 / max(dt, 1e-6))))
        t1 = time.perf_counter()
        for _ in range(reps):
            h = fn(pts)
        ms = (time.perf_counter() - t1) * 1000.0 / reps
    finally:
        gc.enable()
    return h, ms


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []
    # Sweep 1: Uniform Disk N (output size h ~ N^(1/3))
    for n in [250, 750, 1500, 3000]:
        for seed in seeds:
            pts = make_point_cloud(n, "disk", seed=100 + seed)
            for name, _, _, fn in METHODS:
                h, ms = _timed(fn, pts)
                records.append({"sweep": "disk", "param": n, "seed": seed, "method": name, "h_size": len(h), "area": hull_area(h), "time_ms": ms})
    # Sweep 2: Circle Boundary N (worst-case h = N for Jarvis O(N^2))
    for n in [100, 250, 500, 900]:
        for seed in seeds:
            pts = make_point_cloud(n, "circle", seed=200 + seed)
            for name, _, _, fn in METHODS:
                h, ms = _timed(fn, pts)
                records.append({"sweep": "circle", "param": n, "seed": seed, "method": name, "h_size": len(h), "area": hull_area(h), "time_ms": ms})

    out_dir = Path(__file__).resolve().parent.parent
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
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.6), dpi=160)
    fig.suptitle("2D Convex Hull: Andrew Monotone vs Graham Scan vs Quickhull vs Jarvis March (Median [Q25, Q75], 5 Seeds)", fontsize=10.8, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "disk", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("A. Uniform Disk Runtime (Small Output h ~ N^1/3)")
    ax.set_xlabel("Number of Points N"); ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both"); ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk, _ in METHODS:
        xs, y, err = _agg(records, "circle", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log"); ax.set_title("B. Circle Boundary Runtime (Worst-Case h = N)")
    ax.set_xlabel("Number of Points N"); ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    # Panel C: Disk speedup vs Andrew Monotone at N=3000
    ax = axes[1, 0]
    base_d = np.median([r["time_ms"] for r in records if r["sweep"] == "disk" and r["param"] == 3000 and r["method"] == "Andrew Monotone"])
    base_c = np.median([r["time_ms"] for r in records if r["sweep"] == "circle" and r["param"] == 900 and r["method"] == "Andrew Monotone"])
    names = [m[0] for m in METHODS]
    d_vals = [np.median([r["time_ms"] for r in records if r["sweep"] == "disk" and r["param"] == 3000 and r["method"] == nm]) / base_d for nm in names]
    c_vals = [np.median([r["time_ms"] for r in records if r["sweep"] == "circle" and r["param"] == 900 and r["method"] == nm]) / base_c for nm in names]
    x = np.arange(len(names))
    ax.bar(x - 0.18, d_vals, width=0.35, label="Disk (N=3000, h<<N)", color="#1f77b4")
    ax.bar(x + 0.18, c_vals, width=0.35, label="Circle (N=900, h=N)", color="#ff7f0e")
    ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(names, rotation=12, fontsize=8)
    ax.set_title("C. Relative Latency vs Andrew Monotone (Lower is Faster)")
    ax.set_ylabel("Relative Runtime (x Andrew, log)"); ax.grid(alpha=0.25, axis="y", which="both")
    ax.legend(frameon=False, fontsize=8)

    # Panel D: Disk (N=3000) vs Circle (N=900) Scatter
    ax = axes[1, 1]
    offsets = {"Andrew Monotone": (14, -18), "Graham Scan": (14, 14), "Quickhull": (-86, 16), "Jarvis March": (-96, -18)}
    for name, col, mk, _ in METHODS:
        xd = [r["time_ms"] for r in records if r["sweep"] == "disk" and r["param"] == 3000 and r["method"] == name]
        yc = [r["time_ms"] for r in records if r["sweep"] == "circle" and r["param"] == 900 and r["method"] == name]
        ax.scatter(xd, yc, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(xd)), float(np.median(yc))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log"); ax.set_yscale("log"); ax.margins(x=0.28, y=0.25)
    ax.set_title("D. Output-Sensitivity Trade-off (Disk N=3000 vs Circle N=900)")
    ax.set_xlabel("Disk Runtime ms (log)"); ax.set_ylabel("Circle Runtime ms (log)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160); plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
