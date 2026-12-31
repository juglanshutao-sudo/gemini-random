import csv, gc, json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.tomography import (
    make_shepp_phantom, build_radon_matrix,
    fbp_reconstruct, sart_reconstruct, cgls_reconstruct, rmse, pearson_corr,
)

PALETTE = {
    "FBP (Ram-Lak)": ("#D55E00", "o", "-"),
    "FBP (Hann)": ("#0072B2", "s", "--"),
    "SART (25 iter)": ("#009E73", "^", "-."),
    "CGLS (Tikhonov)": ("#CC79A7", "D", ":"),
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
    n = 40
    phantom = make_shepp_phantom(n)
    seeds = [11, 22, 33, 44, 55]
    records = []

    # Sweep 1: Projection angles at sinogram noise sigma=0.35
    for n_ang in [18, 36, 72, 120]:
        A = build_radon_matrix(n, n_ang)
        clean_sino = (A @ phantom.ravel()).reshape(n_ang, n)
        for seed in seeds:
            rng = np.random.default_rng(seed + n_ang * 13)
            sino = clean_sino + rng.normal(0.0, 0.35, size=clean_sino.shape)
            solvers = {
                "FBP (Ram-Lak)": lambda s=sino, M=A: fbp_reconstruct(s, M, n, window="ramlak"),
                "FBP (Hann)": lambda s=sino, M=A: fbp_reconstruct(s, M, n, window="hann"),
                "SART (25 iter)": lambda s=sino, M=A: sart_reconstruct(s, M, n, n_iter=25, omega=0.8),
                "CGLS (Tikhonov)": lambda s=sino, M=A: cgls_reconstruct(s, M, n, n_iter=18, lam=0.8),
            }
            for name, fn in solvers.items():
                rec, t_ms = timed_call(fn, repeats=3)
                records.append({
                    "sweep": "angles", "n": n, "n_angles": n_ang, "sigma": 0.35, "seed": seed,
                    "solver": name, "time_ms": t_ms, "rmse": rmse(phantom, rec), "corr": pearson_corr(phantom, rec),
                })

    # Sweep 2: Sinogram noise at n_angles=60
    A60 = build_radon_matrix(n, 60)
    clean_sino60 = (A60 @ phantom.ravel()).reshape(60, n)
    for sigma in [0.05, 0.25, 0.60, 1.10]:
        for seed in seeds:
            rng = np.random.default_rng(seed + int(sigma * 1000))
            sino = clean_sino60 + rng.normal(0.0, sigma, size=clean_sino60.shape)
            solvers = {
                "FBP (Ram-Lak)": lambda s=sino: fbp_reconstruct(s, A60, n, window="ramlak"),
                "FBP (Hann)": lambda s=sino: fbp_reconstruct(s, A60, n, window="hann"),
                "SART (25 iter)": lambda s=sino: sart_reconstruct(s, A60, n, n_iter=25, omega=0.8),
                "CGLS (Tikhonov)": lambda s=sino, sg=sigma: cgls_reconstruct(s, A60, n, n_iter=18, lam=max(0.2, 2.0 * sg * sg)),
            }
            for name, fn in solvers.items():
                rec, t_ms = timed_call(fn, repeats=3)
                records.append({
                    "sweep": "noise", "n": n, "n_angles": 60, "sigma": sigma, "seed": seed,
                    "solver": name, "time_ms": t_ms, "rmse": rmse(phantom, rec), "corr": pearson_corr(phantom, rec),
                })

    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P02 Radon Tomography benchmark complete: {len(records)} records")


def _qstats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return med, max(0.0, med - q25), max(0.0, q75 - med)


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("2D Tomographic Reconstruction Benchmark (40×40 Phantom) — Median [Q25, Q75] (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    solvers = list(PALETTE.keys())

    # Panel A: RMSE vs Projection Angles
    ax = axes[0, 0]
    angs = [18, 36, 72, 120]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for na in angs:
            m, l, h = _qstats([r["rmse"] for r in records if r["sweep"] == "angles" and r["n_angles"] == na and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(angs, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_title("A. Reconstruction RMSE vs Projection Angles (σ = 0.35)")
    ax.set_xlabel("Number of Projection Angles Nθ")
    ax.set_ylabel("Phantom RMSE (lower better)")
    ax.set_xticks(angs)
    ax.grid(True, alpha=0.3)

    # Panel B: RMSE vs Sinogram Noise
    ax = axes[0, 1]
    sigmas = [0.05, 0.25, 0.60, 1.10]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for sg in sigmas:
            m, l, h = _qstats([r["rmse"] for r in records if r["sweep"] == "noise" and r["sigma"] == sg and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(sigmas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_title("B. Noise Robustness: RMSE vs Sinogram Noise (Nθ = 60)")
    ax.set_xlabel("Sinogram Additive Noise σ")
    ax.set_ylabel("Phantom RMSE (lower better)")
    ax.set_xticks(sigmas)
    ax.grid(True, alpha=0.3)

    # Panel C: Runtime vs Projection Angles
    ax = axes[1, 0]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for na in angs:
            m, l, h = _qstats([r["time_ms"] for r in records if r["sweep"] == "angles" and r["n_angles"] == na and r["solver"] == s])
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(angs, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, lw=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("C. Reconstruction Wall Time vs Projection Angles")
    ax.set_xlabel("Number of Projection Angles Nθ")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.set_xticks(angs)
    ax.grid(True, alpha=0.3)

    # Panel D: Pareto at N_theta=72, sigma=0.35
    ax = axes[1, 1]
    offsets = {
        "FBP (Ram-Lak)": (14, 14),
        "FBP (Hann)": (14, -18),
        "CGLS (Tikhonov)": (-98, 16),
        "SART (25 iter)": (-92, -20),
    }
    for s in solvers:
        c, mk, _ = PALETTE[s]
        pts = [r for r in records if r["sweep"] == "angles" and r["n_angles"] == 72 and r["solver"] == s]
        xs = [r["time_ms"] for r in pts]
        ys = [r["rmse"] for r in pts]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[s]
        ax.annotate(s, (mx, my), xytext=(dx, dy), textcoords="offset points",
                    color=c, fontweight="bold", fontsize=9.5,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.9, alpha=0.75))
    ax.set_xscale("log")
    ax.margins(x=0.24, y=0.20)
    ax.set_title("D. Speed vs Accuracy Pareto (Nθ = 72, σ = 0.35)")
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("Phantom RMSE (lower better)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    plt.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
