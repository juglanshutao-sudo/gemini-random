#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 51 P12): Welch Overlapped PSD vs Periodogram, Bartlett & DPSS Multitaper."""
import argparse, json, math, os, time
import numpy as np
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5101, 5113))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def ar_true_psd(freqs, a_coeffs, sigma2=1.0, fs=1.0):
    # H(f) = 1 / (1 + sum a_k e^{-j2pi f k})
    w = 2.0 * np.pi * freqs / fs
    denom = np.ones_like(w, dtype=complex)
    for k, ak in enumerate(a_coeffs, start=1):
        denom += ak * np.exp(-1j * w * k)
    # One-sided PSD for real signal on (0, fs/2)
    psd = 2.0 * sigma2 / (fs * (np.abs(denom) ** 2))
    psd[0] *= 0.5; psd[-1] *= 0.5
    return psd

def generate_data(regime, seed, N=1024):
    rng = np.random.default_rng(seed)
    burn = 300
    e = rng.normal(0.0, 1.0, size=N + burn)
    if regime == "R1_Broadband_AR2":
        a = [-1.15, 0.55]
        x = signal.lfilter([1.0], [1.0] + a, e)[burn:]
        return x, a
    elif regime == "R2_RedNoise_AR1":
        a = [-0.95]
        x = signal.lfilter([1.0], [1.0] + a, e)[burn:]
        return x, a
    elif regime == "R3_Close_DualTone":
        t = np.arange(N, dtype=float)
        f1, f2 = 0.200, 0.204  # separation 0.004 Hz = 4.1 bins at N=1024, unresolved at nperseg=128 (df=0.0078)!
        x = np.sin(2*np.pi*f1*t + rng.uniform(0, 2*np.pi)) + np.sin(2*np.pi*f2*t + rng.uniform(0, 2*np.pi)) + rng.normal(0, 0.6, size=N)
        return x, (f1, f2)
    raise ValueError(regime)

def psd_welch(x, nfft=1024):
    f, p = signal.welch(x, fs=1.0, window="hann", nperseg=128, noverlap=64, nfft=nfft, detrend=False)
    return f, p

def psd_bartlett(x, nfft=1024):
    f, p = signal.welch(x, fs=1.0, window="boxcar", nperseg=128, noverlap=0, nfft=nfft, detrend=False)
    return f, p

def psd_periodogram(x, nfft=1024):
    f, p = signal.periodogram(x, fs=1.0, window="hann", nfft=nfft, detrend=False)
    return f, p

def psd_multitaper(x, nfft=1024, nw=4.0, kmax=7):
    tapers = signal.windows.dpss(len(x), nw, Kmax=kmax)
    psds = []
    for w in tapers:
        X = np.fft.rfft(x * w, n=nfft)
        p = (np.abs(X) ** 2) * 2.0
        p[0] *= 0.5; p[-1] *= 0.5
        psds.append(p)
    f = np.fft.rfftfreq(nfft, d=1.0)
    return f, np.mean(psds, axis=0)

def lsd_db(p_est, p_true):
    # Exclude DC and Nyquist edge bins
    pe = np.maximum(p_est[1:-1], 1e-12); pt = np.maximum(p_true[1:-1], 1e-12)
    return float(np.sqrt(np.mean((10.0 * np.log10(pe / pt)) ** 2)))

def dual_tone_err(f, p, true_pair):
    mask = (f >= 0.15) & (f <= 0.25)
    fm = f[mask]; pm = p[mask]
    peaks = []
    for i in range(1, len(pm) - 1):
        if pm[i] > pm[i-1] and pm[i] >= pm[i+1]:
            peaks.append((pm[i], fm[i]))
    peaks.sort(reverse=True)
    if len(peaks) >= 2:
        est = np.sort([peaks[0][1], peaks[1][1]])
    else:
        pk = fm[int(np.argmax(pm))]
        est = np.array([pk, pk])
    return float(np.sqrt(np.mean((est - np.array(true_pair)) ** 2)) * 1000.0)  # mHz

def run_all():
    regimes = ["R1_Broadband_AR2", "R2_RedNoise_AR1", "R3_Close_DualTone"]
    methods = {"Welch": psd_welch, "Periodogram": psd_periodogram, "Bartlett": psd_bartlett, "Multitaper": psd_multitaper}
    summary = {}; floor_c = 0
    for reg in regimes:
        per_m = {m: {"err": [], "ms": []} for m in methods}
        for s in SEEDS:
            x, meta = generate_data(reg, s)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                f, p = fn(x)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                if reg != "R3_Close_DualTone":
                    err = lsd_db(p, ar_true_psd(f, meta))
                else:
                    err = dual_tone_err(f, p, meta)
                if err <= 1e-12: floor_c += 1
                per_m[m]["err"].append(err); per_m[m]["ms"].append(dt_ms)
        summary[reg] = {m: {"mean_err": round(float(np.mean(v["err"])), 3), "std_err": round(float(np.std(v["err"], ddof=1)), 3), "mean_ms": round(float(np.mean(v["ms"])), 3), "raw": v["err"]} for m, v in per_m.items()}
        summary[reg]["t_welch_vs_perio"] = round(paired_t(per_m["Welch"]["err"], per_m["Periodogram"]["err"]), 3)
        summary[reg]["t_welch_vs_bart"] = round(paired_t(per_m["Welch"]["err"], per_m["Bartlett"]["err"]), 3)
        summary[reg]["t_welch_vs_mt"] = round(paired_t(per_m["Welch"]["err"], per_m["Multitaper"]["err"]), 3)

    r1, r2, r3 = summary["R1_Broadband_AR2"], summary["R2_RedNoise_AR1"], summary["R3_Close_DualTone"]
    r1_beats_pb = (r1["t_welch_vs_perio"] < -T_CRIT) and (r1["t_welch_vs_bart"] < -T_CRIT)
    r2_beats_pb = (r2["t_welch_vs_perio"] < -T_CRIT) and (r2["t_welch_vs_bart"] < -T_CRIT)
    r3_welch_loses = (r3["t_welch_vs_perio"] > T_CRIT) and (r3["t_welch_vs_mt"] > T_CRIT)
    if r1_beats_pb and r2_beats_pb and r3_welch_loses:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_beats_pb or r2_beats_pb:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {"project": "welch-vs-periodogram-bartlett-multitaper-psd-lab--gem51w3--p12", "seeds": SEEDS, "df": 11, "t_crit_95": T_CRIT, "verdict": verdict, "floor_censored_count": floor_c, "checks": {"r1_beats_pb": r1_beats_pb, "r2_beats_pb": r2_beats_pb, "r3_welch_loses": r3_welch_loses}, "regimes": clean}
    base = os.path.dirname(os.path.abspath(__file__))
    json.dump(out, open(os.path.join(base, "results.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#ef4444", "#f59e0b", "#10b981"]
    m_names = list(methods.keys())
    ylabels = ["Log-Spectral Dist (dB)", "Log-Spectral Dist (dB)", "Dual-Tone Peak RMSE (mHz)"]
    for ax, reg, yl in zip(axes, regimes, ylabels):
        vals = [clean[reg][m]["mean_err"] for m in m_names]
        errs = [clean[reg][m]["std_err"] for m in m_names]
        bars = ax.bar(range(4), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(4)); ax.set_xticklabels(["Welch", "Periodo-\ngram", "Bartlett", "DPSS\nMultitaper"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold"); ax.set_ylabel(yl); ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(4)); ax.set_ylim(0, ymax * 1.25)
        for b, v in zip(bars, vals): ax.text(b.get_x()+b.get_width()/2, b.get_height()+ymax*0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 51 P12: Welch vs Periodogram, Bartlett & DPSS Multitaper — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92]); plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140); plt.close(fig)
    print("P12:", verdict, out["checks"])
    for reg in regimes: print(" ", reg, {m: clean[reg][m]["mean_err"] for m in m_names})

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--self-test", action="store_true"); ap.parse_args(); run_all()
