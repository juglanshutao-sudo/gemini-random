import csv, gc, json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.mcmc_samplers import (
    make_anisotropic_gaussian, effective_sample_size,
    run_rwmh, run_mala, run_slice_sampling, run_affine_stretch,
)

PALETTE = {
    "RWMH": ("#D55E00", "o", "-"),
    "MALA": ("#0072B2", "s", "--"),
    "Slice Sampling": ("#009E73", "^", "-."),
    "Affine Stretch (emcee)": ("#CC79A7", "D", ":"),
}


def eval_sampler(name, logp, grad_logp, d, cov, seed):
    gc.collect()
    t0 = time.perf_counter()
    if name == "RWMH":
        chain, acc = run_rwmh(logp, d, n_samples=1600, burn=300, seed=seed)
        ess = effective_sample_size(chain)
    elif name == "MALA":
        chain, acc = run_mala(logp, grad_logp, d, n_samples=1600, burn=300, seed=seed)
        ess = effective_sample_size(chain)
    elif name == "Slice Sampling":
        chain, acc = run_slice_sampling(logp, d, n_samples=400, burn=80, seed=seed)
        ess = effective_sample_size(chain)
    else:
        chain, acc, c3d = run_affine_stretch(logp, d, n_samples=1600, burn=300, seed=seed)
        ess = sum(effective_sample_size(c3d[:, w, :]) for w in range(c3d.shape[1]))
    elapsed_s = max(1e-6, time.perf_counter() - t0)
    mean_err = float(np.linalg.norm(np.mean(chain, axis=0)) / np.sqrt(d))
    return {
        "time_ms": elapsed_s * 1000.0,
        "ess": ess,
        "ess_per_sec": ess / elapsed_s,
        "mean_err": mean_err,
        "acc_rate": acc,
    }


def run_benchmark():
    os.makedirs("data", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    seeds = [11, 22, 33, 44, 55]
    solvers = list(PALETTE.keys())
    records = []

    # Sweep 1: Anisotropy kappa at d=4
    for kappa in [1.0, 10.0, 50.0, 200.0]:
        for seed in seeds:
            logp, grad_logp, cov, _, _ = make_anisotropic_gaussian(4, kappa=kappa, seed=seed)
            for s in solvers:
                m = eval_sampler(s, logp, grad_logp, 4, cov, seed + 100)
                records.append({"sweep": "kappa", "d": 4, "kappa": kappa, "seed": seed, "solver": s, **m})

    # Sweep 2: Dimension d at kappa=25
    for d in [2, 4, 8, 12]:
        for seed in seeds:
            logp, grad_logp, cov, _, _ = make_anisotropic_gaussian(d, kappa=25.0, seed=seed + d)
            for s in solvers:
                m = eval_sampler(s, logp, grad_logp, d, cov, seed + 200)
                records.append({"sweep": "dim", "d": d, "kappa": 25.0, "seed": seed, "solver": s, **m})

    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P04 MCMC 4-Sampler benchmark complete: {len(records)} records")


def _qstats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return med, max(0.0, med - q25), max(0.0, q75 - med)


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("MCMC Four-Sampler Benchmark (Anisotropic Correlated Targets) — Median [Q25, Q75] (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    solvers = list(PALETTE.keys())

    # Panel A: ESS/s vs Anisotropy kappa (d=4)
    ax = axes[0, 0]
    kappas = [1.0, 10.0, 50.0, 200.0]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for kp in kappas:
            m, l, h = _qstats([r["ess_per_sec"] for r in records if r["sweep"] == "kappa" and r["kappa"] == kp and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(kappas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("A. Effective Sample Rate (ESS/s) vs Anisotropy κ (d = 4)")
    ax.set_xlabel("Covariance Condition Number κ (log)")
    ax.set_ylabel("ESS / second (log, higher better)")
    ax.grid(True, alpha=0.3)

    # Panel B: ESS/s vs Dimension d (kappa=25)
    ax = axes[0, 1]
    ds = [2, 4, 8, 12]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for d in ds:
            m, l, h = _qstats([r["ess_per_sec"] for r in records if r["sweep"] == "dim" and r["d"] == d and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(ds, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("B. Dimensional Scaling: ESS/s vs Dimension d (κ = 25)")
    ax.set_xlabel("Target Dimension d")
    ax.set_ylabel("ESS / second (log, higher better)")
    ax.set_xticks(ds)
    ax.grid(True, alpha=0.3)

    # Panel C: Mean Estimation Error vs Anisotropy kappa
    ax = axes[1, 0]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for kp in kappas:
            m, l, h = _qstats([r["mean_err"] for r in records if r["sweep"] == "kappa" and r["kappa"] == kp and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(kappas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_title("C. Posterior Mean L2 Error vs Anisotropy κ (d = 4)")
    ax.set_xlabel("Covariance Condition Number κ (log)")
    ax.set_ylabel("Normalized Mean Error (log, lower better)")
    ax.grid(True, alpha=0.3)

    # Panel D: Pareto at d=4, kappa=200
    ax = axes[1, 1]
    offsets = {
        "Affine Stretch (emcee)": (-110, -20),
        "MALA": (14, 14),
        "Slice Sampling": (14, -18),
        "RWMH": (14, 12),
    }
    for s in solvers:
        c, mk, _ = PALETTE[s]
        pts = [r for r in records if r["sweep"] == "kappa" and r["kappa"] == 200.0 and r["solver"] == s]
        xs = [r["ess_per_sec"] for r in pts]
        ys = [r["mean_err"] for r in pts]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[s]
        ax.annotate(s, (mx, my), xytext=(dx, dy), textcoords="offset points",
                    color=c, fontweight="bold", fontsize=9.5,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.9, alpha=0.75))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.margins(x=0.25, y=0.22)
    ax.set_title("D. Efficiency vs Accuracy Pareto (d = 4, κ = 200)")
    ax.set_xlabel("ESS / second (log, higher better)")
    ax.set_ylabel("Normalized Mean Error (log, lower better)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    plt.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
