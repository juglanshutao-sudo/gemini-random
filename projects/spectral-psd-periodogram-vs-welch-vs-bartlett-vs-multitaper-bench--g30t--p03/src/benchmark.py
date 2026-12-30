"""Spectral PSD Estimators Benchmark (V2: odd-nfft Nyquist fix, common zero-padded grid, Welch in DOF sweep, clean xlim)."""
import json
import os
import time
import numpy as np
from scipy.signal import lfilter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from psd_estimators import psd_periodogram, psd_bartlett, psd_welch, psd_multitaper_sine


def ar_true_psd(freqs: np.ndarray, a_coeffs: np.ndarray, sigma2: float, fs: float, nfft: int = None) -> np.ndarray:
    w = 2.0 * np.pi * freqs / fs
    denom = np.zeros_like(freqs, dtype=complex)
    for k, a in enumerate(a_coeffs):
        denom += a * np.exp(-1j * w * k)
    psd = 2.0 * sigma2 / (fs * (np.abs(denom) ** 2))
    if len(psd) > 0 and freqs[0] == 0.0:
        psd[0] /= 2.0
    has_nyquist = (nfft % 2 == 0) if nfft is not None else bool(np.isclose(freqs[-1], fs / 2.0))
    if len(psd) > 1 and has_nyquist:
        psd[-1] /= 2.0
    return psd


def log_spectral_distance_db(freqs, est, true_fn):
    truth = true_fn(freqs)
    mask = (freqs >= 10.0) & (freqs <= 480.0)
    e_db = 10.0 * np.log10(np.maximum(est[mask], 1e-12))
    t_db = 10.0 * np.log10(np.maximum(truth[mask], 1e-12))
    return float(np.sqrt(np.mean((e_db - t_db) ** 2)))


def run_benchmark(out_dir: str):
    fs = 1024.0
    n = 1024
    nfft_common = 2048
    t = np.arange(n) / fs
    seeds = list(range(300, 315))

    ar2_a = np.array([1.0, -1.35, 0.72])
    ar4_a = np.array([1.0, -2.2, 2.05, -0.95, 0.28])

    methods = {
        "Periodogram": lambda x, nf=None: psd_periodogram(x, fs=fs, nfft=nf),
        "Bartlett (M=8)": lambda x, nf=None: psd_bartlett(x, fs=fs, n_segments=8, nfft=nf),
        "Welch (Hann 50%)": lambda x, nf=None: psd_welch(x, fs=fs, seg_len=256, overlap=0.5, nfft=nf),
        "Multitaper (K=7)": lambda x, nf=None: psd_multitaper_sine(x, fs=fs, k_tapers=7, nfft=nf),
    }

    results = {"fs": fs, "n": n, "n_seeds": len(seeds), "regimes": {}, "dof_sweep": {}}

    for rname, a_c in [("ar2_broadband", ar2_a), ("ar4_steep_colored", ar4_a)]:
        results["regimes"][rname] = {}
        for mname, fn in methods.items():
            lsds, times_ms = [], []
            for s in seeds:
                w = np.random.default_rng(s).normal(0.0, 1.0, size=n + 500)
                x = lfilter([1.0], a_c, w)[500:]
                t0 = time.perf_counter()
                freqs, pxx = fn(x)
                times_ms.append((time.perf_counter() - t0) * 1000.0)
                lsds.append(log_spectral_distance_db(freqs, pxx, lambda f, ac=a_c: ar_true_psd(f, ac, 1.0, fs)))
            results["regimes"][rname][mname] = {
                "lsd_db_mean": float(np.mean(lsds)),
                "lsd_db_std": float(np.std(lsds)),
                "time_ms_mean": float(np.mean(times_ms)),
            }

    # Regime 3: High dynamic range leakage on common zero-padded grid (no scalloping artifact)
    results["regimes"]["high_dynamic_range"] = {}
    hdr_traces = {}
    for mname, fn in methods.items():
        weak_snrs, times_ms = [], []
        for s in seeds:
            rng = np.random.default_rng(s)
            x = 10.0 * np.sin(2 * np.pi * 150.37 * t) + 0.18 * np.sin(2 * np.pi * 195.0 * t) + rng.normal(0.0, 0.05, size=n)
            t0 = time.perf_counter()
            freqs, pxx = fn(x, nfft_common)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
            p_db = 10.0 * np.log10(np.maximum(pxx, 1e-12))
            peak_mask = (freqs >= 191.0) & (freqs <= 199.0)
            bg_mask = ((freqs >= 175.0) & (freqs <= 185.0)) | ((freqs >= 205.0) & (freqs <= 215.0))
            weak_snrs.append(float(np.max(p_db[peak_mask]) - np.median(p_db[bg_mask])))
            if s == seeds[0]:
                hdr_traces[mname] = (freqs, p_db)
        results["regimes"]["high_dynamic_range"][mname] = {
            "weak_tone_prominence_db_mean": float(np.mean(weak_snrs)),
            "weak_tone_prominence_db_std": float(np.std(weak_snrs)),
            "time_ms_mean": float(np.mean(times_ms)),
        }

    # Regime 4: Close tones resolution (120 Hz & 132 Hz) on common zero-padded grid
    results["regimes"]["close_tones_resolution"] = {}
    close_traces = {}
    for mname, fn in methods.items():
        dips = []
        for s in seeds:
            rng = np.random.default_rng(s)
            x = 1.5 * np.sin(2 * np.pi * 120.0 * t) + 1.5 * np.sin(2 * np.pi * 132.0 * t) + rng.normal(0.0, 0.6, size=n)
            freqs, pxx = fn(x, nfft_common)
            p_db = 10.0 * np.log10(np.maximum(pxx, 1e-12))
            p1 = float(np.max(p_db[(freqs >= 118.0) & (freqs <= 122.0)]))
            p2 = float(np.max(p_db[(freqs >= 130.0) & (freqs <= 134.0)]))
            valley = float(np.min(p_db[(freqs >= 123.0) & (freqs <= 129.0)]))
            dips.append(min(p1, p2) - valley)
            if s == seeds[0]:
                close_traces[mname] = (freqs, p_db)
        results["regimes"]["close_tones_resolution"][mname] = {
            "valley_depth_db_mean": float(np.mean(dips)),
            "valley_depth_db_std": float(np.std(dips)),
        }

    # Taper/segment DOF sweep across all 15 seeds including Welch (50% overlap) & full Bartlett range
    for k in [1, 3, 5, 7, 11, 15]:
        lsd_mt, lsd_bt, lsd_wl = [], [], []
        seg_w = max(32, int(2 * n // (k + 1)))
        for s in seeds:
            w = np.random.default_rng(s).normal(0.0, 1.0, size=n + 500)
            x = lfilter([1.0], ar2_a, w)[500:]
            f1, p1 = psd_multitaper_sine(x, fs=fs, k_tapers=k)
            lsd_mt.append(log_spectral_distance_db(f1, p1, lambda f: ar_true_psd(f, ar2_a, 1.0, fs)))
            f2, p2 = psd_bartlett(x, fs=fs, n_segments=k)
            lsd_bt.append(log_spectral_distance_db(f2, p2, lambda f: ar_true_psd(f, ar2_a, 1.0, fs)))
            f3, p3 = psd_welch(x, fs=fs, seg_len=seg_w, overlap=0.5)
            lsd_wl.append(log_spectral_distance_db(f3, p3, lambda f: ar_true_psd(f, ar2_a, 1.0, fs)))
        results["dof_sweep"][str(k)] = {
            "multitaper_lsd_db": float(np.mean(lsd_mt)),
            "bartlett_lsd_db": float(np.mean(lsd_bt)),
            "welch_lsd_db": float(np.mean(lsd_wl)),
        }

    os.makedirs(os.path.join(out_dir, "results"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    with open(os.path.join(out_dir, "results", "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    mnames = list(methods.keys())
    colors = ["#64748b", "#E69F00", "#0072B2", "#009E73"]
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.5), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    ax = axes[0, 0]
    x_pos = np.arange(2)
    w = 0.19
    for i, m in enumerate(mnames):
        vals = [results["regimes"]["ar2_broadband"][m]["lsd_db_mean"], results["regimes"]["ar4_steep_colored"][m]["lsd_db_mean"]]
        errs = [results["regimes"]["ar2_broadband"][m]["lsd_db_std"], results["regimes"]["ar4_steep_colored"][m]["lsd_db_std"]]
        ax.bar(x_pos + (i - 1.5) * w, vals, w, yerr=errs, capsize=3, color=colors[i], label=m, alpha=0.92)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["AR(2) Resonant\nBroadband", "AR(4) Steep\nColored Spectrum"])
    ax.set_ylim(0, 9.6)
    ax.set_ylabel("Log-Spectral Distance (dB)  [Lower = Better]")
    ax.set_title("A. Broadband PSD Accuracy (n=1024, fs=1024 Hz, mean ± 1 SD, 15 seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.2, ncol=2, loc="upper left", frameon=True, framealpha=0.92)

    ax = axes[0, 1]
    for i, m in enumerate(mnames):
        fr, pdb = hdr_traces[m]
        ax.plot(fr, pdb, color=colors[i], lw=1.3 if i == 0 else 1.8, ls="--" if i == 2 else "-", alpha=0.75 if i == 0 else 0.95, label=m)
    ax.axvline(195.0, color="#D55E00", ls=":", lw=1.3, label="Weak Tone (195 Hz, −34.9 dB)")
    ax.set_xlim(120, 230)
    ax.set_ylim(-60, 18)
    ax.set_title("B. High Dynamic Range Leakage (150.37 Hz + 195 Hz, nfft=2048, seed=300)")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("PSD (dB/Hz)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.8, loc="upper right", frameon=True, framealpha=0.92)

    ax = axes[1, 0]
    for i, m in enumerate(mnames):
        fr, pdb = close_traces[m]
        ax.plot(fr, pdb, color=colors[i], lw=1.3 if i == 0 else 1.9, ls="--" if i == 2 else "-", label=m)
    for ft in (120.0, 132.0):
        ax.axvline(ft, color="#D55E00", ls=":", lw=1.1, alpha=0.75)
    ax.set_xlim(105, 150)
    ax.set_ylim(-52, 7)
    ax.set_title("C. Two-Tone Resolution: 120 & 132 Hz (nfft=2048, seed=300)")
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("PSD (dB/Hz)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.0, ncol=2, loc="upper center", frameon=True, framealpha=0.92)

    ax = axes[1, 1]
    ks = [1, 3, 5, 7, 11, 15]
    mt_y = [results["dof_sweep"][str(k)]["multitaper_lsd_db"] for k in ks]
    bt_y = [results["dof_sweep"][str(k)]["bartlett_lsd_db"] for k in ks]
    wl_y = [results["dof_sweep"][str(k)]["welch_lsd_db"] for k in ks]
    ax.plot(ks, mt_y, marker="o", ls="-", lw=2.2, ms=6.5, color=colors[3], zorder=3, label="Sine Multitaper (K tapers)")
    ax.plot(ks, bt_y, marker="s", ls="--", lw=1.9, ms=5.5, color=colors[1], zorder=4, label="Bartlett (M segments)")
    ax.plot(ks, wl_y, marker="^", ls="-.", lw=1.9, ms=5.5, color=colors[2], zorder=5, label="Welch (Hann 50%, ~K segs)")
    ax.set_xticks(ks)
    ax.set_title("D. Bias-Variance Trade-off: AR(2) LSD vs Tapers/Segments (15 seeds)")
    ax.set_xlabel("Number of Orthogonal Tapers K or Segments M")
    ax.set_ylabel("Log-Spectral Distance (dB)  [Lower = Better]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.2, frameon=True, framealpha=0.92)

    fig.suptitle("Spectral PSD Estimators Benchmark (V2): Periodogram vs Bartlett vs Welch vs Sine Multitaper", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(out_dir, "assets", "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P03 V2 benchmark done.")


if __name__ == "__main__":
    run_benchmark(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
