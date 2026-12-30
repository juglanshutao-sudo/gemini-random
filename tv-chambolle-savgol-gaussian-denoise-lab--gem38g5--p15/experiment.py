#!/usr/bin/env python3
"""Batch 38 P15: 1D Step-Edge Signal Denoising (TV-Chambolle vs Median vs Savitzky-Golay vs Gaussian)."""
import argparse, json, math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(3801, 3813))
T_CRIT = 2.201

def tv_denoise_1d_chambolle(y, lam=1.2, iters=120, tau=0.24):
    # Dual projection for min_x 0.5||x-y||^2 + lam * ||Dx||_1
    n = len(y)
    p = np.zeros(n - 1)
    for _ in range(iters):
        # div(p)
        div_p = np.zeros(n)
        div_p[0] = -p[0]
        div_p[1:-1] = p[:-1] - p[1:]
        div_p[-1] = p[-1]
        u = y - lam * div_p
        grad_u = u[1:] - u[:-1]
        p = (p + tau * grad_u) / (1.0 + tau * np.abs(grad_u))
    div_p = np.zeros(n)
    div_p[0] = -p[0]; div_p[1:-1] = p[:-1] - p[1:]; div_p[-1] = p[-1]
    return y - lam * div_p

def gaussian_filter_1d(y, sigma=2.0):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= np.sum(k)
    return np.convolve(np.pad(y, r, mode="edge"), k, mode="valid")

def median_filter_1d(y, win=7):
    r = win // 2
    yp = np.pad(y, r, mode="edge")
    return np.array([np.median(yp[i:i + win]) for i in range(len(y))])

def savgol_filter_1d(y, win=11, poly=2):
    r = win // 2
    x = np.arange(-r, r + 1, dtype=float)
    V = np.vander(x, poly + 1, increasing=True)
    coeffs = np.linalg.pinv(V)[0]
    yp = np.pad(y, r, mode="edge")
    return np.convolve(yp, coeffs[::-1], mode="valid")

def paired_t(a, b):
    d = np.asarray(a, float) - np.asarray(b, float)
    sd = float(np.std(d, ddof=1))
    return (0.0 if sd < 1e-12 else float(np.mean(d) / (sd / math.sqrt(len(d))))), float(np.mean(d))

def self_test():
    x = np.concatenate([np.zeros(40), np.ones(40) * 3.0])
    y = x + np.random.default_rng(0).normal(0, 0.3, size=80)
    assert np.sqrt(np.mean((tv_denoise_1d_chambolle(y, 1.0) - x)**2)) < np.sqrt(np.mean((y - x)**2))
    print("[PASS] P15 1D TV-Chambolle denoising self-test")

def run_benchmark():
    out_dir = Path(__file__).parent
    methods = ["Gaussian", "Savitzky-Golay", "Median-7", "TV-Chambolle"]
    rmses = {m: [] for m in methods}
    edge_errs = {m: [] for m in methods}
    n = 320
    clean = np.zeros(n)
    clean[50:110] = 2.5
    clean[110:175] = -1.5
    clean[175:245] = 3.2
    clean[245:290] = 0.8
    edge_mask = np.zeros(n, dtype=bool)
    for ep in (50, 110, 175, 245, 290):
        edge_mask[max(0, ep-3):min(n, ep+3)] = True

    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        y = clean + rng.normal(0.0, 0.45, size=n)
        preds = {
            "Gaussian": gaussian_filter_1d(y, sigma=2.2),
            "Savitzky-Golay": savgol_filter_1d(y, win=11, poly=2),
            "Median-7": median_filter_1d(y, win=7),
            "TV-Chambolle": tv_denoise_1d_chambolle(y, lam=1.25, iters=160),
        }
        for m in methods:
            rmses[m].append(float(np.sqrt(np.mean((preds[m] - clean) ** 2))))
            edge_errs[m].append(float(np.sqrt(np.mean((preds[m][edge_mask] - clean[edge_mask]) ** 2))))

    t_tv_med, d_tv_med = paired_t(rmses["TV-Chambolle"], rmses["Median-7"])
    t_tv_sg, d_tv_sg = paired_t(rmses["TV-Chambolle"], rmses["Savitzky-Golay"])
    t_tv_gau, d_tv_gau = paired_t(rmses["TV-Chambolle"], rmses["Gaussian"])
    t_tv_med_e, d_tv_med_e = paired_t(edge_errs["TV-Chambolle"], edge_errs["Median-7"])
    t_tv_sg_e, d_tv_sg_e = paired_t(edge_errs["TV-Chambolle"], edge_errs["Savitzky-Golay"])
    t_tv_gau_e, d_tv_gau_e = paired_t(edge_errs["TV-Chambolle"], edge_errs["Gaussian"])

    # H1: TV-Chambolle achieves significantly lower global RMSE AND edge-zone RMSE than Median-7, Savitzky-Golay, and Gaussian
    if t_tv_med < -T_CRIT and t_tv_sg < -T_CRIT and t_tv_gau < -T_CRIT and t_tv_med_e < -T_CRIT and t_tv_sg_e < -T_CRIT and t_tv_gau_e < -T_CRIT:
        verdict, verdict_en = "成立", "SUPPORTED"
    elif t_tv_med < -T_CRIT and t_tv_sg < -T_CRIT and t_tv_gau < -T_CRIT:
        verdict, verdict_en = "部分成立", "PARTIAL"
    elif t_tv_gau < -T_CRIT:
        verdict, verdict_en = "有条件成立", "CONDITIONAL"
    else:
        verdict, verdict_en = "已否证", "FALSIFIED"

    summary = {
        "batch_id": "20261231-gem-38g5",
        "slot": "P15",
        "seeds": SEEDS,
        "mean_global_rmse": {m: round(float(np.mean(rmses[m])), 4) for m in methods},
        "mean_edge_rmse": {m: round(float(np.mean(edge_errs[m])), 4) for m in methods},
        "paired_t": {
            "TV_vs_Median_global": {"t": round(t_tv_med, 3), "mean_diff": round(d_tv_med, 4)},
            "TV_vs_SavGol_global": {"t": round(t_tv_sg, 3), "mean_diff": round(d_tv_sg, 4)},
            "TV_vs_Gaussian_global": {"t": round(t_tv_gau, 3), "mean_diff": round(d_tv_gau, 4)},
            "TV_vs_Median_edge": {"t": round(t_tv_med_e, 3), "mean_diff": round(d_tv_med_e, 4)},
            "TV_vs_SavGol_edge": {"t": round(t_tv_sg_e, 3), "mean_diff": round(d_tv_sg_e, 4)},
            "TV_vs_Gaussian_edge": {"t": round(t_tv_gau_e, 3), "mean_diff": round(d_tv_gau_e, 4)},
        },
        "verdict": verdict,
        "verdict_en": verdict_en,
    }
    (out_dir / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4), dpi=130)
    colors = ["#6e7681", "#ffa657", "#58a6ff", "#3fb950"]
    for ax, data, title in [
        (axes[0], rmses, "Global Signal RMSE (lower=better)"),
        (axes[1], edge_errs, "Step-Edge Zone RMSE (lower=better)"),
    ]:
        ms = [np.mean(data[m]) for m in methods]
        ss = [np.std(data[m], ddof=1) for m in methods]
        bars = ax.bar(methods, ms, yerr=ss, capsize=4, color=colors)
        top = max(m + s for m, s in zip(ms, ss))
        ax.set_ylim(0, top * 1.26)
        for b_bar, val, err in zip(bars, ms, ss):
            ax.text(b_bar.get_x() + b_bar.get_width()/2, val + err + top * 0.035, f"{val:.3f}", ha="center", va="bottom", fontsize=8.5)
        ax.set_title(title, fontsize=10)
        ax.tick_params(axis="x", labelsize=8.5)
        ax.grid(axis="y", alpha=0.25)
    fig.suptitle(f"P15 1D Piecewise-Constant Denoising (Verdict: {verdict_en})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig(out_dir / "benchmark_plot.png", dpi=130)
    plt.close(fig)
    print(json.dumps(summary, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test: self_test()
    else: run_benchmark()
