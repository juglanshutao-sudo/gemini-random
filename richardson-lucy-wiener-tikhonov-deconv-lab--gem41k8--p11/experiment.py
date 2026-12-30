#!/usr/bin/env python3
"""
Batch 41 - P11 (Exploratory R&D):
1D Non-Negative Signal Deconvolution under Heteroscedastic Gaussian-Approximated Poisson-Gaussian Noise:
Richardson-Lucy (RL) vs Frequency-Domain Wiener Filter vs Tikhonov Regularized LS vs Direct FFT Inversion.
"""
import argparse
import json
import math
import os
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4101, 4113))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b, tol=1e-12):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if abs(mean_d) < tol and sd_d < tol:
        return mean_d, sd_d, 0.0, False
    t_val = (0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)) if sd_d == 0.0 else mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def make_psf(n=128, sigma=2.2):
    idx = np.fft.fftfreq(n) * n
    k = np.exp(-0.5 * (idx / sigma) ** 2)
    k /= np.sum(k)
    return k


def generate_problem(seed, n=128, noise_scale=0.015):
    rng = np.random.default_rng(seed)
    x_true = np.full(n, 0.02, dtype=float)
    # 5 sparse non-negative peaks
    centers = rng.choice(np.arange(12, n - 12), size=5, replace=False)
    for c in centers:
        amp = rng.uniform(0.6, 1.8)
        w = rng.uniform(1.0, 2.0)
        grid = np.arange(n)
        x_true += amp * np.exp(-0.5 * ((grid - c) / w) ** 2)
    psf = make_psf(n, sigma=2.2)
    H = np.fft.rfft(psf)
    blurred = np.fft.irfft(np.fft.rfft(x_true) * H, n=n)
    # Poisson-like heteroscedastic + Gaussian readout noise
    noise = rng.normal(0.0, noise_scale * np.sqrt(np.maximum(blurred, 0.05))) + rng.normal(0.0, noise_scale * 0.4, size=n)
    y_obs = np.maximum(blurred + noise, 1e-4)
    return x_true, psf, y_obs


def richardson_lucy(y, psf, n_iter=40):
    n = len(y)
    H = np.fft.rfft(psf)
    H_conj = np.conj(H)
    x = np.full(n, float(np.mean(y)), dtype=float)
    for _ in range(n_iter):
        conv = np.maximum(np.fft.irfft(np.fft.rfft(x) * H, n=n), 1e-12)
        ratio = y / conv
        corr = np.fft.irfft(np.fft.rfft(ratio) * H_conj, n=n)
        x = np.maximum(x * corr, 1e-12)
    return x


def wiener_deconv(y, psf, nsr=0.01):
    n = len(y)
    H = np.fft.rfft(psf)
    Y = np.fft.rfft(y)
    W = np.conj(H) / (np.abs(H) ** 2 + nsr)
    return np.fft.irfft(Y * W, n=n)


def tikhonov_deconv(y, psf, lam=0.05):
    # Second-difference Laplacian Tikhonov in Fourier domain: |H|^2 + lam * |D2|^2
    n = len(y)
    H = np.fft.rfft(psf)
    d2 = np.zeros(n)
    d2[0], d2[1], d2[-1] = -2.0, 1.0, 1.0
    D2 = np.fft.rfft(d2)
    Y = np.fft.rfft(y)
    X = (np.conj(H) * Y) / (np.abs(H) ** 2 + lam * (np.abs(D2) ** 2) + 1e-12)
    return np.fft.irfft(X, n=n)


def direct_fft_inv(y, psf, eps=1e-4):
    n = len(y)
    H = np.fft.rfft(psf)
    Y = np.fft.rfft(y)
    H_safe = np.where(np.abs(H) > eps, H, np.sign(H.real + 1e-12) * eps)
    return np.fft.irfft(Y / H_safe, n=n)


def evaluate_regime(noise_scale, wiener_nsr, tik_lam):
    methods = ["Richardson_Lucy", "Wiener_Clipped", "Tikhonov_Clipped", "Wiener_FFT", "Tikhonov_LS", "Direct_FFT_Inv"]
    rmses = {m: [] for m in methods}
    neg_fracs = {m: [] for m in methods}
    times_ms = {m: [] for m in methods}

    for seed in SEEDS:
        x_true, psf, y_obs = generate_problem(seed, n=128, noise_scale=noise_scale)
        for name, fn in [
            ("Richardson_Lucy", lambda: richardson_lucy(y_obs, psf, n_iter=40)),
            ("Wiener_Clipped", lambda: np.maximum(wiener_deconv(y_obs, psf, nsr=wiener_nsr), 0.0)),
            ("Tikhonov_Clipped", lambda: np.maximum(tikhonov_deconv(y_obs, psf, lam=tik_lam), 0.0)),
            ("Wiener_FFT", lambda: wiener_deconv(y_obs, psf, nsr=wiener_nsr)),
            ("Tikhonov_LS", lambda: tikhonov_deconv(y_obs, psf, lam=tik_lam)),
            ("Direct_FFT_Inv", lambda: direct_fft_inv(y_obs, psf, eps=1e-3)),
        ]:
            t0 = time.perf_counter()
            x_hat = fn()
            dt = (time.perf_counter() - t0) * 1000.0
            rmse = float(np.sqrt(np.mean((x_hat - x_true) ** 2)))
            rmses[name].append(rmse)
            neg_fracs[name].append(float(np.mean(x_hat < 0.0)))
            times_ms[name].append(dt)

    summary = {}
    for m in methods:
        summary[m] = {
            "rmse_mean": float(np.mean(rmses[m])),
            "rmse_std": float(np.std(rmses[m], ddof=1)),
            "rmse_median": float(np.median(rmses[m])),
            "rmse_iqr": float(np.percentile(rmses[m], 75) - np.percentile(rmses[m], 25)),
            "neg_frac_mean": float(np.mean(neg_fracs[m])),
            "runtime_ms_mean": float(np.mean(times_ms[m])),
            "per_seed_rmse": [float(v) for v in rmses[m]],
        }
    tests = {}
    for base in ["Wiener_Clipped", "Tikhonov_Clipped", "Wiener_FFT", "Tikhonov_LS", "Direct_FFT_Inv"]:
        md, sd, tv, sig = paired_ttest(rmses["Richardson_Lucy"], rmses[base])
        tests[f"Richardson_Lucy_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    x_true, psf, y_obs = generate_problem(4101, n=128, noise_scale=0.0)
    x_rl = richardson_lucy(y_obs, psf, n_iter=60)
    assert np.all(x_rl >= 0.0), "RL violated non-negativity"
    rmse = float(np.sqrt(np.mean((x_rl - x_true) ** 2)))
    assert rmse < 0.05, f"Noiseless RL RMSE too high: {rmse}"
    print(f"SELF-TEST PASS: Noiseless RL non-negative recovery verified (RMSE={rmse:.4f}).")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum_hi, tests_hi = evaluate_regime(noise_scale=0.015, wiener_nsr=0.008, tik_lam=0.02)
    sum_lo, tests_lo = evaluate_regime(noise_scale=0.08, wiener_nsr=0.08, tik_lam=0.25)

    all_sig_hi = all(v["significant_better"] for v in tests_hi.values())
    all_sig_lo = all(v["significant_better"] for v in tests_lo.values())
    any_sig_hi = any(v["significant_better"] for v in tests_hi.values())

    if all_sig_hi and all_sig_lo:
        verdict_cn, verdict_en = "成立", "SUPPORTED"
    elif all_sig_hi and not all_sig_lo:
        verdict_cn, verdict_en = "有条件成立", "CONDITIONALLY SUPPORTED"
    elif any_sig_hi:
        verdict_cn, verdict_en = "部分成立", "PARTIALLY SUPPORTED"
    else:
        verdict_cn, verdict_en = "已否证", "FALSIFIED"

    results = {
        "project": "richardson-lucy-wiener-tikhonov-deconv-lab--gem41k8--p11",
        "seeds": SEEDS,
        "n_samples": 128,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_high_snr": {"summary": sum_hi, "paired_tests": tests_hi},
        "regime_low_snr": {"summary": sum_lo, "paired_tests": tests_lo},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    methods = ["Richardson_Lucy", "Wiener_Clipped", "Tikhonov_Clipped", "Wiener_FFT", "Tikhonov_LS", "Direct_FFT_Inv"]
    labels = ["RL\n(40 it)", "Wiener\n(Clip>=0)", "Tikhonov\n(Clip>=0)", "Wiener\n(Raw)", "Tikhonov\n(Raw)", "Direct\nFFT Inv"]
    colors = ["#1b9e77", "#0ea5e9", "#6366f1", "#64748b", "#94a3b8", "#dc2626"]

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.9), dpi=140)
    for ax, (title, summ) in zip(
        axes,
        [("High-SNR Poisson-Gaussian (sigma=0.015)", sum_hi), ("Low-SNR Stress Regime (sigma=0.08)", sum_lo)],
    ):
        means = [max(summ[m]["rmse_mean"], 1e-6) for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, means, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
        ax.set_yscale("log")
        ax.set_ylim(min(means) * 0.4, max(means) * 6.0)
        for bar, m_val, meth in zip(bars, means, methods):
            neg = summ[meth]["neg_frac_mean"] * 100.0
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                m_val * 1.25,
                f"{m_val:.4f}\n({neg:.0f}% neg)",
                ha="center",
                va="bottom",
                fontsize=8.3,
                color="#0f172a",
            )
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Reconstruction RMSE (log scale)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", which="both", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P11 1D Deconvolution: Richardson-Lucy vs Wiener & Tikhonov (12 Seeds) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P11 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("High-SNR", sum_hi, tests_hi), ("Low-SNR", sum_lo, tests_lo)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(f"    {m:16s}: RMSE={summ[m]['rmse_mean']:.5f} +/- {summ[m]['rmse_std']:.5f}, neg={summ[m]['neg_frac_mean']*100:.1f}%, {summ[m]['runtime_ms_mean']:.2f}ms")
        for k, v in tst.items():
            print(f"    t-test {k}: diff={v['mean_diff']:+.5f}, t={v['t_stat']:+.2f}, sig={v['significant_better']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--out-dir", default=os.path.dirname(os.path.abspath(__file__)))
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark(args.out_dir)
