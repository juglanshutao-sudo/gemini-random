#!/usr/bin/env python3
"""P13 Exploratory R&D: SavGol, MovingAvg, EMA, and Median denoising under Gaussian vs Impulse noise (12 seeds)."""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3601, 3613))
T_CRIT = 2.201

def paired_t(a, b):
    d = np.array(a, dtype=float) - np.array(b, dtype=float)
    sd = np.std(d, ddof=1)
    if sd < 1e-12:
        return 0.0, float(np.mean(d))
    return float(np.mean(d) / (sd / math.sqrt(len(d)))), float(np.mean(d))

def clean_signal(n=240):
    t = np.linspace(0, 4 * math.pi, n)
    return np.sin(t) + 0.55 * np.sin(3.2 * t + 0.4) + 0.25 * np.cos(6.0 * t)

def moving_avg(x, w=7):
    pad = w // 2
    xp = np.pad(x, pad, mode="edge")
    return np.convolve(xp, np.ones(w) / w, mode="valid")

def ema_filter(x, alpha=0.32):
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out

def median_filter(x, w=7):
    pad = w // 2
    xp = np.pad(x, pad, mode="edge")
    return np.array([np.median(xp[i:i+w]) for i in range(len(x))])

def savgol_filter(x, w=7, deg=3):
    pad = w // 2
    xp = np.pad(x, pad, mode="edge")
    u = np.arange(-pad, pad + 1, dtype=float)
    V = np.vstack([u**k for k in range(deg + 1)]).T
    coeffs = np.linalg.pinv(V)[0]
    return np.array([float(coeffs @ xp[i:i+w]) for i in range(len(x))])

def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))

def run_benchmark():
    out_dir = Path(__file__).parent
    y_true = clean_signal(240)
    methods = ["MovingAvg", "EMA", "Median", "SavGol"]
    rmse_gauss = {m: [] for m in methods}
    rmse_imp = {m: [] for m in methods}

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        yg = y_true + rng.normal(0, 0.22, size=len(y_true))
        yi = yg.copy()
        sp = rng.random(len(y_true)) < 0.06
        yi[sp] += rng.choice([-3.5, 3.5], size=int(sp.sum()))
        for name, fn in [
            ("MovingAvg", moving_avg),
            ("EMA", ema_filter),
            ("Median", median_filter),
            ("SavGol", savgol_filter),
        ]:
            rmse_gauss[name].append(rmse(fn(yg), y_true))
            rmse_imp[name].append(rmse(fn(yi), y_true))

    t_sg_ma_g, d_sg_ma_g = paired_t(rmse_gauss["SavGol"], rmse_gauss["MovingAvg"])
    t_sg_med_i, d_sg_med_i = paired_t(rmse_imp["SavGol"], rmse_imp["Median"])
    sg_wins_g = t_sg_ma_g < -T_CRIT
    med_wins_i = t_sg_med_i > T_CRIT
    verdict = "有条件成立" if (sg_wins_g and med_wins_i) else ("部分成立" if (sg_wins_g or med_wins_i) else "已否证")

    summary = {
        "batch_id": "20261231-gem-36e3",
        "slot": "P13",
        "seeds": SEEDS,
        "gaussian_rmse_mean": {m: round(float(np.mean(rmse_gauss[m])), 4) for m in methods},
        "impulse_rmse_mean": {m: round(float(np.mean(rmse_imp[m])), 4) for m in methods},
        "paired_t": {
            "SavGol_vs_MovingAvg_gauss": {"t": round(t_sg_ma_g, 3), "mean_diff": round(d_sg_ma_g, 4)},
            "SavGol_vs_Median_impulse": {"t": round(t_sg_med_i, 3), "mean_diff": round(d_sg_med_i, 4)},
        },
        "verdict": verdict,
        "verdict_en": "CONDITIONAL" if verdict == "有条件成立" else ("PARTIAL" if verdict == "部分成立" else "FALSIFIED"),
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#ffa657", "#d2a8ff", "#3fb950"]
    for ax, data, title in [
        (axes[0], rmse_gauss, "Gaussian Noise RMSE (lower=better)"),
        (axes[1], rmse_imp, "Gaussian + 6% Impulse Spikes RMSE"),
    ]:
        ms = [np.mean(data[m]) for m in methods]
        ss = [np.std(data[m], ddof=1) for m in methods]
        bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
        top = max(m + s for m, s in zip(ms, ss))
        ax.set_ylim(0, top * 1.28)
        for b_bar, val, err in zip(bars, ms, ss):
            ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top*0.04, f"{val:.3f}", ha="center", va="bottom", fontsize=9)
        ax.set_title(title, fontsize=10)
        ax.set_ylabel("RMSE")
        ax.grid(axis="y", alpha=0.25)

    fig.suptitle(f"P13 Signal Denoising Regime Crossover (Verdict: {summary['verdict_en']})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        y = clean_signal(64)
        for fn in (moving_avg, ema_filter, median_filter, savgol_filter):
            out = fn(y)
            assert out.shape == y.shape and np.all(np.isfinite(out))
        print("[PASS] P13 denoising self-test")
        sys.exit(0)
    run_benchmark()
