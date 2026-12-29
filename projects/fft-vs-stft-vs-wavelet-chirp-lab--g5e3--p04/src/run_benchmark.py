"""V2 benchmark: shared [0.15, 1.85]s window, 15 off-grid Monte Carlo bursts, warmed 30-repeat median timing."""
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


def _median_ms(fn, repeats: int = 25) -> float:
    fn()  # warmup
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        ts.append((time.perf_counter() - t0) * 1000.0)
    return float(np.median(ts))


def run():
    fs = 1024.0
    T = 2.0
    n = int(fs * T)
    t = np.arange(n) / fs
    rng = np.random.default_rng(2026)

    f_start, f_end = 30.0, 280.0
    true_f = f_start + (f_end - f_start) * (t / T)
    phase = 2.0 * np.pi * (f_start * t + 0.5 * (f_end - f_start) * (t ** 2) / T)
    cwt_freqs = np.linspace(20.0, 320.0, 120)

    # 10 noise seeds for chirp RMSE on shared [0.15, 1.85]s interior window
    chirp_errs = {"Windowed-FFT": [], "STFT(N=64)": [], "STFT(N=256)": [], "Morlet-CWT": []}
    sample_x = None
    for s in range(10):
        x = np.cos(phase) + 0.25 * rng.normal(size=n)
        if sample_x is None:
            sample_x = x
        ff, fmag = compute_windowed_fft(x, fs)
        peak = float(ff[np.argmax(fmag)])
        m_fft = (t >= 0.15) & (t <= 1.85)
        chirp_errs["Windowed-FFT"].append(float(np.sqrt(np.mean((peak - true_f[m_fft]) ** 2))))

        for nperseg in (64, 256):
            ts, fs_s, mag = compute_stft(x, fs, nperseg=nperseg, hop=8)
            m = (ts >= 0.15) & (ts <= 1.85)
            ridge = track_ridge_freq(mag[:, m], fs_s)
            true_ts = f_start + (f_end - f_start) * (ts[m] / T)
            chirp_errs[f"STFT(N={nperseg})"].append(float(np.sqrt(np.mean((ridge - true_ts) ** 2))))

        tc, fc, mag_c = compute_morlet_cwt(x, fs, cwt_freqs, w0=6.0)
        mc = (tc >= 0.15) & (tc <= 1.85)
        ridge_c = track_ridge_freq(mag_c[:, mc], fc)
        chirp_errs["Morlet-CWT"].append(float(np.sqrt(np.mean((ridge_c - true_f[mc]) ** 2))))

    # 15 Monte Carlo off-grid transient bursts (t0 ~ U(0.85, 1.15), noisy sigma=0.35)
    burst_errs = {"STFT(N=64)": [], "STFT(N=256)": [], "Morlet-CWT": []}
    for _ in range(15):
        t0 = float(rng.uniform(0.85, 1.15))
        env = np.exp(-0.5 * ((t - t0) / 0.008) ** 2)
        xb = env * np.cos(2.0 * np.pi * 180.0 * (t - t0)) + 0.35 * rng.normal(size=n)
        for nperseg in (64, 256):
            tb, fb, mag_b = compute_stft(xb, fs, nperseg=nperseg, hop=8)
            band = (fb >= 150) & (fb <= 210)
            t_est = float(tb[np.argmax(np.max(mag_b[band], axis=0))])
            burst_errs[f"STFT(N={nperseg})"].append(abs(t_est - t0) * 1000.0)
        tcb, fcb, mag_cb = compute_morlet_cwt(xb, fs, cwt_freqs, w0=6.0)
        band_c = (fcb >= 150) & (fcb <= 210)
        t_est_c = float(tcb[np.argmax(np.max(mag_cb[band_c], axis=0))])
        burst_errs["Morlet-CWT"].append(abs(t_est_c - t0) * 1000.0)

    # Warmed 25-repeat median compute_ms
    timings = {
        "Windowed-FFT": _median_ms(lambda: compute_windowed_fft(sample_x, fs)),
        "STFT(N=64)": _median_ms(lambda: compute_stft(sample_x, fs, 64, 8)),
        "STFT(N=256)": _median_ms(lambda: compute_stft(sample_x, fs, 256, 8)),
        "Morlet-CWT": _median_ms(lambda: compute_morlet_cwt(sample_x, fs, cwt_freqs, 6.0), repeats=10),
    }

    rows = []
    for name in ("Windowed-FFT", "STFT(N=64)", "STFT(N=256)", "Morlet-CWT"):
        rows.append({
            "method": name,
            "chirp_rmse_hz_mean": round(float(np.mean(chirp_errs[name])), 2),
            "chirp_rmse_hz_sd": round(float(np.std(chirp_errs[name])), 2),
            "burst_time_err_ms_mean": None if name == "Windowed-FFT" else round(float(np.mean(burst_errs[name])), 2),
            "burst_time_err_ms_sd": None if name == "Windowed-FFT" else round(float(np.std(burst_errs[name])), 2),
            "compute_ms_median": round(timings[name], 3),
        })

    with (OUT / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (OUT / "metrics.json").write_text(json.dumps({"shared_window_s": [0.15, 1.85], "rows": rows}, indent=2), encoding="utf-8")

    # 3-panel plot with dual-axis Panel 3 (Hz vs ms)
    ts256, fs256, mag256 = compute_stft(sample_x, fs, nperseg=256, hop=8)
    tc, fc, mag_c = compute_morlet_cwt(sample_x, fs, cwt_freqs, w0=6.0)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7), dpi=150)
    fmask = fs256 <= 320
    axes[0].pcolormesh(ts256, fs256[fmask], mag256[fmask], shading="auto", cmap="viridis")
    axes[0].plot(t, true_f, "r--", lw=1.2, label="True Chirp")
    axes[0].set_title("STFT (N=256) Chirp Spectrogram")
    axes[0].set_xlabel("Time (s)")
    axes[0].set_ylabel("Frequency (Hz)")
    axes[0].legend(loc="upper left", fontsize=8)

    axes[1].pcolormesh(tc[::4], fc, mag_c[:, ::4], shading="auto", cmap="viridis")
    axes[1].plot(t, true_f, "r--", lw=1.2, label="True Chirp")
    axes[1].set_title("Reflect-Padded Morlet CWT (w0=6)")
    axes[1].set_xlabel("Time (s)")
    axes[1].set_ylabel("Frequency (Hz)")
    axes[1].legend(loc="upper left", fontsize=8)

    m_names = ["STFT(N=64)", "STFT(N=256)", "Morlet-CWT"]
    f_means = [r["chirp_rmse_hz_mean"] for r in rows[1:]]
    f_sds = [r["chirp_rmse_hz_sd"] for r in rows[1:]]
    t_means = [r["burst_time_err_ms_mean"] for r in rows[1:]]
    t_sds = [r["burst_time_err_ms_sd"] for r in rows[1:]]
    x_idx = np.arange(len(m_names))
    ax2 = axes[2]
    ax2_r = ax2.twinx()
    b1 = ax2.bar(x_idx - 0.18, f_means, 0.34, yerr=f_sds, capsize=3, color="#2563eb", label="Chirp Freq RMSE (Hz)")
    b2 = ax2_r.bar(x_idx + 0.18, t_means, 0.34, yerr=t_sds, capsize=3, color="#ea580c", label="Off-Grid Burst Err (ms)")
    ax2.set_xticks(x_idx)
    ax2.set_xticklabels(m_names)
    ax2.set_ylabel("Chirp Freq RMSE (Hz)", color="#2563eb")
    ax2_r.set_ylabel("Burst Time Error (ms)", color="#ea580c")
    ax2.set_title(f"Trade-off (FFT: {rows[0]['chirp_rmse_hz_mean']} Hz, N/A ms)")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend([b1, b2], ["Chirp Freq RMSE (Hz)", "Off-Grid Burst Err (ms)"], loc="upper right", fontsize=8)

    fig.suptitle("Time-Frequency V2: Shared [0.15, 1.85]s Window & 15-Trial Off-Grid Bursts", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "time_freq_bench.png")
    plt.close(fig)
    print("P04 V2 benchmark complete.")


if __name__ == "__main__":
    run()
