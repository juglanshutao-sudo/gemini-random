import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def make_gaussian_psf(size: int, sigma: float) -> np.ndarray:
    if size % 2 == 0:
        raise ValueError("PSF size must be odd for symmetric centering")
    half = size // 2
    x = np.arange(-half, half + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def make_piecewise_signal(n: int = 256) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    sig = np.zeros(n, dtype=np.float64)
    sig[(t >= 0.08) & (t < 0.24)] = 1.2
    sig[(t >= 0.30) & (t < 0.42)] = 2.0
    sig += 1.5 * np.exp(-0.5 * ((t - 0.58) / 0.025) ** 2)
    sig += 0.9 * np.exp(-0.5 * ((t - 0.72) / 0.012) ** 2)
    sig[(t >= 0.80) & (t < 0.92)] = 0.8 + 0.6 * (t[(t >= 0.80) & (t < 0.92)] - 0.80) / 0.12
    return sig + 0.05


def make_smooth_signal(n: int = 256) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    return 1.2 + 0.55 * np.sin(2 * np.pi * 3 * t) + 0.35 * np.cos(2 * np.pi * 7 * t) + 0.2 * np.sin(2 * np.pi * 11 * t)


def circular_psf_fft(psf: np.ndarray, n: int) -> np.ndarray:
    if len(psf) > n:
        raise ValueError("PSF length cannot exceed signal length")
    padded = np.zeros(n, dtype=np.float64)
    half = len(psf) // 2
    padded[: len(psf)] = psf
    padded = np.roll(padded, -half)
    return np.fft.rfft(padded)


def blur_circular(x: np.ndarray, psf: np.ndarray) -> np.ndarray:
    return np.fft.irfft(np.fft.rfft(x) * circular_psf_fft(psf, len(x)), n=len(x))


def deconvolve_wiener(y: np.ndarray, psf: np.ndarray, nsr: float) -> np.ndarray:
    H = circular_psf_fft(psf, len(y))
    Y = np.fft.rfft(y)
    return np.fft.irfft(np.conj(H) * Y / (np.abs(H) ** 2 + max(nsr, 1e-12)), n=len(y))


def deconvolve_tikhonov(y: np.ndarray, psf: np.ndarray, lam: float) -> np.ndarray:
    n = len(y)
    H = circular_psf_fft(psf, n)
    d = np.zeros(n, dtype=np.float64)
    d[0] = -1.0
    d[-1] = 1.0
    D = np.fft.rfft(d)
    denom = np.abs(H) ** 2 + lam * (np.abs(D) ** 2)
    return np.fft.irfft(np.conj(H) * np.fft.rfft(y) / np.maximum(denom, 1e-15), n=n)


def deconvolve_richardson_lucy(y: np.ndarray, psf: np.ndarray, n_iter: int = 35) -> np.ndarray:
    s = float(np.sum(psf))
    if s <= 0.0:
        raise ValueError("PSF sum must be strictly positive")
    psf_norm = psf / s
    n = len(y)
    H = circular_psf_fft(psf_norm, n)
    H_conj = np.conj(H)
    y_pos = np.maximum(y, 1e-8)
    x = np.full(n, float(np.mean(y_pos)), dtype=np.float64)
    for _ in range(n_iter):
        Hx = np.fft.irfft(np.fft.rfft(x) * H, n=n)
        ratio = y_pos / np.maximum(Hx, 1e-10)
        corr = np.fft.irfft(np.fft.rfft(ratio) * H_conj, n=n)
        x = np.maximum(x * corr, 1e-10)
    return x


def soft_threshold(v: np.ndarray, thresh: float) -> np.ndarray:
    return np.sign(v) * np.maximum(np.abs(v) - thresh, 0.0)


def deconvolve_tv_admm(y: np.ndarray, psf: np.ndarray, lam: float, rho: float = 1.5, n_iter: int = 160, tol: float = 1e-4) -> np.ndarray:
    n = len(y)
    H = circular_psf_fft(psf, n)
    d = np.zeros(n, dtype=np.float64)
    d[0] = -1.0
    d[-1] = 1.0
    D = np.fft.rfft(d)
    lhs = np.abs(H) ** 2 + rho * (np.abs(D) ** 2)
    Hty = np.conj(H) * np.fft.rfft(y)
    z = np.zeros(n, dtype=np.float64)
    u = np.zeros(n, dtype=np.float64)
    x = y.copy()
    for _ in range(n_iter):
        rhs = Hty + rho * np.conj(D) * np.fft.rfft(z - u)
        x = np.fft.irfft(rhs / np.maximum(lhs, 1e-15), n=n)
        Dx = np.roll(x, -1) - x
        z_prev = z
        z = soft_threshold(Dx + u, lam / rho)
        r = Dx - z
        u = u + r
        s = rho * (z - z_prev)
        if np.linalg.norm(r) < tol * np.sqrt(n) and np.linalg.norm(s) < tol * np.sqrt(n):
            break
    return x


def psnr(truth: np.ndarray, est: np.ndarray) -> float:
    mse = float(np.mean((truth - est) ** 2))
    if mse <= 1e-15:
        return 99.0
    peak = float(np.max(truth) - np.min(truth))
    return float(10.0 * math.log10((peak ** 2) / mse))


def tv_norm_circular(x: np.ndarray) -> float:
    return float(np.sum(np.abs(np.roll(x, -1) - x)))


def run_benchmark(seeds=(11, 23, 37, 53, 71, 89, 101, 113, 127, 139, 151, 163, 179, 191, 199)):
    piecewise = make_piecewise_signal(256)
    smooth = make_smooth_signal(256)
    regimes = [
        {"name": "piecewise_high_gauss", "sig": piecewise, "noise": "gaussian", "sigma_psf": 3.5, "level": 0.08, "wiener_nsr": 0.025, "tik_lam": 0.12, "rl_iter": 18, "tv_lam": 0.035},
        {"name": "smooth_bandlimited", "sig": smooth, "noise": "gaussian", "sigma_psf": 3.0, "level": 0.05, "wiener_nsr": 0.012, "tik_lam": 0.08, "rl_iter": 25, "tv_lam": 0.018},
        {"name": "poisson_low_photon", "sig": piecewise, "noise": "poisson", "sigma_psf": 2.5, "level": 25.0, "wiener_nsr": 0.06, "tik_lam": 0.30, "rl_iter": 15, "tv_lam": 0.065},
        {"name": "heavy_blur_gauss", "sig": piecewise, "noise": "gaussian", "sigma_psf": 5.0, "level": 0.04, "wiener_nsr": 0.012, "tik_lam": 0.06, "rl_iter": 35, "tv_lam": 0.020},
    ]

    methods = ["Wiener", "Tikhonov-L2", "Richardson-Lucy", "TV-ADMM"]
    results = {}
    sample_curves = {}
    for reg in regimes:
        truth = reg["sig"]
        psf = make_gaussian_psf(31, reg["sigma_psf"])
        clean_blur = blur_circular(truth, psf)
        truth_tv = tv_norm_circular(truth)
        stats = {m: {"psnr": [], "rmse": [], "ms": [], "tv_ratio": []} for m in methods}
        for s_idx, seed in enumerate(seeds):
            rng = np.random.default_rng(seed)
            if reg["noise"] == "gaussian":
                y = clean_blur + rng.normal(0.0, reg["level"], size=len(truth))
            else:
                scale = reg["level"]
                y = rng.poisson(np.maximum(clean_blur * scale, 1e-6)) / scale

            runners = {
                "Wiener": lambda: deconvolve_wiener(y, psf, reg["wiener_nsr"]),
                "Tikhonov-L2": lambda: deconvolve_tikhonov(y, psf, reg["tik_lam"]),
                "Richardson-Lucy": lambda: deconvolve_richardson_lucy(y, psf, reg["rl_iter"]),
                "TV-ADMM": lambda: deconvolve_tv_admm(y, psf, reg["tv_lam"], rho=1.5, n_iter=160, tol=1e-4),
            }
            for m, fn in runners.items():
                t0 = time.perf_counter()
                est = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                stats[m]["psnr"].append(psnr(truth, est))
                stats[m]["rmse"].append(float(np.sqrt(np.mean((truth - est) ** 2))))
                stats[m]["ms"].append(dt_ms)
                stats[m]["tv_ratio"].append(tv_norm_circular(est) / truth_tv)
                if s_idx == 0 and reg["name"] == "piecewise_high_gauss":
                    sample_curves[m] = est
            if s_idx == 0 and reg["name"] == "piecewise_high_gauss":
                sample_curves["Observed"] = y

        results[reg["name"]] = {
            m: {
                "psnr_mean": round(float(np.mean(v["psnr"])), 3),
                "psnr_std": round(float(np.std(v["psnr"])), 3),
                "rmse_mean": round(float(np.mean(v["rmse"])), 5),
                "rmse_std": round(float(np.std(v["rmse"])), 5),
                "runtime_ms": round(float(np.mean(v["ms"])), 3),
                "runtime_median_ms": round(float(np.median(v["ms"])), 3),
                "tv_ratio": round(float(np.mean(v["tv_ratio"])), 3),
            }
            for m, v in stats.items()
        }
    return piecewise, results, sample_curves, list(seeds)


def plot_results(truth: np.ndarray, results: dict, sample_curves: dict, n_seeds: int, out_png: Path):
    # Okabe-Ito colorblind-safe palette
    colors = {"Wiener": "#0072B2", "Tikhonov-L2": "#CC79A7", "Richardson-Lucy": "#E69F00", "TV-ADMM": "#009E73"}
    markers = {"Wiener": "o", "Tikhonov-L2": "s", "Richardson-Lucy": "^", "TV-ADMM": "D"}
    methods = ["Wiener", "Tikhonov-L2", "Richardson-Lucy", "TV-ADMM"]
    reg_names = list(results.keys())
    reg_labels = ["Piecewise\nHigh Gauss", "Smooth\nBandlimited", "Poisson\nLow Photon", "Heavy\nBlur"]

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.8), dpi=150)
    x = np.arange(len(reg_names))
    w = 0.19

    # Panel 1: PSNR (cropped baseline clearly noted)
    for idx, m in enumerate(methods):
        means = [results[r][m]["psnr_mean"] for r in reg_names]
        stds = [results[r][m]["psnr_std"] for r in reg_names]
        axes[0, 0].bar(x + (idx - 1.5) * w, means, width=w, yerr=stds, capsize=2.5, label=m, color=colors[m], alpha=0.92)
    axes[0, 0].set_xticks(x)
    axes[0, 0].set_xticklabels(reg_labels, fontsize=9)
    axes[0, 0].set_ylim(15.0, 33.0)
    axes[0, 0].set_ylabel("PSNR (dB, cropped at 15 dB)")
    axes[0, 0].set_title(f"PSNR Across Signal & Noise Regimes (mean ± 1 SD, n={n_seeds})")
    axes[0, 0].grid(axis="y", alpha=0.3)

    # Panel 2: Circular TV Ratio (1.0 = exact truth variation)
    axes[0, 1].axhline(1.0, color="#111827", ls="--", lw=1.2, zorder=0, label="Ground Truth TV=1.0")
    for idx, m in enumerate(methods):
        tvs = [results[r][m]["tv_ratio"] for r in reg_names]
        axes[0, 1].bar(x + (idx - 1.5) * w, tvs, width=w, color=colors[m], alpha=0.92, label=m)
    axes[0, 1].set_xticks(x)
    axes[0, 1].set_xticklabels(reg_labels, fontsize=9)
    axes[0, 1].set_ylabel("TV(est) / TV(truth)  (1.0 = ideal)")
    axes[0, 1].set_title("Ringing / Over-Smoothing Diagnostic (Circular TV Ratio)")
    axes[0, 1].grid(axis="y", alpha=0.3)

    # Panel 3: All 4 methods on Piecewise High-Noise Recovery
    t = np.linspace(0, 1, len(truth))
    axes[1, 0].plot(t, truth, color="#111827", lw=2.0, label="Ground Truth")
    axes[1, 0].plot(t, sample_curves["Observed"], color="#9ca3af", lw=0.9, ls=":", label="Blurred+Noisy")
    for m, ls in [("Wiener", "-"), ("Tikhonov-L2", "--"), ("Richardson-Lucy", "-"), ("TV-ADMM", "-")]:
        axes[1, 0].plot(t, sample_curves[m], color=colors[m], lw=1.35, ls=ls, alpha=0.9, label=m)
    axes[1, 0].set_xlim(0.24, 0.68)
    axes[1, 0].set_title("Zoomed High-Noise Recovery (Step Edge + Gaussian Peak, seed=11)")
    axes[1, 0].set_xlabel("Normalized Position")
    axes[1, 0].set_ylabel("Amplitude")
    axes[1, 0].grid(alpha=0.3)
    axes[1, 0].legend(fontsize=7.5, loc="upper right", ncol=2)

    # Panel 4: Speed vs Quality Pareto Frontier (zero legend overlap!)
    pts = []
    for m in methods:
        avg_psnr = float(np.mean([results[r][m]["psnr_mean"] for r in reg_names]))
        avg_ms = float(np.mean([results[r][m]["runtime_median_ms"] for r in reg_names]))
        pts.append((avg_ms, avg_psnr, m))
        axes[1, 1].scatter([avg_ms], [avg_psnr], s=140, marker=markers[m], color=colors[m], zorder=4)
    pts.sort(key=lambda z: z[0])
    pareto_x, pareto_y, best_y = [], [], -1e9
    for ms, pval, m in pts:
        if pval > best_y:
            pareto_x.append(ms)
            pareto_y.append(pval)
            best_y = pval
    axes[1, 1].plot(pareto_x, pareto_y, color="#374151", ls="--", lw=1.2, zorder=2, label="Pareto Frontier")
    offsets = {"Wiener": (8, -12), "Tikhonov-L2": (8, 8), "Richardson-Lucy": (8, -4), "TV-ADMM": (-8, -26)}
    ha_map = {"Wiener": "left", "Tikhonov-L2": "left", "Richardson-Lucy": "left", "TV-ADMM": "right"}
    for ms, pval, m in pts:
        axes[1, 1].annotate(f"{m}\n({pval:.2f} dB, {ms:.2f} ms)", (ms, pval),
                            xytext=offsets[m], textcoords="offset points", ha=ha_map[m], fontsize=8, fontweight="bold")
    axes[1, 1].set_xscale("log")
    axes[1, 1].set_xlim(0.03, 12.0)
    axes[1, 1].set_ylim(min(z[1] for z in pts) - 0.8, max(z[1] for z in pts) + 0.9)
    axes[1, 1].set_xlabel("Mean Median Runtime Across Regimes (ms, log scale)")
    axes[1, 1].set_ylabel("Mean PSNR Across All 4 Regimes (dB)")
    axes[1, 1].set_title("Speed vs. Quality Pareto Frontier")
    axes[1, 1].grid(True, which="both", alpha=0.3)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.955), ncol=4, frameon=True, fontsize=9.5)
    fig.suptitle("Signal Deconvolution Benchmark V2: Wiener vs Tikhonov-L2 vs Richardson-Lucy vs TV-ADMM", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.915])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    truth, results, sample_curves, seeds = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"version": "V2", "seeds": seeds, "regimes": results}, f, indent=2)
    plot_results(truth, results, sample_curves, len(seeds), root / "assets" / "benchmark.png")
    print("P01 V2 done")


if __name__ == "__main__":
    main()
