import json, math, time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def make_gaussian_psf(size: int, sigma: float) -> np.ndarray:
    half = size // 2
    x = np.arange(-half, half + 1, dtype=np.float64)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    return k / k.sum()


def make_test_signal(n: int = 256) -> np.ndarray:
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    sig = np.zeros(n, dtype=np.float64)
    sig[(t >= 0.08) & (t < 0.24)] = 1.2
    sig[(t >= 0.30) & (t < 0.42)] = 2.0
    sig += 1.5 * np.exp(-0.5 * ((t - 0.58) / 0.025) ** 2)
    sig += 0.9 * np.exp(-0.5 * ((t - 0.72) / 0.012) ** 2)
    sig[(t >= 0.80) & (t < 0.92)] = 0.8 + 0.6 * (t[(t >= 0.80) & (t < 0.92)] - 0.80) / 0.12
    return sig + 0.05  # strictly positive for Richardson-Lucy


def circular_psf_fft(psf: np.ndarray, n: int) -> np.ndarray:
    padded = np.zeros(n, dtype=np.float64)
    half = len(psf) // 2
    padded[: len(psf)] = psf
    padded = np.roll(padded, -half)
    return np.fft.rfft(padded)


def blur_circular(x: np.ndarray, psf: np.ndarray) -> np.ndarray:
    H = circular_psf_fft(psf, len(x))
    return np.fft.irfft(np.fft.rfft(x) * H, n=len(x))


def deconvolve_wiener(y: np.ndarray, psf: np.ndarray, nsr: float) -> np.ndarray:
    H = circular_psf_fft(psf, len(y))
    Y = np.fft.rfft(y)
    denom = np.abs(H) ** 2 + max(nsr, 1e-12)
    return np.fft.irfft(np.conj(H) * Y / denom, n=len(y))


def deconvolve_tikhonov(y: np.ndarray, psf: np.ndarray, lam: float) -> np.ndarray:
    n = len(y)
    H = circular_psf_fft(psf, n)
    # 1st-order circular difference operator D: (Dx)_i = x_{i+1} - x_i
    d = np.zeros(n, dtype=np.float64)
    d[0] = -1.0
    d[-1] = 1.0
    D = np.fft.rfft(d)
    Y = np.fft.rfft(y)
    denom = np.abs(H) ** 2 + lam * (np.abs(D) ** 2)
    return np.fft.irfft(np.conj(H) * Y / np.maximum(denom, 1e-15), n=n)


def deconvolve_richardson_lucy(y: np.ndarray, psf: np.ndarray, n_iter: int = 40) -> np.ndarray:
    n = len(y)
    H = circular_psf_fft(psf, n)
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


def deconvolve_tv_admm(y: np.ndarray, psf: np.ndarray, lam: float, rho: float = 1.0, n_iter: int = 120) -> np.ndarray:
    n = len(y)
    H = circular_psf_fft(psf, n)
    d = np.zeros(n, dtype=np.float64)
    d[0] = -1.0
    d[-1] = 1.0
    D = np.fft.rfft(d)
    Y = np.fft.rfft(y)
    lhs = np.abs(H) ** 2 + rho * (np.abs(D) ** 2)
    Hty = np.conj(H) * Y
    z = np.zeros(n, dtype=np.float64)
    u = np.zeros(n, dtype=np.float64)
    x = y.copy()
    for _ in range(n_iter):
        rhs = Hty + rho * np.conj(D) * np.fft.rfft(z - u)
        x = np.fft.irfft(rhs / np.maximum(lhs, 1e-15), n=n)
        Dx = np.roll(x, -1) - x
        z = soft_threshold(Dx + u, lam / rho)
        u = u + Dx - z
    return x


def psnr(truth: np.ndarray, est: np.ndarray) -> float:
    mse = float(np.mean((truth - est) ** 2))
    if mse <= 1e-15:
        return 99.0
    peak = float(np.max(truth) - np.min(truth))
    return float(10.0 * math.log10((peak ** 2) / mse))


def tv_norm(x: np.ndarray) -> float:
    return float(np.sum(np.abs(np.diff(x))))


def run_benchmark(seeds=(11, 23, 37, 53, 71)):
    truth = make_test_signal(256)
    regimes = [
        {"name": "gauss_low_noise", "noise": "gaussian", "sigma_psf": 2.5, "level": 0.02, "wiener_nsr": 0.002, "tik_lam": 0.015, "rl_iter": 45, "tv_lam": 0.008},
        {"name": "gauss_high_noise", "noise": "gaussian", "sigma_psf": 3.5, "level": 0.08, "wiener_nsr": 0.025, "tik_lam": 0.12, "rl_iter": 18, "tv_lam": 0.035},
        {"name": "poisson_photons", "noise": "poisson", "sigma_psf": 2.5, "level": 120.0, "wiener_nsr": 0.018, "tik_lam": 0.08, "rl_iter": 25, "tv_lam": 0.025},
        {"name": "heavy_blur_gauss", "noise": "gaussian", "sigma_psf": 5.0, "level": 0.04, "wiener_nsr": 0.012, "tik_lam": 0.06, "rl_iter": 35, "tv_lam": 0.020},
    ]

    results = {}
    sample_curves = {}
    for reg in regimes:
        psf = make_gaussian_psf(31, reg["sigma_psf"])
        clean_blur = blur_circular(truth, psf)
        methods = ["Wiener", "Tikhonov-L2", "Richardson-Lucy", "TV-ADMM"]
        stats = {m: {"psnr": [], "rmse": [], "ms": [], "tv_ratio": []} for m in methods}
        truth_tv = tv_norm(truth)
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
                "TV-ADMM": lambda: deconvolve_tv_admm(y, psf, reg["tv_lam"], rho=1.5, n_iter=140),
            }
            for m, fn in runners.items():
                t0 = time.perf_counter()
                est = fn()
                dt_ms = (time.perf_counter() - t0) * 1000.0
                stats[m]["psnr"].append(psnr(truth, est))
                stats[m]["rmse"].append(float(np.sqrt(np.mean((truth - est) ** 2))))
                stats[m]["ms"].append(dt_ms)
                stats[m]["tv_ratio"].append(tv_norm(est) / truth_tv)
                if s_idx == 0 and reg["name"] == "gauss_high_noise":
                    sample_curves[m] = est
            if s_idx == 0 and reg["name"] == "gauss_high_noise":
                sample_curves["Observed"] = y

        results[reg["name"]] = {
            m: {
                "psnr_mean": round(float(np.mean(v["psnr"])), 3),
                "psnr_std": round(float(np.std(v["psnr"])), 3),
                "rmse_mean": round(float(np.mean(v["rmse"])), 5),
                "runtime_ms": round(float(np.mean(v["ms"])), 3),
                "tv_ratio": round(float(np.mean(v["tv_ratio"])), 3),
            }
            for m, v in stats.items()
        }

    return truth, results, sample_curves


def plot_results(truth: np.ndarray, results: dict, sample_curves: dict, out_png: Path):
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.0), dpi=150)
    methods = ["Wiener", "Tikhonov-L2", "Richardson-Lucy", "TV-ADMM"]
    colors = {"Wiener": "#2563eb", "Tikhonov-L2": "#7c3aed", "Richardson-Lucy": "#d97706", "TV-ADMM": "#059669"}

    # Panel 1: PSNR across regimes
    reg_names = list(results.keys())
    x = np.arange(len(reg_names))
    w = 0.19
    for idx, m in enumerate(methods):
        means = [results[r][m]["psnr_mean"] for r in reg_names]
        stds = [results[r][m]["psnr_std"] for r in reg_names]
        axes[0].bar(x + (idx - 1.5) * w, means, width=w, yerr=stds, capsize=3, label=m, color=colors[m], alpha=0.9)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Gauss\nLow", "Gauss\nHigh", "Poisson\nPhotons", "Heavy\nBlur"], fontsize=9)
    axes[0].set_ylabel("PSNR (dB) — higher is better")
    axes[0].set_title("Deconvolution PSNR Across Regimes (5 seeds)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8, loc="lower left")

    # Panel 2: Signal recovery on gauss_high_noise
    t = np.linspace(0, 1, len(truth))
    axes[1].plot(t, truth, color="#111827", lw=2.0, label="Ground Truth")
    axes[1].plot(t, sample_curves["Observed"], color="#9ca3af", lw=1.0, ls=":", label="Blurred+Noisy")
    for m in ["Wiener", "Richardson-Lucy", "TV-ADMM"]:
        axes[1].plot(t, sample_curves[m], color=colors[m], lw=1.3, alpha=0.88, label=m)
    axes[1].set_title("High-Noise Recovery (Piecewise + Peaks)")
    axes[1].set_xlabel("Normalized Position")
    axes[1].set_ylabel("Amplitude")
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=7.5, loc="upper right")

    # Panel 3: Accuracy vs Runtime tradeoff (mean across all 4 regimes)
    for m in methods:
        avg_psnr = float(np.mean([results[r][m]["psnr_mean"] for r in reg_names]))
        avg_ms = float(np.mean([results[r][m]["runtime_ms"] for r in reg_names]))
        axes[2].scatter([avg_ms], [avg_psnr], s=140, color=colors[m], label=f"{m} ({avg_psnr:.1f} dB, {avg_ms:.2f} ms)")
        axes[2].annotate(m, (avg_ms, avg_psnr), xytext=(6, 4), textcoords="offset points", fontsize=8.5, fontweight="bold")
    axes[2].set_xscale("log")
    axes[2].set_xlabel("Mean Runtime per Signal (ms, log scale)")
    axes[2].set_ylabel("Mean PSNR Across All 4 Regimes (dB)")
    axes[2].set_title("Speed vs. Reconstruction Quality Frontier")
    axes[2].grid(True, which="both", alpha=0.3)
    axes[2].legend(fontsize=7.5, loc="lower right")

    fig.suptitle("Signal Deconvolution Benchmark: Wiener vs Tikhonov vs Richardson-Lucy vs TV-ADMM", fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png)
    plt.close(fig)


def main():
    root = Path(__file__).resolve().parent.parent
    truth, results, sample_curves = run_benchmark()
    (root / "data").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "metrics.json", "w") as f:
        json.dump({"seeds": [11, 23, 37, 53, 71], "regimes": results}, f, indent=2)
    plot_results(truth, results, sample_curves, root / "assets" / "benchmark.png")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
