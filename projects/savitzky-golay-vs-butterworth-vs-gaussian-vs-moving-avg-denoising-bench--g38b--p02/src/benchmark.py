import csv, gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.smoothers import SOLVERS, make_spectroscopy_signal, snr_gain_db, peak_height_rel_err

COLORS = {
    "Savitzky-Golay (p=3)": "#0072B2",
    "Zero-Phase Butterworth": "#009E73",
    "Gaussian Kernel": "#CC79A7",
    "Moving Average": "#D55E00",
}
MARKERS = {
    "Savitzky-Golay (p=3)": "o",
    "Zero-Phase Butterworth": "^",
    "Gaussian Kernel": "D",
    "Moving Average": "s",
}
LINES = {
    "Savitzky-Golay (p=3)": "-",
    "Zero-Phase Butterworth": "-.",
    "Gaussian Kernel": ":",
    "Moving Average": "--",
}


def time_fn(fn, x, repeats=15):
    fn(x)
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            out = fn(x)
            times.append((time.perf_counter() - t0) * 1e3)
    finally:
        gc.enable()
    q25, q50, q75 = np.percentile(times, [25, 50, 75])
    return out, float(q50), float(q75 - q25)


def run_benchmark():
    seeds = [101, 202, 303, 404, 505]
    sigmas = [0.05, 0.12, 0.22, 0.35]
    sizes = [512, 1024, 2048, 4096]
    records = []

    for sigma in sigmas:
        for seed in seeds:
            clean, noisy, pidx = make_spectroscopy_signal(1024, sigma, seed)
            for name, fn in SOLVERS.items():
                est, t_med, t_iqr = time_fn(fn, noisy)
                records.append({
                    "sweep": "noise", "n": 1024, "sigma": sigma, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "snr_gain_db": snr_gain_db(clean, noisy, est),
                    "peak_err_pct": peak_height_rel_err(clean, est, pidx),
                })

    for n in sizes:
        for seed in seeds:
            clean, noisy, pidx = make_spectroscopy_signal(n, 0.20, seed)
            for name, fn in SOLVERS.items():
                est, t_med, t_iqr = time_fn(fn, noisy)
                records.append({
                    "sweep": "size", "n": n, "sigma": 0.20, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "snr_gain_db": snr_gain_db(clean, noisy, est),
                    "peak_err_pct": peak_height_rel_err(clean, est, pidx),
                })

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(exist_ok=True)
    (root / "assets").mkdir(exist_ok=True)
    with open(root / "data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": {"seeds": seeds, "sigmas": sigmas, "sizes": sizes}, "records": records}, f, indent=2)
    with open(root / "data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_benchmark(records, sigmas, sizes, root / "assets/benchmark.png")
    print(f"P02 Smoother benchmark complete: {len(records)} records")


def med_iqr(vals):
    q25, q50, q75 = np.percentile(vals, [25, 50, 75])
    return q50, q75 - q25


def plot_benchmark(records, sigmas, sizes, out_path):
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=160)
    axA, axB, axC, axD = axes.flat
    names = list(SOLVERS.keys())

    # Panel A: SNR Gain vs Noise Sigma
    for name in names:
        ys, errs = [], []
        for s in sigmas:
            m, q = med_iqr([r["snr_gain_db"] for r in records if r["sweep"] == "noise" and r["sigma"] == s and r["solver"] == name])
            ys.append(m); errs.append(q / 2.0)
        axA.errorbar(sigmas, ys, yerr=errs, label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axA.set_title("A. Denoising SNR Gain vs Noise Level (N = 1024)")
    axA.set_xlabel("Additive Noise σ"); axA.set_ylabel("SNR Gain (dB)")

    # Panel B: Peak Height Distortion vs Noise Sigma
    for name in names:
        ys, errs = [], []
        for s in sigmas:
            m, q = med_iqr([r["peak_err_pct"] for r in records if r["sweep"] == "noise" and r["sigma"] == s and r["solver"] == name])
            ys.append(m); errs.append(q / 2.0)
        axB.errorbar(sigmas, ys, yerr=errs, label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axB.set_title("B. Sharp Peak Attenuation Error (%) vs Noise σ")
    axB.set_xlabel("Additive Noise σ"); axB.set_ylabel("Peak Height Error (%)")

    # Panel C: Latency Scaling vs Signal Length N
    for name in names:
        ys, errs = [], []
        for n in sizes:
            m, q = med_iqr([r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name])
            ys.append(m); errs.append(q / 2.0)
        axC.errorbar(sizes, ys, yerr=errs, label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axC.set_xscale("log", base=2); axC.set_yscale("log")
    axC.set_xticks(sizes); axC.set_xticklabels([str(n) for n in sizes])
    axC.set_title("C. Filter Wall-Time Scaling (σ = 0.20)")
    axC.set_xlabel("Signal Length N"); axC.set_ylabel("Wall Time (ms, log)")

    # Panel D: Peak Error vs SNR Gain Trade-off (sigma=0.22, N=1024)
    offsets = {
        "Savitzky-Golay (p=3)": (8, -12),
        "Zero-Phase Butterworth": (8, 8),
        "Gaussian Kernel": (-95, 10),
        "Moving Average": (-95, -14),
    }
    for name in names:
        sub = [r for r in records if r["sweep"] == "noise" and r["sigma"] == 0.22 and r["solver"] == name]
        xs = [r["peak_err_pct"] for r in sub]
        ys = [r["snr_gain_db"] for r in sub]
        axD.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], s=48, alpha=0.85)
        dx, dy = offsets[name]
        axD.annotate(name, (float(np.median(xs)), float(np.median(ys))), xytext=(dx, dy), textcoords="offset points", color=COLORS[name], fontweight="bold", fontsize=8.5)
    axD.margins(x=0.25, y=0.25)
    axD.set_title("D. Peak Preservation vs SNR Gain Pareto (σ = 0.22)")
    axD.set_xlabel("Peak Height Error (%, lower better)"); axD.set_ylabel("SNR Gain (dB, higher better)")

    handles, labels = axA.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("1D Spectroscopy Peak-Preserving Denoising Benchmark — Median ± IQR (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
