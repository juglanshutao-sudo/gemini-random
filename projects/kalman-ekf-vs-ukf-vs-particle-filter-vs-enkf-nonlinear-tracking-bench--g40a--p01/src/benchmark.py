import gc
import json
import os
import random
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
from nonlinear_filters import (
    simulate_trajectory, run_ekf, run_ukf, run_particle_filter, run_enkf,
    position_rmse, velocity_rmse,
)

for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[v] = "1"

ROOT = Path(__file__).resolve().parents[1]
METHODS = ["EKF", "UKF", "Particle Filter (N=250)", "EnKF (M=80)"]
COLORS = {
    "EKF": "#1f77b4",
    "UKF": "#ff7f0e",
    "Particle Filter (N=250)": "#2ca02c",
    "EnKF (M=80)": "#d62728",
}
MARKERS = {"EKF": "o", "UKF": "s", "Particle Filter (N=250)": "^", "EnKF (M=80)": "D"}
LINESTYLES = {"EKF": "--", "UKF": "-", "Particle Filter (N=250)": "-", "EnKF (M=80)": "-."}


def _time_fn(fn, batches=3):
    gc.collect()
    gc.disable()
    try:
        fn()  # warmup
        batch_times = []
        for _ in range(batches):
            t0 = time.perf_counter()
            out = fn()
            dt = time.perf_counter() - t0
            reps = max(1, min(12, int(0.015 / max(dt, 1e-6))))
            t1 = time.perf_counter()
            for _ in range(reps):
                out = fn()
            batch_times.append((time.perf_counter() - t1) * 1000.0 / reps)
        return out, float(np.median(batch_times))
    finally:
        gc.enable()


def run_benchmark():
    records = []
    n_seeds = 5
    rng_order = random.Random(40)
    # Sweep 1: Bearing noise sweep at T=100
    for rb in [0.02, 0.06, 0.12, 0.22]:
        for seed in range(n_seeds):
            xs, zs = simulate_trajectory(steps=100, r_range=0.25, r_bearing=rb, seed=100 + seed)
            x0 = xs[0] + np.random.default_rng(500 + seed).normal(0.0, [0.8, 0.8, 0.3, 0.3])
            runners = [
                ("EKF", lambda: run_ekf(zs, x0, r_range=0.25, r_bearing=rb)),
                ("UKF", lambda: run_ukf(zs, x0, r_range=0.25, r_bearing=rb)),
                ("Particle Filter (N=250)", lambda: run_particle_filter(zs, x0, r_range=0.25, r_bearing=rb, n_particles=250, seed=seed, return_diagnostics=True)),
                ("EnKF (M=80)", lambda: run_enkf(zs, x0, r_range=0.25, r_bearing=rb, n_ens=80, seed=seed)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                out, ms = _time_fn(fn)
                if isinstance(out, tuple):
                    est, diag = out
                else:
                    est, diag = out, {}
                rec = {
                    "sweep": "bearing", "r_bearing": rb, "steps": 100, "seed": seed,
                    "method": name,
                    "pos_rmse": position_rmse(xs, est),
                    "vel_rmse": velocity_rmse(xs, est),
                    "ms": ms,
                }
                if diag:
                    rec["pf_mean_ess_frac"] = diag["mean_ess_frac"]
                    rec["pf_min_ess_frac"] = diag["min_ess_frac"]
                records.append(rec)

    # Sweep 2: Horizon scaling at r_bearing=0.08
    for steps in [30, 60, 100, 150]:
        for seed in range(n_seeds):
            xs, zs = simulate_trajectory(steps=steps, r_range=0.25, r_bearing=0.08, seed=200 + seed)
            x0 = xs[0] + np.random.default_rng(600 + seed).normal(0.0, [0.8, 0.8, 0.3, 0.3])
            runners = [
                ("EKF", lambda: run_ekf(zs, x0, r_range=0.25, r_bearing=0.08)),
                ("UKF", lambda: run_ukf(zs, x0, r_range=0.25, r_bearing=0.08)),
                ("Particle Filter (N=250)", lambda: run_particle_filter(zs, x0, r_range=0.25, r_bearing=0.08, n_particles=250, seed=seed, return_diagnostics=True)),
                ("EnKF (M=80)", lambda: run_enkf(zs, x0, r_range=0.25, r_bearing=0.08, n_ens=80, seed=seed)),
            ]
            rng_order.shuffle(runners)
            for name, fn in runners:
                out, ms = _time_fn(fn)
                if isinstance(out, tuple):
                    est, diag = out
                else:
                    est, diag = out, {}
                rec = {
                    "sweep": "horizon", "r_bearing": 0.08, "steps": steps, "seed": seed,
                    "method": name,
                    "pos_rmse": position_rmse(xs, est),
                    "vel_rmse": velocity_rmse(xs, est),
                    "ms": ms,
                }
                if diag:
                    rec["pf_mean_ess_frac"] = diag["mean_ess_frac"]
                    rec["pf_min_ess_frac"] = diag["min_ess_frac"]
                records.append(rec)

    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/benchmark_results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    plot_results(records)


def _stats(vals):
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    return float(med), float(max(0.0, med - q25)), float(max(0.0, q75 - med))


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 9.2), dpi=160)
    fig.suptitle(
        "Nonlinear Range-Bearing Tracking: EKF vs UKF vs Particle Filter vs EnKF (Median [Q25, Q75], 5 Seeds)",
        fontsize=12.5, fontweight="bold", y=0.98,
    )

    # Panel A: Bearing noise vs Position RMSE
    ax = axes[0, 0]
    rbs = [0.02, 0.06, 0.12, 0.22]
    dodges_a = {"EKF": -0.0024, "UKF": -0.0008, "Particle Filter (N=250)": 0.0008, "EnKF (M=80)": 0.0024}
    for m in METHODS:
        meds, lo, hi = [], [], []
        for rb in rbs:
            vals = [r["pos_rmse"] for r in records if r["sweep"] == "bearing" and r["r_bearing"] == rb and r["method"] == m]
            med, l, h = _stats(vals)
            meds.append(med); lo.append(l); hi.append(h)
        xs = [x + dodges_a[m] for x in rbs]
        ax.errorbar(xs, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m],
                    ls=LINESTYLES[m], capsize=3, lw=1.8, zorder=4 if m == "EKF" else 3)
    ax.set_title("A. Position RMSE vs Bearing Noise (T=100)", fontweight="bold")
    ax.set_xlabel("Bearing Noise Std (rad)")
    ax.set_ylabel("Position RMSE (m)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8.2, loc="upper left")

    # Panel B: Horizon vs Position RMSE
    ax = axes[0, 1]
    hs = [30, 60, 100, 150]
    dodges_b = {"EKF": -1.5, "UKF": -0.5, "Particle Filter (N=250)": 0.5, "EnKF (M=80)": 1.5}
    for m in METHODS:
        meds, lo, hi = [], [], []
        for st in hs:
            vals = [r["pos_rmse"] for r in records if r["sweep"] == "horizon" and r["steps"] == st and r["method"] == m]
            med, l, h = _stats(vals)
            meds.append(med); lo.append(l); hi.append(h)
        xs = [x + dodges_b[m] for x in hs]
        ax.errorbar(xs, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m],
                    ls=LINESTYLES[m], capsize=3, lw=1.8, zorder=4 if m == "EKF" else 3)
    ax.set_title(r"B. Position RMSE vs Trajectory Horizon ($r_b=0.08$ rad)", fontweight="bold")
    ax.set_xlabel("Steps (T)")
    ax.set_ylabel("Position RMSE (m)")
    ax.grid(True, alpha=0.3)

    # Panel C: Runtime Scaling vs Horizon
    ax = axes[1, 0]
    for m in METHODS:
        meds, lo, hi = [], [], []
        for st in hs:
            vals = [r["ms"] for r in records if r["sweep"] == "horizon" and r["steps"] == st and r["method"] == m]
            med, l, h = _stats(vals)
            meds.append(med); lo.append(l); hi.append(h)
        ax.errorbar(hs, meds, yerr=[lo, hi], label=m, color=COLORS[m], marker=MARKERS[m],
                    ls=LINESTYLES[m], capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0.5", "1", "2", "5", "10", "20"]))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title("C. Single-Threaded Runtime Scaling (ms, Log Scale)", fontweight="bold")
    ax.set_xlabel("Steps (T)")
    ax.set_ylabel("Runtime (ms)")
    ax.grid(True, which="both", alpha=0.25)

    # Panel D: Accuracy-Latency Pareto (T=100, r_b=0.12)
    ax = axes[1, 1]
    offsets = {
        "EKF": (-16, 22),
        "UKF": (14, -22),
        "Particle Filter (N=250)": (-105, 28),
        "EnKF (M=80)": (-88, -24),
    }
    for m in METHODS:
        sub = [r for r in records if r["sweep"] == "bearing" and r["r_bearing"] == 0.12 and r["method"] == m]
        xs = [r["ms"] for r in sub]
        ys = [r["pos_rmse"] for r in sub]
        ax.scatter(xs, ys, color=COLORS[m], marker=MARKERS[m], alpha=0.45, s=42)
        mx, my = float(np.median(xs)), float(np.median(ys))
        ax.scatter([mx], [my], color=COLORS[m], marker=MARKERS[m], s=115, edgecolor="black", linewidth=0.9, zorder=5)
        ox, oy = offsets[m]
        ax.annotate(m, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8.3,
                    fontweight="bold", color=COLORS[m],
                    arrowprops=dict(arrowstyle="-", color=COLORS[m], alpha=0.6, lw=0.8))
    ax.set_xscale("log")
    ax.xaxis.set_major_locator(FixedLocator([1.5, 2, 3, 4, 6, 8, 10]))
    ax.xaxis.set_major_formatter(FixedFormatter(["1.5", "2", "3", "4", "6", "8", "10"]))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.margins(x=0.30, y=0.28)
    ax.set_title(r"D. Accuracy-Latency Pareto (T=100, $r_b=0.12$ rad)", fontweight="bold")
    ax.set_xlabel("Runtime (ms, Log Scale)")
    ax.set_ylabel("Position RMSE (m)")
    ax.grid(True, which="both", alpha=0.25)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    (ROOT / "assets").mkdir(exist_ok=True)
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
