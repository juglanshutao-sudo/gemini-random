#!/usr/bin/env python3
"""Exploratory R&D: Haar Wavelet Soft-Thresholding vs DCT Low-Pass, Median Filter, and Savitzky-Golay
for 1D step-signal denoising across 3 signal/noise regimes with randomized non-dyadic step locations (12 seeds, paired t-tests)."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
from scipy.fft import dct, idct
from scipy.signal import medfilt, savgol_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(11301, 11313))
N = 512
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def _assert_pow2(n: int, name: str) -> None:
    if n < 1 or (n & (n - 1)) != 0:
        raise ValueError(f"{name} requires power-of-2 length, got {n}")

def haar_dwt(x: np.ndarray) -> np.ndarray:
    a = x.astype(float).copy()
    n = len(a)
    _assert_pow2(n, "haar_dwt")
    out = np.empty_like(a)
    m = n
    inv_s2 = 1.0 / math.sqrt(2.0)
    while m > 1:
        half = m // 2
        ev = a[:m:2]
        od = a[1:m:2]
        out[half:m] = (ev - od) * inv_s2
        a[:half] = (ev + od) * inv_s2
        m = half
    out[0] = a[0]
    return out

def haar_idwt(c: np.ndarray) -> np.ndarray:
    a = c.astype(float).copy()
    n = len(a)
    _assert_pow2(n, "haar_idwt")
    inv_s2 = 1.0 / math.sqrt(2.0)
    m = 1
    while m < n:
        approx = a[:m].copy()
        detail = a[m:2*m].copy()
        a[0:2*m:2] = (approx + detail) * inv_s2
        a[1:2*m:2] = (approx - detail) * inv_s2
        m *= 2
    return a

def denoise_haar(y: np.ndarray) -> np.ndarray:
    n = len(y)
    c = haar_dwt(y)
    sigma = float(np.median(np.abs(c[n // 2:])) / 0.6745) + 1e-12
    thr = sigma * math.sqrt(2.0 * math.log(n)) * 0.72
    c_thr = c.copy()
    c_thr[8:] = np.sign(c[8:]) * np.maximum(np.abs(c[8:]) - thr, 0.0)
    return haar_idwt(c_thr)

def denoise_dct(y: np.ndarray) -> np.ndarray:
    c = dct(y, norm="ortho")
    c[36:] = 0.0
    return idct(c, norm="ortho")

def denoise_median(y: np.ndarray) -> np.ndarray:
    return medfilt(y, kernel_size=9)

def denoise_savgol(y: np.ndarray) -> np.ndarray:
    return savgol_filter(y, window_length=15, polyorder=3)

def _gen_non_dyadic_step(rng: np.random.Generator) -> np.ndarray:
    clean = np.zeros(N)
    # 7 non-dyadic random breakpoints with >=32 sample spacing to avoid Haar dyadic-grid bias
    cuts = [0]
    for i in range(1, 8):
        base = i * 64
        jitter = int(rng.integers(-15, 16))
        if jitter == 0:
            jitter = 5
        cuts.append(base + jitter)
    cuts.append(N)
    levels = rng.uniform(-2.2, 2.2, size=8)
    for i in range(8):
        clean[cuts[i]:cuts[i + 1]] = levels[i]
    return clean

def gen_pair(regime: str, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    t = np.linspace(0, 1, N, endpoint=False)
    if regime in ("step_gaussian", "step_impulse"):
        clean = _gen_non_dyadic_step(rng)
        if regime == "step_gaussian":
            noisy = clean + rng.normal(0, 0.35, size=N)
        else:
            noisy = clean + rng.normal(0, 0.15, size=N)
            mask = rng.random(N) < 0.10
            noisy[mask] += rng.choice([-6.0, 6.0], size=int(mask.sum()))
    else:  # smooth_chirp_gaussian
        clean = 1.6 * np.sin(2 * np.pi * (2.5 * t + 3.0 * t * t)) + 0.8 * np.cos(2 * np.pi * 4 * t)
        noisy = clean + rng.normal(0, 0.35, size=N)
    return clean, noisy

def paired_t(a: list[float], b: list[float]) -> tuple[float, float, bool]:
    d = np.array(a) - np.array(b)
    mean_d = float(np.mean(d))
    var_d = float(np.var(d, ddof=1))
    if var_d <= 1e-18:
        t_stat = 0.0 if abs(mean_d) <= 1e-12 else math.copysign(999.0, mean_d)
    else:
        t_stat = mean_d / math.sqrt(var_d / len(d))
    return mean_d, t_stat, abs(t_stat) > T_CRIT_11

def main() -> None:
    regimes = ["step_gaussian", "step_impulse", "smooth_chirp_gaussian"]
    methods = {
        "Haar-Soft": denoise_haar,
        "DCT-LowPass": denoise_dct,
        "Median-9": denoise_median,
        "SavGol-15": denoise_savgol,
    }
    raw = {r: {m: [] for m in methods} for r in regimes}
    for r_idx, r in enumerate(regimes):
        for seed in SEEDS:
            rng = np.random.default_rng(seed + r_idx * 1000)
            clean, noisy = gen_pair(r, rng)
            for m, fn in methods.items():
                est = fn(noisy)
                raw[r][m].append(float(np.sqrt(np.mean((clean - est) ** 2))))

    summary = {}
    wins = {}
    for r in regimes:
        means = {m: float(np.mean(raw[r][m])) for m in methods}
        stds = {m: float(np.std(raw[r][m], ddof=1)) for m in methods}
        tests = {}
        haar_best = True
        for base in ("DCT-LowPass", "Median-9", "SavGol-15"):
            md, ts, sig = paired_t(raw[r]["Haar-Soft"], raw[r][base])
            better = bool(md < 0 and sig)
            tests[f"Haar_vs_{base}"] = {"mean_diff_rmse": round(md, 5), "t_stat": round(ts, 2), "significant": sig, "haar_better": better}
            if not better:
                haar_best = False
        wins[r] = haar_best
        summary[r] = {"mean_rmse": {k: round(v, 4) for k, v in means.items()}, "std_rmse": {k: round(v, 4) for k, v in stds.items()}, "paired_t": tests, "haar_best": haar_best}

    if all(wins.values()):
        verdict = "成立"
    elif wins["step_gaussian"] and (not wins["step_impulse"] or not wins["smooth_chirp_gaussian"]):
        verdict = "有条件成立"
    elif any(wins.values()):
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "project": "haar-wavelet-vs-dct-median-savgol-step-denoise-lab--gem113k0--p15",
        "seeds": len(SEEDS),
        "N": N,
        "step_alignment": "non-dyadic randomized breakpoints (jitter in [-15, 15] \\ {0})",
        "t_crit_df11": T_CRIT_11,
        "verdict": verdict,
        "regimes": summary,
    }
    Path(__file__).with_name("results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    m_names = list(methods.keys())
    titles = {
        "step_gaussian": "Regime A: Non-Dyadic Step + Gaussian",
        "step_impulse": "Regime B: Non-Dyadic Step + 10% Impulse",
        "smooth_chirp_gaussian": "Regime C: Smooth Chirp + Gaussian",
    }
    for ax, r in zip(axes, regimes):
        ys = [summary[r]["mean_rmse"][m] for m in m_names]
        es = [summary[r]["std_rmse"][m] for m in m_names]
        bars = ax.bar(m_names, ys, yerr=es, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b", linewidth=0.7)
        ax.set_title(titles[r], fontsize=10.2, fontweight="bold")
        ax.set_ylabel("Denoising RMSE (lower=better)", fontsize=8.5)
        ax.tick_params(axis="x", labelsize=8, rotation=10)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(y + e for y, e in zip(ys, es)) * 1.24 + 0.03
        ax.set_ylim(0, ymax)
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + ymax * 0.025, f"{y:.3f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"P15: Haar Soft-Threshold vs DCT / Median / SavGol (Non-Dyadic Steps, 12 Seeds) — Verdict: {VERDICT_EN[verdict]}", fontsize=11.0, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(Path(__file__).with_name("benchmark_plot.png"), dpi=160)
    plt.close(fig)
    print(f"P15 DONE verdict={verdict} wins={wins}")

if __name__ == "__main__":
    main()
