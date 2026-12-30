#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 50 P13 - V3): MUSIC DOA vs Capon-MVDR, Bartlett & Spatial-FFT on Uniform Linear Array."""
import argparse, json, math, os, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5001, 5013))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def steering_matrix(M, thetas_deg):
    idx = np.arange(M)[:, None]
    rad = np.deg2rad(thetas_deg)[None, :]
    return np.exp(-1j * np.pi * idx * np.sin(rad))

def generate_ula_data(regime, seed, M=8, K=200):
    rng = np.random.default_rng(seed)
    if regime == "R1_Close_Uncorr_2Src":
        true_deg = np.array([-8.0, 2.0]); snr_db = 12.0; coherent = False
    elif regime == "R2_Coherent_Multipath":
        true_deg = np.array([-8.0, 2.0]); snr_db = 12.0; coherent = True
    elif regime == "R3_Wide_LowSNR":
        true_deg = np.array([-25.0, 20.0]); snr_db = -6.0; coherent = False
    else:
        raise ValueError(regime)
    A = steering_matrix(M, true_deg)
    s1 = (rng.normal(size=K) + 1j * rng.normal(size=K)) / math.sqrt(2.0)
    if coherent:
        s2 = s1 * np.exp(1j * 0.6)
    else:
        s2 = (rng.normal(size=K) + 1j * rng.normal(size=K)) / math.sqrt(2.0)
    S = np.vstack([s1, s2])
    noise_std = 10.0 ** (-snr_db / 20.0)
    N = noise_std * (rng.normal(size=(M, K)) + 1j * rng.normal(size=(M, K))) / math.sqrt(2.0)
    X = A @ S + N
    return X, true_deg

def find_top2_peaks(spec, grid_deg):
    peaks = []
    for i in range(1, len(spec) - 1):
        if spec[i] > spec[i - 1] and spec[i] >= spec[i + 1]:
            peaks.append((spec[i], grid_deg[i]))
    peaks.sort(reverse=True)
    if len(peaks) >= 2:
        return np.sort([peaks[0][1], peaks[1][1]])
    idx = int(np.argmax(spec))
    return np.array([grid_deg[idx], grid_deg[idx]])

def run_music(X, grid_deg, A_grid, n_src=2):
    R = (X @ X.conj().T) / X.shape[1]
    vals, vecs = np.linalg.eigh(R)
    En = vecs[:, :X.shape[0] - n_src]
    proj = En.conj().T @ A_grid
    denom = np.sum(np.abs(proj) ** 2, axis=0)
    spec = 1.0 / np.maximum(denom, 1e-12)
    return find_top2_peaks(spec, grid_deg)

def run_capon(X, grid_deg, A_grid):
    R = (X @ X.conj().T) / X.shape[1] + 1e-3 * np.eye(X.shape[0])
    Rinv = np.linalg.inv(R)
    denom = np.real(np.sum(A_grid.conj() * (Rinv @ A_grid), axis=0))
    spec = 1.0 / np.maximum(denom, 1e-12)
    return find_top2_peaks(spec, grid_deg)

def run_bartlett(X, grid_deg, A_grid):
    R = (X @ X.conj().T) / X.shape[1]
    spec = np.real(np.sum(A_grid.conj() * (R @ A_grid), axis=0))
    return find_top2_peaks(spec, grid_deg)

def run_spatial_fft(X, n_fft=1024):
    # V3: Rectangular window (matching Bartlett), vectorized across snapshots, unified [-60, 60] deg range
    F = np.fft.fftshift(np.fft.fft(X, n=n_fft, axis=0), axes=0)
    spec = np.mean(np.abs(F) ** 2, axis=1)
    freqs = np.fft.fftshift(np.fft.fftfreq(n_fft)) * 2.0  # sin(theta)
    sin_lim = math.sin(math.radians(60.0))
    mask = np.abs(freqs) <= sin_lim
    ang = np.rad2deg(np.arcsin(np.clip(-freqs[mask], -1.0, 1.0)))
    sp = spec[mask]
    order = np.argsort(ang)
    return find_top2_peaks(sp[order], ang[order])

def run_all():
    M = 8
    grid_deg = np.linspace(-60.0, 60.0, 1201)
    A_grid = steering_matrix(M, grid_deg)
    regimes = ["R1_Close_Uncorr_2Src", "R2_Coherent_Multipath", "R3_Wide_LowSNR"]
    methods = {
        "MUSIC": lambda X: run_music(X, grid_deg, A_grid),
        "Capon-MVDR": lambda X: run_capon(X, grid_deg, A_grid),
        "Bartlett": lambda X: run_bartlett(X, grid_deg, A_grid),
        "Spatial-FFT": lambda X: run_spatial_fft(X),
    }
    summary = {}
    floor_censored = 0
    for reg in regimes:
        per_m = {m: {"rmse": [], "ms": []} for m in methods}
        for s in SEEDS:
            X, true_deg = generate_ula_data(reg, s, M=M)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                est = fn(X)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                rmse = float(np.sqrt(np.mean((est - true_deg) ** 2)))
                if rmse <= 1e-12:
                    floor_censored += 1
                per_m[m]["rmse"].append(rmse)
                per_m[m]["ms"].append(dt_ms)
        summary[reg] = {
            m: {
                "mean_rmse_deg": round(float(np.mean(v["rmse"])), 3),
                "std_rmse_deg": round(float(np.std(v["rmse"], ddof=1)), 3),
                "mean_ms": round(float(np.mean(v["ms"])), 3),
                "raw_rmse": v["rmse"],
            } for m, v in per_m.items()
        }
        summary[reg]["t_music_vs_capon"] = round(paired_t(per_m["MUSIC"]["rmse"], per_m["Capon-MVDR"]["rmse"]), 3)
        summary[reg]["t_music_vs_bartlett"] = round(paired_t(per_m["MUSIC"]["rmse"], per_m["Bartlett"]["rmse"]), 3)
        summary[reg]["t_music_vs_fft"] = round(paired_t(per_m["MUSIC"]["rmse"], per_m["Spatial-FFT"]["rmse"]), 3)

    r1 = summary["R1_Close_Uncorr_2Src"]; r2 = summary["R2_Coherent_Multipath"]; r3 = summary["R3_Wide_LowSNR"]
    r1_beats_bart = (r1["t_music_vs_bartlett"] < -T_CRIT)
    r1_beats_fft = (r1["t_music_vs_fft"] < -T_CRIT)
    r1_beats_capon = (r1["t_music_vs_capon"] < -T_CRIT)
    r2_music_degrades = r2["MUSIC"]["mean_rmse_deg"] > 5.0
    if r1_beats_bart and r1_beats_fft and r1_beats_capon and r2_music_degrades:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_beats_bart and r1_beats_fft and r2_music_degrades:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw_rmse"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {
        "project": "music-doa-vs-capon-bartlett-fft-array-lab--gem50v2--p13",
        "version": "V3",
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_95": T_CRIT,
        "verdict": verdict,
        "floor_censored_count": floor_censored,
        "checks": {"r1_beats_bart": r1_beats_bart, "r1_beats_fft": r1_beats_fft, "r1_beats_capon": r1_beats_capon, "r2_music_degrades": r2_music_degrades},
        "regimes": clean,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#10b981", "#f59e0b", "#ef4444"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_rmse_deg"] for m in m_names]
        errs = [clean[reg][m]["std_rmse_deg"] for m in m_names]
        bars = ax.bar(range(len(m_names)), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(len(m_names)))
        ax.set_xticklabels(["MUSIC", "Capon-\nMVDR", "Bartlett", "Spatial-\nFFT"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold")
        ax.set_ylabel("DOA RMSE (deg)")
        ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(len(vals)))
        ax.set_ylim(0, max(0.5, ymax * 1.25))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + ymax * 0.03, f"{v:.2f}°", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 50 P13 (V3 Unified-Range): MUSIC vs Capon, Bartlett & FFT — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print("P13_V3:", verdict, out["checks"])
    for reg in regimes:
        print(" ", reg, {m: (clean[reg][m]["mean_rmse_deg"], clean[reg][m]["mean_ms"]) for m in m_names})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    run_all()
