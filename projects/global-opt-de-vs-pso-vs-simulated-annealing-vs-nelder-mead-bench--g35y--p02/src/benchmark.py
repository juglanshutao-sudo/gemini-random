"""Run P02 V2 Global Multimodal Optimization Benchmark (exact FE-aligned traces, warmup, randomized order)."""
from __future__ import annotations
import csv
import gc
import json
import os
import platform
import statistics
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.opt_solvers import PROBLEMS, SOLVERS

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [101, 102, 103, 104, 105, 106, 107, 108]
DIMS = [2, 4, 8]
BUDGET = 2400
FE_GRID = np.linspace(1, BUDGET, 50)


def _interp_step(trace, fe_grid: np.ndarray) -> list:
    fes = np.array([p[0] for p in trace], dtype=np.float64)
    vals = np.array([p[1] for p in trace], dtype=np.float64)
    out = []
    for g in fe_grid:
        idx = int(np.searchsorted(fes, g, side="right")) - 1
        idx = max(0, min(idx, len(vals) - 1))
        out.append(float(vals[idx]))
    return out


def run() -> None:
    records = []
    traces_rastrigin_d4 = {s: [] for s in SOLVERS}
    rng_order = np.random.default_rng(2026)
    snames = list(SOLVERS.keys())
    # Warmup each solver once
    fn0, lo0, hi0 = PROBLEMS["Ackley"]
    for sfn in SOLVERS.values():
        sfn(fn0, 2, lo0, hi0, 200, 1)

    for prob_name, (fn, lo, hi) in PROBLEMS.items():
        for dim in DIMS:
            for seed in SEEDS:
                order = list(snames)
                rng_order.shuffle(order)
                for sname in order:
                    sfn = SOLVERS[sname]
                    gc.collect(); gc.disable()
                    t0 = time.perf_counter()
                    best, trace, fe_used = sfn(fn, dim, lo, hi, BUDGET, seed)
                    t1 = time.perf_counter()
                    gc.enable()
                    records.append({
                        "problem": prob_name,
                        "dim": dim,
                        "seed": seed,
                        "solver": sname,
                        "best_val": float(best),
                        "fe_used": int(fe_used),
                        "time_ms": round((t1 - t0) * 1000.0, 4),
                        "success_1e_2": int(best < 1e-2),
                    })
                    if prob_name == "Rastrigin" and dim == 4:
                        traces_rastrigin_d4[sname].append(_interp_step(trace, FE_GRID))

    meta = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.platform(),
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
    }
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"metadata": meta, "seeds": SEEDS, "dims": DIMS, "budget": BUDGET, "records": records}, indent=2),
        encoding="utf-8",
    )
    plot_results(records, traces_rastrigin_d4)


def _med_iqr(vals, floor: float = 1e-10):
    arr = np.asarray(vals, dtype=np.float64)
    med = max(float(np.median(arr)), floor)
    q1 = max(float(np.percentile(arr, 25)), floor)
    q3 = max(float(np.percentile(arr, 75)), floor)
    return med, max(0.0, med - q1), max(0.0, q3 - med)


def plot_results(records, traces) -> None:
    colors = {
        "Differential Evolution": "#009E73",
        "Particle Swarm (PSO)": "#0072B2",
        "Adaptive Sim. Annealing": "#D55E00",
        "Multi-Start Nelder-Mead": "#CC79A7",
    }
    markers = {"Differential Evolution": "s", "Particle Swarm (PSO)": "^", "Adaptive Sim. Annealing": "o", "Multi-Start Nelder-Mead": "D"}
    solvers = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle(f"Global Multimodal Optimization Benchmark — Median ± IQR (8 Seeds, Budget = {BUDGET} FEs)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Exact FE-Aligned Convergence on 4D Rastrigin
    ax = axes[0, 0]
    for s in solvers:
        mat = np.maximum(np.asarray(traces[s], dtype=np.float64), 1e-10)
        med = np.median(mat, axis=0)
        q1 = np.percentile(mat, 25, axis=0)
        q3 = np.percentile(mat, 75, axis=0)
        ax.plot(FE_GRID, med, color=colors[s], marker=markers[s], markevery=6, linewidth=2, label=s)
        ax.fill_between(FE_GRID, q1, q3, color=colors[s], alpha=0.14)
    ax.set_yscale("log")
    ax.set_title("A. FE-Aligned Convergence on 4D Rastrigin (Median & IQR)")
    ax.set_xlabel("Function Evaluations (FE)"); ax.set_ylabel("Best Objective Value (log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Final Optimality Gap at D=4
    ax = axes[0, 1]
    probs = list(PROBLEMS.keys())
    x_pos = np.arange(len(probs))
    w = 0.19
    for idx, s in enumerate(solvers):
        ys, lo, hi = [], [], []
        for p in probs:
            sub = [max(r["best_val"], 1e-10) for r in records if r["problem"] == p and r["dim"] == 4 and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub, 1e-10)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.5) * w, ys, w, yerr=[lo, hi], color=colors[s], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels(probs)
    ax.set_title("B. Final Optimality Gap at D = 4 (Floor = 10⁻¹⁰)")
    ax.set_ylabel("Best Objective Value (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel C: Dimension Scaling on Ackley (dodged x to prevent overlap)
    ax = axes[1, 0]
    offsets = [-0.15, -0.05, 0.05, 0.15]
    for s, off in zip(solvers, offsets):
        ys, lo, hi = [], [], []
        for d in DIMS:
            sub = [max(r["best_val"], 1e-10) for r in records if r["problem"] == "Ackley" and r["dim"] == d and r["solver"] == s]
            med, dlo, dhi = _med_iqr(sub, 1e-10)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar([d + off for d in DIMS], ys, yerr=[lo, hi], color=colors[s], marker=markers[s], linewidth=2, capsize=3)
    ax.set_yscale("log")
    ax.set_xticks(DIMS)
    ax.set_title("C. Dimension Scaling on Ackley (D = 2, 4, 8)")
    ax.set_xlabel("Dimension D"); ax.set_ylabel("Best Objective Value (log)")
    ax.grid(True, alpha=0.25)

    # Panel D: Labeled Runtime vs Accuracy Across 4 Landscapes (D=4)
    ax = axes[1, 1]
    short_lbl = {"Rastrigin": "Ra", "Ackley": "Ac", "Rosenbrock": "Ro", "Griewank": "Gr"}
    for s in solvers:
        sub = [r for r in records if r["dim"] == 4 and r["solver"] == s]
        for p in probs:
            sp = [r for r in sub if r["problem"] == p]
            tx = statistics.median([r["time_ms"] for r in sp])
            ty = max(statistics.median([r["best_val"] for r in sp]), 1e-10)
            ax.scatter(tx, ty, color=colors[s], marker=markers[s], s=65, alpha=0.9)
            ax.annotate(short_lbl[p], (tx, ty), textcoords="offset points", xytext=(5, 3), fontsize=8, color=colors[s], fontweight="bold")
    ax.set_yscale("log")
    ax.set_title("D. Runtime vs Accuracy at D = 4 (Ra/Ac/Ro/Gr)")
    ax.set_xlabel("Median Wall Time (ms)"); ax.set_ylabel("Median Best Value (log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
