import csv, gc, json, os, platform, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.wavelets import FILTERS, wavedec, waverec, make_signal, topk_compress, bayesshrink_denoise

SEEDS = [11, 23, 37, 53, 71]
SIZES = [256, 512, 1024, 2048]
KEEP_RATIOS = [0.05, 0.10, 0.20, 0.35]
REPEATS = 7


def run_benchmark():
    records = []
    names = list(FILTERS.keys())
    rng = np.random.default_rng(2026)

    for n in SIZES:
        for seed in SEEDS:
            sig = make_signal(n, "mixed", seed=seed)
            srng = np.random.default_rng(seed + 1000)
            noisy = sig + 0.18 * srng.standard_normal(n)
            order = list(names)
            rng.shuffle(order)
            for name in order:
                c = wavedec(noisy, name, levels=4)
                waverec(c, name)
                times = []
                for _ in range(REPEATS):
                    gc.disable()
                    t0 = time.perf_counter()
                    c = wavedec(noisy, name, levels=4)
                    rec = waverec(c, name)
                    t1 = time.perf_counter()
                    gc.enable()
                    times.append((t1 - t0) * 1000.0)
                pr_err = float(np.linalg.norm(noisy - rec) / np.linalg.norm(noisy))
                _, psnr10 = topk_compress(sig, name, keep_ratio=0.10, levels=4)
                den = bayesshrink_denoise(noisy, name, levels=4)
                snr_in = 10.0 * np.log10(np.sum(sig ** 2) / np.sum((noisy - sig) ** 2))
                snr_out = 10.0 * np.log10(np.sum(sig ** 2) / max(np.sum((den - sig) ** 2), 1e-18))
                records.append({
                    "sweep": "size", "n": n, "keep_ratio": 0.10, "seed": seed, "wavelet": name,
                    "time_ms": float(np.median(times)), "time_iqr_ms": float(np.percentile(times, 75) - np.percentile(times, 25)),
                    "pr_err": pr_err, "psnr_db": psnr10, "snr_gain_db": float(snr_out - snr_in),
                })

    for kr in KEEP_RATIOS:
        for seed in SEEDS:
            sig = make_signal(1024, "mixed", seed=seed)
            order = list(names)
            rng.shuffle(order)
            for name in order:
                topk_compress(sig, name, keep_ratio=kr, levels=4)  # warmup
                _, psnr = topk_compress(sig, name, keep_ratio=kr, levels=4)
                records.append({
                    "sweep": "compress", "n": 1024, "keep_ratio": kr, "seed": seed, "wavelet": name,
                    "time_ms": None, "time_iqr_ms": None, "pr_err": None, "psnr_db": psnr, "snr_gain_db": None,
                })

    os.makedirs("data", exist_ok=True)
    os.makedirs("assets", exist_ok=True)
    meta = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "matplotlib": matplotlib.__version__,
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
        "seeds": SEEDS,
        "sizes": SIZES,
        "keep_ratios": KEEP_RATIOS,
        "repeats": REPEATS,
        "levels": 4,
        "denoiser": "BayesShrink",
    }
    with open("data/benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump({"metadata": meta, "records": records}, f, indent=2)
    with open("data/benchmark_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    plot_results(records)
    print(f"P02 DWT Wavelet V2 benchmark complete: {len(records)} records")


def med_iqr(vals):
    a = np.asarray(vals, dtype=float)
    q25, q50, q75 = np.percentile(a, [25, 50, 75])
    return q50, max(0.0, q50 - q25), max(0.0, q75 - q50)


def plot_results(records):
    styles = {
        "Haar (db1)": ("#D55E00", "o", "-"),
        "Daubechies-4 (db4)": ("#0072B2", "s", "--"),
        "Symlet-4 (sym4)": ("#009E73", "^", "-."),
        "Coiflet-2 (coif2)": ("#CC79A7", "D", ":"),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.8), dpi=160)
    fig.suptitle("Discrete Wavelet Filter-Bank Benchmark (4-Level Mallat DWT) — Median ± IQR (5 Seeds)", fontsize=13, fontweight="bold", y=0.98)

    ax = axes[0, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for kr in KEEP_RATIOS:
            vals = [r["psnr_db"] for r in records if r["sweep"] == "compress" and r["keep_ratio"] == kr and r["wavelet"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar([k * 100 for k in KEEP_RATIOS], ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3, label=name)
    ax.set_xlabel("Retained Coefficients (%)")
    ax.set_ylabel("Reconstruction PSNR (dB)")
    ax.set_title("A. Top-k Sparse Approximation PSNR ($N = 1024$)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for n in SIZES:
            vals = [r["snr_gain_db"] for r in records if r["sweep"] == "size" and r["n"] == n and r["wavelet"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.set_xscale("log", base=2)
    ax.set_xticks(SIZES)
    ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_xlabel("Signal Length $N$")
    ax.set_ylabel("Denoising SNR Gain (dB)")
    ax.set_title(r"B. BayesShrink Denoising SNR Gain ($\sigma = 0.18$)")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 0]
    for name, (c, m, ls) in styles.items():
        ms, lo, hi = [], [], []
        for n in SIZES:
            vals = [r["time_ms"] for r in records if r["sweep"] == "size" and r["n"] == n and r["wavelet"] == name]
            med, l, h = med_iqr(vals)
            ms.append(med); lo.append(l); hi.append(h)
        ax.errorbar(SIZES, ms, yerr=[lo, hi], color=c, marker=m, ls=ls, lw=2, capsize=3)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_xlabel("Signal Length $N$")
    ax.set_ylabel("Round-Trip DWT+IDWT Time (ms, log)")
    ax.set_title("C. Mallat 4-Level Transform Latency Scaling")
    ax.grid(True, alpha=0.25)

    ax = axes[1, 1]
    offsets = {
        "Haar (db1)": (10, 8),
        "Daubechies-4 (db4)": (-12, -20),
        "Symlet-4 (sym4)": (0, 16),
        "Coiflet-2 (coif2)": (0, -22),
    }
    aligns = {"Haar (db1)": "left", "Daubechies-4 (db4)": "right", "Symlet-4 (sym4)": "center", "Coiflet-2 (coif2)": "center"}
    for name, (c, m, _) in styles.items():
        rs = [r for r in records if r["sweep"] == "size" and r["n"] == 2048 and r["wavelet"] == name]
        xs = [r["time_ms"] for r in rs]
        ys = [r["snr_gain_db"] for r in rs]
        ax.scatter(xs, ys, color=c, marker=m, s=50, alpha=0.85)
        dx, dy = offsets[name]
        ax.annotate(name, (np.median(xs), np.median(ys)), xytext=(dx, dy), textcoords="offset points", ha=aligns[name], fontsize=8.5, fontweight="bold", color=c)
    ax.margins(x=0.22, y=0.28)
    ax.set_xlabel("Round-Trip Time (ms)")
    ax.set_ylabel("Denoising SNR Gain (dB)")
    ax.set_title("D. Latency vs Denoising Quality Pareto ($N = 2048$)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig("assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
