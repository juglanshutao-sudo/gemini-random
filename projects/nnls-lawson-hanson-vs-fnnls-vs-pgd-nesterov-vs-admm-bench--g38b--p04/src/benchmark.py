import csv, gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.nnls_solvers import SOLVERS, make_nnls_problem, kkt_violation

COLORS = {
    "Lawson-Hanson (SciPy)": "#0072B2",
    "FNNLS (Bro-De Jong)": "#009E73",
    "FISTA-NNLS (Restart)": "#D55E00",
    "ADMM-NNLS (Cholesky)": "#CC79A7",
}
MARKERS = {
    "Lawson-Hanson (SciPy)": "o",
    "FNNLS (Bro-De Jong)": "^",
    "FISTA-NNLS (Restart)": "s",
    "ADMM-NNLS (Cholesky)": "D",
}
LINES = {
    "Lawson-Hanson (SciPy)": "-",
    "FNNLS (Bro-De Jong)": "-.",
    "FISTA-NNLS (Restart)": "--",
    "ADMM-NNLS (Cholesky)": ":",
}


def time_fn(fn, A, b, repeats=5):
    fn(A, b)
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            x = fn(A, b)
            times.append((time.perf_counter() - t0) * 1e3)
    finally:
        gc.enable()
    q25, q50, q75 = np.percentile(times, [25, 50, 75])
    return x, float(q50), float(q75 - q25)


def asym_q(vals):
    q25, q50, q75 = np.percentile(vals, [25, 50, 75])
    return float(q50), max(float(q50 - q25), 0.0), max(float(q75 - q50), 0.0)


def run_benchmark():
    seeds = [13, 27, 41, 59, 83]
    dims = [32, 64, 128, 192]
    kappas = [10.0, 100.0, 1000.0, 10000.0]
    records = []

    for n in dims:
        m = 2 * n
        for seed in seeds:
            A, b = make_nnls_problem(m, n, sparsity=0.5, kappa_ata=100.0, seed=seed)
            for name, fn in SOLVERS.items():
                x, t_med, t_iqr = time_fn(fn, A, b)
                records.append({
                    "sweep": "size", "m": m, "n": n, "kappa_ata": 100.0, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "kkt": max(kkt_violation(A, b, x), 1e-16),
                })

    for kap in kappas:
        for seed in seeds:
            A, b = make_nnls_problem(192, 96, sparsity=0.5, kappa_ata=kap, seed=seed)
            for name, fn in SOLVERS.items():
                x, t_med, t_iqr = time_fn(fn, A, b)
                records.append({
                    "sweep": "kappa", "m": 192, "n": 96, "kappa_ata": kap, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "kkt": max(kkt_violation(A, b, x), 1e-16),
                })

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)
    with open(root / "data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": {"seeds": seeds, "dims": dims, "kappas_ata": kappas}, "records": records}, f, indent=2)
    with open(root / "data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_benchmark(records, dims, kappas, root / "assets/benchmark.png")
    print(f"P04 NNLS V2 benchmark complete: {len(records)} records")


def plot_benchmark(records, dims, kappas, out_path):
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=160)
    axA, axB, axC, axD = axes.flat
    names = list(SOLVERS.keys())

    for name in names:
        ys, lo, hi = [], [], []
        for n in dims:
            m, dl, dh = asym_q([r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axA.errorbar(dims, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axA.set_xscale("log", base=2); axA.set_yscale("log")
    axA.set_xticks(dims); axA.set_xticklabels([str(d) for d in dims])
    axA.set_title("A. Wall-Time Scaling vs Dimension n (m = 2n, κ(AᵀA) = 10²)")
    axA.set_xlabel("Variables n (log)"); axA.set_ylabel("Wall Time (ms, log)")

    for name in names:
        ys, lo, hi = [], [], []
        for kap in kappas:
            m, dl, dh = asym_q([r["time_ms"] for r in records if r["sweep"] == "kappa" and r["kappa_ata"] == kap and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axB.errorbar(kappas, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axB.set_xscale("log"); axB.set_yscale("log")
    axB.set_title("B. Runtime Sensitivity to Normal-Eq κ(AᵀA) (n = 96)")
    axB.set_xlabel("Normal-Equation Condition Number κ(AᵀA) (log)"); axB.set_ylabel("Wall Time (ms, log)")

    for name in names:
        ys, lo, hi = [], [], []
        for kap in kappas:
            m, dl, dh = asym_q([r["kkt"] for r in records if r["sweep"] == "kappa" and r["kappa_ata"] == kap and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axC.errorbar(kappas, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axC.set_xscale("log"); axC.set_yscale("log")
    axC.set_title("C. KKT Optimality Residual vs κ(AᵀA) (n = 96)")
    axC.set_xlabel("Normal-Equation Condition Number κ(AᵀA) (log)"); axC.set_ylabel("Normalized KKT Residual (log)")

    offsets = {
        "Lawson-Hanson (SciPy)": (14, 16),
        "FNNLS (Bro-De Jong)": (-115, 16),
        "FISTA-NNLS (Restart)": (-105, 16),
        "ADMM-NNLS (Cholesky)": (-120, -20),
    }
    for name in names:
        sub = [r for r in records if r["sweep"] == "kappa" and r["kappa_ata"] == 10000.0 and r["solver"] == name]
        xs = [r["time_ms"] for r in sub]
        ys = [r["kkt"] for r in sub]
        axD.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], s=48, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[name]
        axD.annotate(
            name, (mx, my), xytext=(dx, dy), textcoords="offset points",
            color=COLORS[name], fontweight="bold", fontsize=8.5,
            arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8, alpha=0.7),
        )
    axD.set_xscale("log"); axD.set_yscale("log")
    axD.margins(x=0.25, y=0.40)
    axD.set_title("D. Speed vs KKT Residual Pareto (n = 96, κ(AᵀA) = 10⁴)")
    axD.set_xlabel("Wall Time (ms, log)"); axD.set_ylabel("KKT Residual (log)")

    handles, labels = axA.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("Non-Negative Least Squares (NNLS) Four-Solver Benchmark — Median [Q25, Q75] (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
