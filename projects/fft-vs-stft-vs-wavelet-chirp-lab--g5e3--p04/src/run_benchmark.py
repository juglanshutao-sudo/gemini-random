"""Benchmark Windowed FFT vs STFT(64/256) vs Morlet CWT on chirps and transients."""
from __future__ import annotations
import csv
import json
import pathlib
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from time_freq import compute_windowed_fft, compute_stft, compute_morlet_cwt, track_ridge_freq

OUT = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(parents=True, exist_ok=True)


def run():
    fs = 1024.0
    T = 2.0
    n = int(fs * T)
    t = np.arange(n) / fs
    rng = np.random.default_rng(2026)

    # Signal 1: Linear chirp 30 Hz -> 280 Hz
    f_start, f_end = 30.0, 280.0
    true_f = f_start + (f_end - f_start) * (t / T)
    phase = 2.0 * np.pi * (f_start * t + 0.5 * (f_end - f_start) * (t ** 2) / T)
    x_chirp = np.cos(phase) + 0.2 * rng.normal(size=n)

    # Signal 2: Localized transient burst at t0 = 1.000 s (180 Hz Gaussian-enveloped)
    t0 = 1.0
    env = np.exp(-0.5 * ((t - t0) / 0.008) ** 2)
    x_burst = env * np.cos(2.0 * np.pi * 180.0 * (t - t0)) + 0.15 * rng.normal(size=n)

    cwt_freqs = np.linspace(20.0, 320.0, 120)
    rows = []

    # Measure FFT (cannot localize time, so uses constant peak freq & global midpoint)
    t_s = time.perf_counter()
    ff, fmag = compute_windowed_fft(x_chirp, fs)
    fft_ms = (time.perf_counter() - t_s) * 1000.0
    fft_peak = float(ff[np.argmax(fmag)])
    fft_freq_rmse = float(np.sqrt(np.mean((fft_peak - true_f) ** 2)))
    rows.append({
        "method": "Windowed-FFT",
        "chirp_freq_rmse_hz": round(fft_freq_rmse, 2),
        "burst_time_err_ms": 1000.0,  # no temporal resolution
        "compute_ms": round(fft_ms, 2),
    })

    # STFT(64) and STFT(256)
    stft_cache = {}
    for nperseg in (64, 256):
        t_s = time.perf_counter()
        ts, fs_s, mag = compute_stft(x_chirp, fs, nperseg=nperseg, hop=8)
        ms = (time.perf_counter() - t_s) * 1000.0
        ridge = track_ridge_freq(mag, fs_s)
        true_at_ts = f_start + (f_end - f_start) * (ts / T)
        rmse = float(np.sqrt(np.mean((ridge - true_at_ts) ** 2)))

        tb, fb, mag_b = compute_stft(x_burst, fs, nperseg=nperseg, hop=8)
        # Peak energy time in 150-210 Hz band
        band = (fb >= 150) & (fb <= 210)
        b_energy = np.max(mag_b[band], axis=0)
        t_est = float(tb[np.argmax(b_energy)])
        t_err_ms = abs(t_est - t0) * 1000.0

        rows.append({
            "method": f"STFT(N={nperseg})",
            "chirp_freq_rmse_hz": round(rmse, 2),
            "burst_time_err_ms": round(t_err_ms, 2),
            "compute_ms": round(ms, 2),
        })
        stft_cache[nperseg] = (ts, fs_s, mag)

    # Morlet CWT
    t_s = time.perf_counter()
    tc, fc, mag_c = compute_morlet_cwt(x_chirp, fs, cwt_freqs, w0=6.0)
    cwt_ms = (time.perf_counter() - t_s) * 1000.0
    ridge_c = track_ridge_freq(mag_c, fc)
    # Trim 0.05s edge cone of influence
    mask = (tc >= 0.05) & (tc <= T - 0.05)
    cwt_rmse = float(np.sqrt(np.mean((ridge_c[mask] - true_f[mask]) ** 2)))

    tcb, fcb, mag_cb = compute_morlet_cwt(x_burst, fs, cwt_freqs, w0=6.0)
    band_c = (fcb >= 150) & (fcb <= 210)
    t_est_c = float(tcb[np.argmax(np.max(mag_cb[band_c], axis=0))])
    cwt_terr = abs(t_est_c - t0) * 1000.0

    rows.append({
        "method": "Morlet-CWT",
        "chirp_freq_rmse_hz": round(cwt_rmse, 2),
        "burst_time_err_ms": round(cwt_terr, 2),
        "compute_ms": round(cwt_ms, 2),
    })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")

    # 3-panel plot: STFT(256) spectrogram, Morlet CWT scalogram, and Trade-off bar comparison
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), dpi=150)
    ts256, fs256, mag256 = stft_cache[256]
    fmask = fs256 <= 320
    axes[0].pcolormesh(ts256, fs256[fmask], mag256[fmask], shading="auto", cmap="viridis")
    axes[0].plot(t, true_f, "r--", lw=1.2, label="True Chirp")
    axes[0].set_title("STFT (N=256) Chirp Spectrogram")
    axes[0].set_xlabel("Time (s)")
    axes[0].set_ylabel("Frequency (Hz)")
    axes[0].legend(loc="upper left")

    axes[1].pcolormesh(tc[::4], fc, mag_c[:, ::4], shading="auto", cmap="viridis")
    axes[1].plot(t, true_f, "r--", lw=1.2, label="True Chirp")
    axes[1].set_title("Morlet CWT (w0=6) Scalogram")
    axes[1].set_xlabel("Time (s)")
    axes[1].set_ylabel("Frequency (Hz)")
    axes[1].legend(loc="upper left")

    m_names = [r["method"] for r in rows[1:]]
    f_errs = [r["chirp_freq_rmse_hz"] for r in rows[1:]]
    t_errs = [r["burst_time_err_ms"] for r in rows[1:]]
    x_idx = np.arange(len(m_names))
    axes[2].bar(x_idx - 0.18, f_errs, 0.35, color="#2563eb", label="Chirp Freq RMSE (Hz)")
    axes[2].bar(x_idx + 0.18, t_errs, 0.35, color="#ea580c", label="Burst Time Error (ms)")
    axes[2].set_xticks(x_idx)
    axes[2].set_xticklabels(m_names)
    axes[2].set_title("Time-Frequency Uncertainty Trade-off")
    axes[2].set_ylabel("Error (Lower Better)")
    axes[2].grid(True, axis="y", alpha=0.3)
    axes[2].legend()

    fig.suptitle("Time-Frequency Analysis: Windowed FFT vs STFT vs Morlet CWT", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "time_freq_bench.png")
    plt.close(fig)
    print("P04 benchmark complete.")


if __name__ == "__main__":
    run()
