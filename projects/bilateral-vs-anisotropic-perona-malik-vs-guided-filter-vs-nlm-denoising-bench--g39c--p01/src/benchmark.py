import csv, gc, json, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.edge_filters import (
    make_phantom, psnr, edge_preservation_index,
    bilateral_filter, perona_malik_diffusion, guided_filter, nlm_filter,
)

PALETTE = {
    "Bilateral": ("#0072B2", "o", "-"),
    "Perona-Malik": ("#D55E00", "s", "--"),
    "Guided Filter": ("#009E73", "^", "-."),
    "Non-Local Means": ("#CC79A7", "D", ":"),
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

    # Sweep 1: Noise sigma at N=64
    clean64, mask64 = make_phantom(64)
    for sigma in [0.05, 0.10, 0.18, 0.28]:
        for seed in seeds:
            rng = np.random.default_rng(seed + int(sigma * 1000))
            noisy = np.clip(clean64 + rng.normal(0.0, sigma, size=clean64.shape), 0.0, 1.0)
            solvers = {
                "Bilateral": lambda x=noisy, s=sigma: bilateral_filter(x, radius=3, sigma_s=2.0, sigma_r=max(0.08, 1.8 * s)),
                "Perona-Malik": lambda x=noisy, s=sigma: perona_malik_diffusion(x, n_iter=12, kappa=max(0.08, 1.4 * s), gamma=0.18),
                "Guided Filter": lambda x=noisy, s=sigma: guided_filter(x, radius=3, eps=max(0.004, 1.2 * s * s)),
                "Non-Local Means": lambda x=noisy, s=sigma: nlm_filter(x, patch_radius=1, search_radius=4, h_param=max(0.06, 1.15 * s)),
            }
            for name, fn in solvers.items():
                est, t_ms = timed_call(fn, repeats=3)
                records.append({
                    "sweep": "noise", "n": 64, "sigma": sigma, "seed": seed, "solver": name,
                    "time_ms": t_ms, "psnr_db": psnr(clean64, est), "epi": edge_preservation_index(clean64, est, mask64),
                })

    # Sweep 2: Resolution N at sigma=0.12
    for n in [32, 48, 64, 96]:
        clean, mask = make_phantom(n)
        for seed in seeds:
            rng = np.random.default_rng(seed + n * 17)
            noisy = np.clip(clean + rng.normal(0.0, 0.12, size=clean.shape), 0.0, 1.0)
            solvers = {
                "Bilateral": lambda x=noisy: bilateral_filter(x, radius=3, sigma_s=2.0, sigma_r=0.22),
                "Perona-Malik": lambda x=noisy: perona_malik_diffusion(x, n_iter=12, kappa=0.17, gamma=0.18),
                "Guided Filter": lambda x=noisy: guided_filter(x, radius=3, eps=0.018),
                "Non-Local Means": lambda x=noisy: nlm_filter(x, patch_radius=1, search_radius=4, h_param=0.14),
            }
            for name, fn in solvers.items():
                est, t_ms = timed_call(fn, repeats=3)
                records.append({
                    "sweep": "size", "n": n, "sigma": 0.12, "seed": seed, "solver": name,
                    "time_ms": t_ms, "psnr_db": psnr(clean, est), "epi": edge_preservation_index(clean, est, mask),
                })

    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P01 Edge-Preserving Denoising benchmark complete: {len(records)} records")


def _qstats(vals):
    a = np.asarray(vals, dtype=float)
    q25, med, q75 = np.percentile(a, [25, 50, 75])
    return med, max(0.0, med - q25), max(0.0, q75 - med)


def plot_results(records):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("2D Edge-Preserving Image Denoising Benchmark — Median [Q25, Q75] (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)
    solvers = list(PALETTE.keys())

    # Panel A: PSNR vs Noise sigma (N=64)
    ax = axes[0, 0]
    sigmas = [0.05, 0.10, 0.18, 0.28]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for sg in sigmas:
            vals = [r["psnr_db"] for r in records if r["sweep"] == "noise" and r["sigma"] == sg and r["solver"] == s]
            m, l, h = _qstats(vals)
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(sigmas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, linewidth=2.0, capsize=3)
    ax.set_title("A. Reconstruction PSNR vs Noise σ (64×64)")
    ax.set_xlabel("Additive Gaussian Noise σ")
    ax.set_ylabel("PSNR (dB, higher better)")
    ax.set_xticks(sigmas)
    ax.grid(True, alpha=0.3)

    # Panel B: Edge Preservation Index vs Noise sigma
    ax = axes[0, 1]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for sg in sigmas:
            vals = [r["epi"] for r in records if r["sweep"] == "noise" and r["sigma"] == sg and r["solver"] == s]
            m, l, h = _qstats(vals)
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(sigmas, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, linewidth=2.0, capsize=3)
    ax.set_title("B. Edge Preservation Index (EPI) vs Noise σ")
    ax.set_xlabel("Additive Gaussian Noise σ")
    ax.set_ylabel("EPI (0–1, higher better)")
    ax.set_xticks(sigmas)
    ax.grid(True, alpha=0.3)

    # Panel C: Runtime scaling vs Resolution N
    ax = axes[1, 0]
    ns = [32, 48, 64, 96]
    for s in solvers:
        c, mk, ls = PALETTE[s]
        meds, lo, hi = [], [], []
        for n in ns:
            vals = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == s]
            m, l, h = _qstats(vals)
            meds.append(m); lo.append(l); hi.append(h)
        ax.errorbar(ns, meds, yerr=[lo, hi], label=s, color=c, marker=mk, linestyle=ls, linewidth=2.0, capsize=3)
    ax.set_yscale("log")
    ax.set_title("C. Wall-Time Scaling vs Image Size N×N (σ = 0.12)")
    ax.set_xlabel("Image Dimension N")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.set_xticks(ns)
    ax.grid(True, alpha=0.3)

    # Panel D: Speed vs PSNR Pareto at N=96, sigma=0.12
    ax = axes[1, 1]
    offsets = {
        "Guided Filter": (14, -18),
        "Perona-Malik": (14, 14),
        "Bilateral": (-68, -22),
        "Non-Local Means": (-96, 12),
    }
    for s in solvers:
        c, mk, _ = PALETTE[s]
        pts = [r for r in records if r["sweep"] == "size" and r["n"] == 96 and r["solver"] == s]
        xs = [r["time_ms"] for r in pts]
        ys = [r["psnr_db"] for r in pts]
        ax.scatter(xs, ys, color=c, marker=mk, s=55, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[s]
        ax.annotate(s, (mx, my), xytext=(dx, dy), textcoords="offset points",
                    color=c, fontweight="bold", fontsize=9.5,
                    arrowprops=dict(arrowstyle="-", color=c, lw=0.9, alpha=0.75))
    ax.set_xscale("log")
    ax.margins(x=0.22, y=0.18)
    ax.set_title("D. Speed vs PSNR Pareto (96×96, σ = 0.12)")
    ax.set_xlabel("Wall Time (ms, log)")
    ax.set_ylabel("PSNR (dB, higher better)")
    ax.grid(True, alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    plt.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
