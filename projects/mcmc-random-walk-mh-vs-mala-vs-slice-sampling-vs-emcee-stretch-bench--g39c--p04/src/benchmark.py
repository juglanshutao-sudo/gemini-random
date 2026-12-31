"""Single-threaded V2 benchmark for P04 MCMC Samplers."""
from __future__ import annotations
import gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from mcmc_samplers import (
    make_anisotropic_gaussian, run_rwmh, run_mala, run_slice_sampling,
    run_affine_stretch, compute_min_ess, mahalanobis_mean_error,
)

METHODS = [
    ("RWMH (Adapted)", "#1f77b4", "o"),
    ("MALA (Adapted)", "#ff7f0e", "s"),
    ("Slice Sampling", "#2ca02c", "^"),
    ("Affine Stretch (emcee)", "#d62728", "D"),
]


def _run_sampler(name: str, lp, glp, dim: int, seed: int):
    def _call():
        if name == "RWMH (Adapted)":
            return run_rwmh(lp, dim, n_samples=1000, burn_in=300, seed=seed)
        if name == "MALA (Adapted)":
            return run_mala(lp, glp, dim, n_samples=1000, burn_in=300, seed=seed)
        if name == "Slice Sampling":
            return run_slice_sampling(lp, dim, n_samples=1000, burn_in=300, seed=seed)
        return run_affine_stretch(lp, dim, n_samples=1000, burn_in=300, seed=seed)

    # Warmup
    _ = _call()
    gc.collect()
    gc.disable()
    try:
        t0 = time.perf_counter()
        chain, acc = _call()
        dt = time.perf_counter() - t0
    finally:
        gc.enable()
    return chain, acc, dt


def run_benchmark() -> dict:
    seeds = [0, 1, 2, 3, 4]
    records = []

    # Sweep 1: Condition number kappa (dim=4)
    for cond in [1.0, 10.0, 100.0, 500.0]:
        lp, glp, scales = make_anisotropic_gaussian(4, cond=cond)
        for seed in seeds:
            for name, _, _ in METHODS:
                chain, acc, dt = _run_sampler(name, lp, glp, 4, 500 + seed)
                ess = compute_min_ess(chain)
                m_err = mahalanobis_mean_error(chain, scales)
                records.append({
                    "sweep": "cond", "param": cond, "seed": seed, "method": name,
                    "ess_per_sec": ess / max(dt, 1e-6), "ess": ess,
                    "acc_rate": acc, "mahal_err": m_err, "time_ms": dt * 1000.0,
                })

    # Sweep 2: Dimension D (cond=50)
    for dim in [2, 4, 8, 12]:
        lp, glp, scales = make_anisotropic_gaussian(dim, cond=50.0)
        for seed in seeds:
            for name, _, _ in METHODS:
                chain, acc, dt = _run_sampler(name, lp, glp, dim, 600 + seed)
                ess = compute_min_ess(chain)
                m_err = mahalanobis_mean_error(chain, scales)
                records.append({
                    "sweep": "dim", "param": dim, "seed": seed, "method": name,
                    "ess_per_sec": ess / max(dt, 1e-6), "ess": ess,
                    "acc_rate": acc, "mahal_err": m_err, "time_ms": dt * 1000.0,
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
    fig.suptitle("MCMC Samplers: Adapted RWMH vs Adapted MALA vs Slice Sampling vs Affine Stretch (V2, Median [Q25, Q75], 5 Seeds)", fontsize=10.5, fontweight="bold")

    ax = axes[0, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "cond", name, "ess_per_sec")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("A. Sampling Efficiency (ESS/s) vs Anisotropy (D=4)")
    ax.set_xlabel("Condition Number (kappa, log scale)")
    ax.set_ylabel("Min ESS / sec (log scale, higher is better)")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False, fontsize=8)

    ax = axes[0, 1]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "dim", name, "ess_per_sec")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_yscale("log")
    ax.set_title("B. Sampling Efficiency (ESS/s) vs Dimension D (kappa=50)")
    ax.set_xlabel("Dimension D")
    ax.set_ylabel("Min ESS / sec (log scale)")
    ax.grid(alpha=0.25, which="both")

    ax = axes[1, 0]
    for name, col, mk in METHODS:
        xs, y, err = _agg(records, "cond", name, "mahal_err")
        ax.errorbar(xs, y, yerr=err, label=name, color=col, marker=mk, capsize=3, lw=1.8)
    ax.set_xscale("log")
    ax.set_title("C. Posterior Mean Mahalanobis Error vs Anisotropy (D=4)")
    ax.set_xlabel("Condition Number (kappa, log scale)")
    ax.set_ylabel("Mahalanobis Mean Error (lower is better)")
    ax.grid(alpha=0.25, which="both")

    # Panel D: Pareto ESS/s vs Mahalanobis Error at D=8, kappa=50 — collision-free offsets (R3 P1 fix)
    ax = axes[1, 1]
    offsets = {
        "RWMH (Adapted)": (14, 14),
        "MALA (Adapted)": (-26, -34),
        "Slice Sampling": (-86, -14),
        "Affine Stretch (emcee)": (24, 16),
    }
    for name, col, mk in METHODS:
        sub = [r for r in records if r["sweep"] == "dim" and r["param"] == 8 and r["method"] == name]
        xs_v = [r["ess_per_sec"] for r in sub]
        ys_v = [r["mahal_err"] for r in sub]
        ax.scatter(xs_v, ys_v, color=col, marker=mk, alpha=0.55, s=36)
        mx, my = float(np.median(xs_v)), float(np.median(ys_v))
        ax.scatter([mx], [my], color=col, marker=mk, s=90, edgecolor="black", lw=0.8, zorder=5)
        ox, oy = offsets[name]
        ax.annotate(name, (mx, my), xytext=(ox, oy), textcoords="offset points",
                    fontsize=8, fontweight="bold", color=col,
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, alpha=0.7))
    ax.set_xscale("log")
    ax.margins(x=0.28, y=0.22)
    ax.set_title("D. Efficiency vs Posterior Accuracy (D=8, kappa=50)")
    ax.set_xlabel("Min ESS / sec (log scale, higher is better)")
    ax.set_ylabel("Mahalanobis Mean Error (lower is better)")
    ax.grid(alpha=0.25, which="both")

    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
