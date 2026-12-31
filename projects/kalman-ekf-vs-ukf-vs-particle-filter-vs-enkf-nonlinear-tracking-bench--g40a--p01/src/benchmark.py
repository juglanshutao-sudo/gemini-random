"""Single-threaded benchmark for P01 Nonlinear Tracking Filters."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter, NullFormatter

from nonlinear_filters import simulate_trajectory, run_ekf, run_ukf, run_particle_filter, run_enkf, pos_rmse

METHODS = [
    ("EKF", "#1f77b4", "o"),
    ("UKF", "#ff7f0e", "s"),
    ("Particle Filter (N=250)", "#2ca02c", "^"),
    ("EnKF (M=80)", "#d62728", "D"),
]


def _run_one(name: str, zs, x0, r_r, r_b, seed: int):
    def _call():
        if name == "EKF":
            return run_ekf(zs, x0, r_range=r_r, r_bearing=r_b)
        if name == "UKF":
            return run_ukf(zs, x0, r_range=r_r, r_bearing=r_b)
        if name.startswith("Particle"):
            return run_particle_filter(zs, x0, n_particles=250, r_range=r_r, r_bearing=r_b, seed=seed)
        return run_enkf(zs, x0, n_ens=80, r_range=r_r, r_bearing=r_b, seed=seed)

    _ = _call()
    gc.collect(); gc.disable()
    try:
        t0 = time.perf_counter()
        out = _call()
        dt = time.perf_counter() - t0
        reps = max(2, min(15, int(0.008 / max(dt, 1e-6))))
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
    # Sweep 1: Bearing noise std (rad)
    for r_b in [0.02, 0.06, 0.12, 0.22]:
        for seed in seeds:
            xs, zs = simulate_trajectory(T=60, r_range=0.25, r_bearing=r_b, seed=100 + seed)
            x0 = xs[0] + np.random.default_rng(seed).normal(0.0, [0.8, 0.8, 0.3, 0.3])
            for name, _, _ in METHODS:
                est, ms = _run_one(name, zs, x0, 0.25, r_b, seed)
                records.append({"sweep": "bearing", "param": r_b, "seed": seed, "method": name, "rmse": pos_rmse(xs, est), "time_ms": ms})
    # Sweep 2: Trajectory length T
    for T in [30, 60, 100, 150]:
        for seed in seeds:
            xs, zs = simulate_trajectory(T=T, r_range=0.30, r_bearing=0.08, seed=200 + seed)
            x0 = xs[0] + np.random.default_rng(seed + 10).normal(0.0, [0.8, 0.8, 0.3, 0.3])
            for name, _, _ in METHODS:
                est, ms = _run_one(name, zs, x0, 0.30, 0.08, seed)
                records.append({"sweep": "horizon", "param": T, "seed": seed, "method": name, "rmse": pos_rmse(xs, est), "time_ms": ms})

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
    fig.suptitle("Nonlinear 2D Range-Bearing Tracking: EKF vs UKF vs Particle Filter vs EnKF (Median [Q25, Q75], 5 Seeds)", fontsize=10.8, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "bearing", name, "rmse")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("A. Position RMSE vs Bearing Noise (T=60)")
    ax.set_xlabel("Bearing Noise Std (rad)")
    ax.set_ylabel("Position RMSE (m, lower is better)")
    ax.grid(alpha=0.25); ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "horizon", name, "rmse")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_title("B. Position RMSE vs Tracking Horizon T (r_b=0.08 rad)")
    ax.set_xlabel("Horizon Steps T")
    ax.set_ylabel("Position RMSE (m)")
    ax.grid(alpha=0.25)

    ax = axes[1, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "horizon", name, "time_ms")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("C. Runtime Scaling vs Horizon T")
    ax.set_xlabel("Horizon Steps T")
    ax.set_ylabel("Runtime (ms, log scale)")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1, 1]
    offsets = {"EKF": (14, 16), "UKF": (14, -18), "EnKF (M=80)": (-88, 16), "Particle Filter (N=250)": (-124, -18)}
    for name, col, mk in METHODS:
        sub = [r for r in records if r["sweep"] == "horizon" and r["param"] == 100 and r["method"] == name]
        ts, rs = [r["time_ms"] for r in sub], [r["rmse"] for r in sub]
        ax.scatter(ts, rs, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(ts)), float(np.median(rs))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points", fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log"); ax.margins(x=0.28, y=0.22)
    ax.set_title("D. Accuracy-Speed Pareto (T=100, r_b=0.08 rad)")
    ax.set_xlabel("Runtime (ms, log scale)"); ax.set_ylabel("Position RMSE (m)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160); plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
