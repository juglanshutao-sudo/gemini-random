import csv, gc, json, os, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter

from src.smoothers import build_matched_solvers, make_spectroscopy_signal, snr_gain_db, peak_height_rel_err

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


def asym_q(vals):
    q25, q50, q75 = np.percentile(vals, [25, 50, 75])
    return float(q50), max(float(q50 - q25), 0.0), max(float(q75 - q50), 0.0)


def run_benchmark():
    seeds = [101, 202, 303, 404, 505]
    sigmas = [0.05, 0.12, 0.22, 0.35]
    sizes = [512, 1024, 2048, 4096]
    records = []

    solvers_1024 = build_matched_solvers(1024)
    for sigma in sigmas:
        for seed in seeds:
            clean, noisy, pidx = make_spectroscopy_signal(1024, sigma, seed)
            for name, fn in solvers_1024.items():
                est, t_med, t_iqr = time_fn(fn, noisy)
                records.append({
                    "sweep": "noise", "n": 1024, "sigma": sigma, "seed": seed, "solver": name,
                    "time_ms": t_med, "time_iqr_ms": t_iqr,
                    "snr_gain_db": snr_gain_db(clean, noisy, est),
                    "peak_err_pct": peak_height_rel_err(clean, est, pidx),
                })

    for n in sizes:
        solvers_n = build_matched_solvers(n)
        for seed in seeds:
            clean, noisy, pidx = make_spectroscopy_signal(n, 0.20, seed)
            for name, fn in solvers_n.items():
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
        json.dump({
            "metadata": {
                "seeds": seeds, "sigmas": sigmas, "sizes": sizes,
                "noise_sweep_n": 1024, "size_sweep_sigma": 0.20,
                "bandwidth_scaled_with_n": True,
            },
            "records": records,
        }, f, indent=2)
    with open(root / "data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_benchmark(records, sigmas, sizes, root / "assets/benchmark.png")
    print(f"P02 Smoother V2 benchmark complete: {len(records)} records")


def plot_benchmark(records, sigmas, sizes, out_path):
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.25})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=160)
    axA, axB, axC, axD = axes.flat
    names = list(COLORS.keys())

    for name in names:
        ys, lo, hi = [], [], []
        for s in sigmas:
            m, dl, dh = asym_q([r["snr_gain_db"] for r in records if r["sweep"] == "noise" and r["sigma"] == s and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axA.errorbar(sigmas, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axA.set_xticks(sigmas)
    axA.set_title("A. Denoising SNR Gain vs Noise Level (N = 1024)")
    axA.set_xlabel("Additive Noise σ"); axA.set_ylabel("SNR Gain (dB)")

    for name in names:
        ys, lo, hi = [], [], []
        for s in sigmas:
            m, dl, dh = asym_q([r["peak_err_pct"] for r in records if r["sweep"] == "noise" and r["sigma"] == s and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axB.errorbar(sigmas, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axB.set_xticks(sigmas); axB.set_ylim(bottom=0.0)
    axB.set_title("B. Sharp Peak Attenuation Error (%) vs Noise σ")
    axB.set_xlabel("Additive Noise σ"); axB.set_ylabel("Peak Height Error (%)")

    for name in names:
        ys, lo, hi = [], [], []
        for n in sizes:
            m, dl, dh = asym_q([r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["solver"] == name])
            ys.append(m); lo.append(dl); hi.append(dh)
        axC.errorbar(sizes, ys, yerr=[lo, hi], label=name, color=COLORS[name], marker=MARKERS[name], linestyle=LINES[name], linewidth=2, capsize=3)
    axC.set_xscale("log", base=2); axC.set_yscale("log")
    axC.set_xticks(sizes); axC.set_xticklabels([str(n) for n in sizes])
    axC.set_yticks([0.02, 0.05, 0.1, 0.2, 0.5])
    axC.yaxis.set_major_formatter(FormatStrFormatter("%.2g"))
    axC.set_title("C. Bandwidth-Scaled Wall-Time Scaling (σ = 0.20)")
    axC.set_xlabel("Signal Length N"); axC.set_ylabel("Wall Time (ms, log)")

    # Panel D: clean non-overlapping positions with leader lines and x >= 0
    offsets = {
        "Savitzky-Golay (p=3)": (20, -22),
        "Zero-Phase Butterworth": (22, 18),
        "Gaussian Kernel": (18, -18),
        "Moving Average": (14, 16),
    }
    for name in names:
        sub = [r for r in records if r["sweep"] == "noise" and r["sigma"] == 0.22 and r["solver"] == name]
        xs = [r["peak_err_pct"] for r in sub]
        ys = [r["snr_gain_db"] for r in sub]
        axD.scatter(xs, ys, color=COLORS[name], marker=MARKERS[name], s=48, alpha=0.85)
        mx, my = float(np.median(xs)), float(np.median(ys))
        dx, dy = offsets[name]
        axD.annotate(
            name, (mx, my), xytext=(dx, dy), textcoords="offset points",
            color=COLORS[name], fontweight="bold", fontsize=8.5,
            arrowprops=dict(arrowstyle="-", color=COLORS[name], lw=0.8, alpha=0.7),
        )
    axD.set_xlim(left=0.0)
    axD.margins(x=0.18, y=0.25)
    axD.set_title("D. Peak Preservation vs SNR Gain Pareto (σ = 0.22)")
    axD.set_xlabel("Peak Height Error (%, lower better)"); axD.set_ylabel("SNR Gain (dB, higher better)")

    handles, labels = axA.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.96), frameon=True)
    fig.suptitle("1D Spectroscopy Peak-Preserving Denoising Benchmark — Median [Q25, Q75] (5 Seeds)", fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(out_path)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
