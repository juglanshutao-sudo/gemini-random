"""Multi-regime 1D Signal Denoising Benchmark with validation-tuned hyperparameters."""
import json
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from denoisers import (
    denoise_savgol,
    denoise_butterworth,
    denoise_median,
    denoise_tv1d_condat,
)


def make_signals(n: int = 512):
    t = np.linspace(0.0, 1.0, n)
    smooth_chirp = np.sin(2 * np.pi * (3 * t + 6 * t ** 2)) + 0.4 * np.cos(2 * np.pi * 5 * t)
    step_sig = np.zeros(n)
    step_sig[n // 8 : 3 * n // 8] = 1.6
    step_sig[3 * n // 8 : 5 * n // 8] = -0.8
    step_sig[5 * n // 8 : 7 * n // 8] = 2.0
    step_sig[7 * n // 8 :] = 0.2
    mixed_ecg = (
        0.5 * np.sin(2 * np.pi * 2 * t)
        + 2.2 * np.exp(-((t - 0.28) / 0.014) ** 2)
        - 1.4 * np.exp(-((t - 0.31) / 0.010) ** 2)
        + 1.2 * (t > 0.62).astype(float)
    )
    return t, smooth_chirp, step_sig, mixed_ecg


def add_noise(clean: np.ndarray, regime: str, sigma: float, rng: np.random.Generator) -> np.ndarray:
    y = clean + rng.normal(0.0, sigma, size=len(clean))
    if regime == "smooth_impulsive_spikes":
        idx = rng.choice(len(clean), size=max(1, int(0.08 * len(clean))), replace=False)
        signs = rng.choice([-1.0, 1.0], size=len(idx))
        y[idx] += signs * rng.uniform(3.5, 6.0, size=len(idx))
    return y


def metrics(clean: np.ndarray, noisy: np.ndarray, est: np.ndarray):
    rmse = float(np.sqrt(np.mean((est - clean) ** 2)))
    noise_pow = float(np.mean((noisy - clean) ** 2)) + 1e-12
    err_pow = float(np.mean((est - clean) ** 2)) + 1e-12
    snr_gain_db = float(10.0 * np.log10(noise_pow / err_pow))
    g_clean = np.diff(clean)
    g_est = np.diff(est)
    denom = float(np.linalg.norm(g_clean) * np.linalg.norm(g_est)) + 1e-12
    edge_corr = float(np.dot(g_clean, g_est) / denom)
    return {"rmse": rmse, "snr_gain_db": snr_gain_db, "edge_corr": edge_corr}


def tune_methods(clean: np.ndarray, regime: str, sigma: float, seed: int = 999):
    """Fair validation-seed grid search for each method's single primary smoothing parameter."""
    rng = np.random.default_rng(seed)
    val_y = add_noise(clean, regime, sigma, rng)
    grids = {
        "Savitzky-Golay": [(w,) for w in [11, 17, 25, 35, 45]],
        "Butterworth": [(c,) for c in [0.03, 0.05, 0.08, 0.12, 0.18]],
        "Rolling Median": [(k,) for k in [5, 9, 13, 19, 25]],
        "TV-1D (Condat)": [(l,) for l in [0.15, 0.35, 0.7, 1.2, 2.0]],
    }
    fns = {
        "Savitzky-Golay": lambda y, p: denoise_savgol(y, window=p[0], polyorder=3),
        "Butterworth": lambda y, p: denoise_butterworth(y, cutoff=p[0], order=4),
        "Rolling Median": lambda y, p: denoise_median(y, kernel_size=p[0]),
        "TV-1D (Condat)": lambda y, p: denoise_tv1d_condat(y, lam=p[0]),
    }
    best = {}
    for name, params in grids.items():
        best_rmse, best_p = 1e9, params[0]
        for p in params:
            est = fns[name](val_y, p)
            r = float(np.sqrt(np.mean((est - clean) ** 2)))
            if r < best_rmse:
                best_rmse, best_p = r, p
        best[name] = (fns[name], best_p)
    return best


def run_benchmark(out_dir: str):
    t, smooth_chirp, step_sig, mixed_ecg = make_signals(512)
    regimes = {
        "smooth_chirp_gaussian": (smooth_chirp, 0.30),
        "piecewise_step_gaussian": (step_sig, 0.30),
        "smooth_impulsive_spikes": (smooth_chirp, 0.20),
        "mixed_ecg_like_gaussian": (mixed_ecg, 0.25),
    }
    seeds = list(range(100, 112))
    results = {"regimes": {}, "sigma_sweep": {}, "tuned_params": {}}

    sample_traces = {}
    for rname, (clean, sigma) in regimes.items():
        tuned = tune_methods(clean, rname, sigma)
        results["tuned_params"][rname] = {k: list(v[1]) for k, v in tuned.items()}
        results["regimes"][rname] = {}
        for mname, (fn, param) in tuned.items():
            rmses, snrs, edges, times_ms = [], [], [], []
            for s in seeds:
                rng = np.random.default_rng(s)
                noisy = add_noise(clean, rname, sigma, rng)
                t0 = time.perf_counter()
                est = fn(noisy, param)
                dt = (time.perf_counter() - t0) * 1000.0
                m = metrics(clean, noisy, est)
                rmses.append(m["rmse"])
                snrs.append(m["snr_gain_db"])
                edges.append(m["edge_corr"])
                times_ms.append(dt)
                if s == seeds[0] and rname in ("piecewise_step_gaussian", "smooth_impulsive_spikes"):
                    sample_traces.setdefault(rname, {"clean": clean, "noisy": noisy})[mname] = est
            results["regimes"][rname][mname] = {
                "rmse_mean": float(np.mean(rmses)),
                "rmse_std": float(np.std(rmses)),
                "snr_gain_db_mean": float(np.mean(snrs)),
                "snr_gain_db_std": float(np.std(snrs)),
                "edge_corr_mean": float(np.mean(edges)),
                "time_ms_mean": float(np.mean(times_ms)),
            }

    # Sigma sweep on piecewise step signal
    sigmas = [0.05, 0.15, 0.30, 0.50, 0.80]
    for mname in ["Savitzky-Golay", "Butterworth", "Rolling Median", "TV-1D (Condat)"]:
        results["sigma_sweep"][mname] = []
    for sg in sigmas:
        tuned = tune_methods(step_sig, "piecewise_step_gaussian", sg)
        for mname, (fn, param) in tuned.items():
            vals = []
            for s in seeds[:6]:
                noisy = add_noise(step_sig, "piecewise_step_gaussian", sg, np.random.default_rng(s))
                vals.append(float(np.sqrt(np.mean((fn(noisy, param) - step_sig) ** 2))))
            results["sigma_sweep"][mname].append({"sigma": sg, "rmse": float(np.mean(vals))})

    os.makedirs(os.path.join(out_dir, "results"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)
    with open(os.path.join(out_dir, "results", "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    # Plot 2x2 publication chart
    methods = ["Savitzky-Golay", "Butterworth", "Rolling Median", "TV-1D (Condat)"]
    colors = ["#2563eb", "#059669", "#d97706", "#dc2626"]
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=150)
    fig.patch.set_facecolor("#ffffff")

    # (0,0) SNR Gain grouped bars
    ax = axes[0, 0]
    r_keys = list(regimes.keys())
    r_labels = ["Smooth Chirp\n(Gaussian)", "Piecewise Step\n(Gaussian)", "Smooth Chirp\n(8% Spikes)", "Mixed ECG\n(Gaussian)"]
    x = np.arange(len(r_keys))
    w = 0.19
    for i, m in enumerate(methods):
        means = [results["regimes"][rk][m]["snr_gain_db_mean"] for rk in r_keys]
        stds = [results["regimes"][rk][m]["snr_gain_db_std"] for rk in r_keys]
        ax.bar(x + (i - 1.5) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[i], alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("SNR Gain (dB)  [Higher = Better]")
    ax.set_title("A. SNR Improvement Across 4 Signal/Noise Regimes (12 seeds)")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(fontsize=8.5, ncol=2, loc="upper left")

    # (0,1) Piecewise step trace zoom
    ax = axes[0, 1]
    tr = sample_traces["piecewise_step_gaussian"]
    ax.plot(t, tr["noisy"], color="#cbd5e1", lw=0.8, label="Noisy")
    ax.plot(t, tr["clean"], color="#0f172a", lw=2.0, ls="--", label="Ground Truth")
    ax.plot(t, tr["Butterworth"], color=colors[1], lw=1.4, label="Butterworth (Gibbs ringing)")
    ax.plot(t, tr["TV-1D (Condat)"], color=colors[3], lw=1.7, label="TV-1D (Sharp edges)")
    ax.set_title("B. Piecewise-Step Edge Preservation vs Ringing")
    ax.set_xlabel("Normalized Time t")
    ax.set_ylabel("Amplitude")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    # (1,0) Impulsive spikes trace
    ax = axes[1, 0]
    tr2 = sample_traces["smooth_impulsive_spikes"]
    ax.plot(t, tr2["noisy"], color="#cbd5e1", lw=0.7, label="Noisy (8% spikes)")
    ax.plot(t, tr2["clean"], color="#0f172a", lw=2.0, ls="--", label="Ground Truth")
    ax.plot(t, tr2["Savitzky-Golay"], color=colors[0], lw=1.3, label="Savitzky-Golay")
    ax.plot(t, tr2["Rolling Median"], color=colors[2], lw=1.7, label="Rolling Median")
    ax.set_ylim(-2.5, 2.5)
    ax.set_title("C. Impulsive Spike Immunity (Clipped View)")
    ax.set_xlabel("Normalized Time t")
    ax.set_ylabel("Amplitude")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper right")

    # (1,1) Sigma sweep
    ax = axes[1, 1]
    for i, m in enumerate(methods):
        xs = [pt["sigma"] for pt in results["sigma_sweep"][m]]
        ys = [pt["rmse"] for pt in results["sigma_sweep"][m]]
        ax.plot(xs, ys, marker="o", lw=2.0, color=colors[i], label=m)
    ax.set_title("D. Piecewise-Step RMSE vs Noise Level (sigma)")
    ax.set_xlabel("Gaussian Noise Std (sigma)")
    ax.set_ylabel("RMSE  [Lower = Better]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("1D Signal Denoising Benchmark: Savitzky-Golay vs Butterworth vs Median vs TV-1D", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(out_dir, "assets", "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P01 benchmark done.")


if __name__ == "__main__":
    run_benchmark(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
