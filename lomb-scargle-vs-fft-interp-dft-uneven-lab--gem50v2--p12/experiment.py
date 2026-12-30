#!/usr/bin/env python3
"""Exploratory R&D Lab (Batch 50 P12 - V3): Lomb-Scargle vs Linear-FFT, PCHIP-Cubic-FFT & NU-DFT on Unevenly Sampled Signals."""
import argparse, json, math, os, time
import numpy as np
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(5001, 5013))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))) if sd > 1e-15 else 0.0

def generate_signal(regime, seed, f0=3.73, T=10.0, n=160, sigma=0.4):
    rng = np.random.default_rng(seed)
    if regime == "R1_Random_Jitter":
        # Enforce realistic minimum inter-sample spacing >= 0.005s
        pts = np.sort(rng.uniform(0.0, T, size=n * 2))
        keep = [pts[0]]
        for x in pts[1:]:
            if x - keep[-1] >= 0.005:
                keep.append(x)
                if len(keep) == n:
                    break
        t = np.asarray(keep, dtype=float)
    elif regime == "R2_Large_Gap_40pct":
        t1 = np.sort(rng.uniform(0.0, 3.0, size=n // 2))
        t2 = np.sort(rng.uniform(7.0, 10.0, size=n - n // 2))
        t = np.concatenate([t1, t2])
    elif regime == "R3_Uniform_Grid":
        t = np.linspace(0.0, T, n, endpoint=False)
    else:
        raise ValueError(regime)
    y = 1.0 * np.sin(2.0 * np.pi * f0 * t + 0.7) + 0.35 * np.cos(2.0 * np.pi * (f0 * 0.41) * t) + rng.normal(0.0, sigma, size=len(t))
    return t, y, f0

def lomb_scargle_peak(t, y, freqs):
    y0 = y - np.mean(y)
    # Guard against zero frequency
    safe_f = np.where(freqs == 0.0, 1e-12, freqs)
    w = 2.0 * np.pi * safe_f[:, None]
    wt = w * t[None, :]
    sin2 = np.sum(np.sin(2.0 * wt), axis=1)
    cos2 = np.sum(np.cos(2.0 * wt), axis=1)
    tau = np.arctan2(sin2, cos2) / (2.0 * w[:, 0])
    phase = w * (t[None, :] - tau[:, None])
    c = np.cos(phase); s = np.sin(phase)
    p = 0.5 * ((c @ y0) ** 2 / np.maximum(np.sum(c * c, axis=1), 1e-15) +
               (s @ y0) ** 2 / np.maximum(np.sum(s * s, axis=1), 1e-15))
    return float(freqs[int(np.argmax(p))])

def nudft_peak(t, y, freqs):
    y0 = y - np.mean(y)
    w = 2.0 * np.pi * freqs[:, None] * t[None, :]
    re = np.cos(w) @ y0
    im = -np.sin(w) @ y0
    p = re * re + im * im
    return float(freqs[int(np.argmax(p))])

def interp_fft_peak(t, y, kind="linear", n_fft=8192, fmin=0.5, fmax=10.0):
    t_uni = np.linspace(t[0], t[-1], len(t))
    dt = float(t_uni[1] - t_uni[0])
    if kind == "linear":
        yu = np.interp(t_uni, t, y)
    else:
        # Remove any exact duplicate timestamps before PCHIP cubic Hermite interpolation
        tu, idx = np.unique(t, return_index=True)
        pchip = PchipInterpolator(tu, y[idx])
        yu = pchip(t_uni)
    yu = yu - np.mean(yu)
    spec = np.abs(np.fft.rfft(yu, n=n_fft)) ** 2
    ff = np.fft.rfftfreq(n_fft, d=dt)
    mask = (ff >= fmin) & (ff <= fmax)
    ff_m = ff[mask]; sp_m = spec[mask]
    return float(ff_m[int(np.argmax(sp_m))])

def run_all():
    # Equalized resolution: 5000 pts over [0.5, 10.0] => df = 1.90 mHz (matching n_fft=8192 df = 1.94 mHz)
    freqs = np.linspace(0.5, 10.0, 5000)
    regimes = ["R1_Random_Jitter", "R2_Large_Gap_40pct", "R3_Uniform_Grid"]
    methods = {
        "Lomb-Scargle": lambda t, y: lomb_scargle_peak(t, y, freqs),
        "Linear-FFT": lambda t, y: interp_fft_peak(t, y, "linear"),
        "PCHIP-Cubic-FFT": lambda t, y: interp_fft_peak(t, y, "pchip"),
        "NU-DFT": lambda t, y: nudft_peak(t, y, freqs),
    }
    summary = {}
    floor_censored = 0
    for reg in regimes:
        per_m = {m: {"err": [], "ms": []} for m in methods}
        for s in SEEDS:
            t, y, f0 = generate_signal(reg, s)
            for m, fn in methods.items():
                t0 = time.perf_counter()
                fhat = fn(t, y)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                err = abs(fhat - f0)
                if err <= 1e-12:
                    floor_censored += 1
                per_m[m]["err"].append(err)
                per_m[m]["ms"].append(dt_ms)
        summary[reg] = {
            m: {
                "mean_err_hz": round(float(np.mean(v["err"])), 5),
                "std_err_hz": round(float(np.std(v["err"], ddof=1)), 5),
                "mean_ms": round(float(np.mean(v["ms"])), 3),
                "raw_err": v["err"],
            } for m, v in per_m.items()
        }
        summary[reg]["t_ls_vs_lin"] = round(paired_t(per_m["Lomb-Scargle"]["err"], per_m["Linear-FFT"]["err"]), 3)
        summary[reg]["t_ls_vs_cub"] = round(paired_t(per_m["Lomb-Scargle"]["err"], per_m["PCHIP-Cubic-FFT"]["err"]), 3)
        summary[reg]["t_ls_vs_nudft"] = round(paired_t(per_m["Lomb-Scargle"]["err"], per_m["NU-DFT"]["err"]), 3)

    r1 = summary["R1_Random_Jitter"]; r2 = summary["R2_Large_Gap_40pct"]; r3 = summary["R3_Uniform_Grid"]
    r1_beats_lin = (r1["t_ls_vs_lin"] < -T_CRIT)
    r1_beats_cub = (r1["t_ls_vs_cub"] < -T_CRIT)
    r2_beats_lin = (r2["t_ls_vs_lin"] < -T_CRIT)
    r2_beats_cub = (r2["t_ls_vs_cub"] < -T_CRIT)
    r1_ok = r1_beats_lin and r1_beats_cub
    r2_ok = r2_beats_lin and r2_beats_cub
    r3_tie = abs(r3["Lomb-Scargle"]["mean_err_hz"] - r3["Linear-FFT"]["mean_err_hz"]) < 0.01

    if r1_ok and r2_ok and r3_tie:
        verdict = "有条件成立 (CONDITIONALLY SUPPORTED)"
    elif r1_ok or r2_ok:
        verdict = "部分成立 (PARTIALLY SUPPORTED)"
    else:
        verdict = "已否证 (REFUTED)"

    clean = {reg: {k: ({kk: vv for kk, vv in v.items() if kk != "raw_err"} if isinstance(v, dict) else v) for k, v in d.items()} for reg, d in summary.items()}
    out = {
        "project": "lomb-scargle-vs-fft-interp-dft-uneven-lab--gem50v2--p12",
        "version": "V3",
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_95": T_CRIT,
        "grid_step_hz": {"lomb_scargle_nudft": round(float(freqs[1]-freqs[0]), 6), "interp_fft_8192": round(159.0/10.0/8192.0, 6)},
        "verdict": verdict,
        "floor_censored_count": floor_censored,
        "checks": {"r1_beats_lin": r1_beats_lin, "r1_beats_cub": r1_beats_cub, "r2_beats_lin": r2_beats_lin, "r2_beats_cub": r2_beats_cub, "r3_tie": r3_tie},
        "regimes": clean,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))
    colors = ["#2563eb", "#f59e0b", "#ef4444", "#10b981"]
    m_names = list(methods.keys())
    for ax, reg in zip(axes, regimes):
        vals = [clean[reg][m]["mean_err_hz"] * 1000.0 for m in m_names]
        errs = [clean[reg][m]["std_err_hz"] * 1000.0 for m in m_names]
        bars = ax.bar(range(len(m_names)), vals, yerr=errs, capsize=4, color=colors, alpha=0.9)
        ax.set_xticks(range(len(m_names)))
        ax.set_xticklabels(["Lomb-\nScargle", "Linear-\nFFT", "PCHIP-\nFFT", "NU-DFT"], fontsize=8.5)
        ax.set_title(reg.replace("_", " "), fontsize=10, fontweight="bold")
        ax.set_ylabel("Peak Freq Error (mHz)")
        ax.grid(axis="y", alpha=0.3)
        ymax = max(vals[i] + errs[i] for i in range(len(vals)))
        ax.set_ylim(0, max(1.0, ymax * 1.25))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + ymax * 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Batch 50 P12 (V3 Equal-Res): Lomb-Scargle vs Interp-FFT & NU-DFT — {verdict.split('(')[-1].rstrip(')')}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print("P12_V3:", verdict, out["checks"])
    for reg in regimes:
        print(" ", reg, {m: clean[reg][m]["mean_err_hz"]*1000 for m in m_names}, "t_lin=", clean[reg]["t_ls_vs_lin"], "t_cub=", clean[reg]["t_ls_vs_cub"], "t_nu=", clean[reg]["t_ls_vs_nudft"])

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.parse_args()
    run_all()
