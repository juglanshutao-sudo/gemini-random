#!/usr/bin/env python3
"""
Batch 40 - P11 (Exploratory R&D):
Autoregressive Spectral Estimation on Short Noisy Dual-Sinusoid Signals:
Burg's Method vs Yule-Walker (Levinson-Durbin) vs Hann Periodogram vs Welch PSD.
"""
import argparse
import json
import math
import os
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(4001, 4013))  # 12 seeds, df=11, t_crit=2.201
T_CRIT_DF11 = 2.201


def paired_ttest(a, b):
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    n = len(diff)
    mean_d = float(np.mean(diff))
    sd_d = float(np.std(diff, ddof=1))
    if sd_d == 0.0:
        t_val = 0.0 if mean_d == 0.0 else math.copysign(999.0, mean_d)
    else:
        t_val = mean_d / (sd_d / math.sqrt(n))
    return mean_d, sd_d, float(t_val), abs(t_val) > T_CRIT_DF11


def generate_signal(seed, n_samples=64, snr_db=12.0):
    rng = np.random.default_rng(seed)
    t = np.arange(n_samples, dtype=float)
    f1 = rng.uniform(0.14, 0.28)
    delta_f = rng.uniform(0.019, 0.025)  # ~1.2/N to 1.6/N (near Rayleigh limit)
    f2 = f1 + delta_f
    phi1 = rng.uniform(0.0, 2.0 * np.pi)
    phi2 = rng.uniform(0.0, 2.0 * np.pi)
    clean = np.cos(2.0 * np.pi * f1 * t + phi1) + np.cos(2.0 * np.pi * f2 * t + phi2)
    sig_power = float(np.mean(clean ** 2))
    noise_power = sig_power / (10.0 ** (snr_db / 10.0))
    noise = rng.normal(0.0, math.sqrt(noise_power), size=n_samples)
    return clean + noise, (float(f1), float(f2))


def ar_psd_from_coeffs(a, sigma2, n_fft=4096):
    # a = [1, a1, ..., ap]
    freqs = np.fft.rfftfreq(n_fft, d=1.0)
    H = np.fft.rfft(a, n=n_fft)
    psd = sigma2 / np.maximum(np.abs(H) ** 2, 1e-18)
    return freqs, psd


def burg_ar(x, order=12):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    N = len(x)
    ef = x.copy()
    eb = x.copy()
    a = np.array([1.0])
    E = float(np.dot(x, x) / N)
    for m in range(1, order + 1):
        ef_m = ef[1:]
        eb_m = eb[:-1]
        denom = float(np.dot(ef_m, ef_m) + np.dot(eb_m, eb_m))
        if denom <= 1e-15:
            break
        k = -2.0 * float(np.dot(ef_m, eb_m)) / denom
        k = max(-0.9999, min(0.9999, k))
        a_new = np.zeros(m + 1)
        a_new[0] = 1.0
        for i in range(1, m):
            a_new[i] = a[i] + k * a[m - i]
        a_new[m] = k
        a = a_new
        ef_next = ef_m + k * eb_m
        eb_next = eb_m + k * ef_m
        ef = ef_next
        eb = eb_next
        E *= (1.0 - k * k)
    return a, max(E, 1e-12)


def yule_walker_ld(x, order=12):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    N = len(x)
    # Biased autocorrelation (guarantees positive semi-definite Toeplitz)
    r = np.array([np.dot(x[:N - k], x[k:]) / N for k in range(order + 1)], dtype=float)
    if r[0] <= 1e-15:
        return np.array([1.0]), 1e-12
    a = np.array([1.0])
    E = r[0]
    for m in range(1, order + 1):
        acc = r[m] + float(np.dot(a[1:], r[m - 1:0:-1]))
        k = -acc / max(E, 1e-15)
        k = max(-0.9999, min(0.9999, k))
        a_new = np.zeros(m + 1)
        a_new[0] = 1.0
        for i in range(1, m):
            a_new[i] = a[i] + k * a[m - i]
        a_new[m] = k
        a = a_new
        E *= (1.0 - k * k)
    return a, max(E, 1e-12)


def periodogram_hann(x, n_fft=4096):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    w = np.hanning(len(x))
    X = np.fft.rfft(x * w, n=n_fft)
    freqs = np.fft.rfftfreq(n_fft, d=1.0)
    psd = (np.abs(X) ** 2) / max(float(np.sum(w ** 2)), 1e-12)
    return freqs, psd


def welch_psd(x, seg_len=32, n_fft=4096):
    x = np.asarray(x, dtype=float)
    x = x - np.mean(x)
    step = seg_len // 2
    w = np.hanning(seg_len)
    w_norm = max(float(np.sum(w ** 2)), 1e-12)
    acc = None
    count = 0
    for start in range(0, len(x) - seg_len + 1, step):
        seg = x[start:start + seg_len] * w
        X = np.fft.rfft(seg, n=n_fft)
        p = (np.abs(X) ** 2) / w_norm
        acc = p if acc is None else acc + p
        count += 1
    freqs = np.fft.rfftfreq(n_fft, d=1.0)
    return freqs, acc / max(count, 1)


def extract_top2_peaks(freqs, psd, f_min=0.05, f_max=0.45, min_sep=0.008):
    mask = (freqs >= f_min) & (freqs <= f_max)
    f_sub = freqs[mask]
    p_sub = np.log10(np.maximum(psd[mask], 1e-18))
    # Local maxima
    peaks = []
    for i in range(1, len(p_sub) - 1):
        if p_sub[i] > p_sub[i - 1] and p_sub[i] >= p_sub[i + 1]:
            peaks.append((float(p_sub[i]), float(f_sub[i])))
    peaks.sort(key=lambda z: z[0], reverse=True)
    selected = []
    for val, fq in peaks:
        if all(abs(fq - s) >= min_sep for s in selected):
            selected.append(fq)
            if len(selected) == 2:
                break
    if len(selected) == 0:
        selected = [float(f_sub[int(np.argmax(p_sub))])] * 2
    elif len(selected) == 1:
        selected = [selected[0], selected[0]]
    selected.sort()
    return selected[0], selected[1]


def evaluate_regime(snr_db, ar_order=12, n_samples=64):
    methods = ["Burg_AR", "YuleWalker_LD", "Periodogram_FFT", "Welch_PSD"]
    maes = {m: [] for m in methods}
    resolved = {m: [] for m in methods}
    runtimes_ms = {m: [] for m in methods}

    for seed in SEEDS:
        x, (f1_true, f2_true) = generate_signal(seed, n_samples=n_samples, snr_db=snr_db)

        t0 = time.perf_counter()
        a_b, e_b = burg_ar(x, order=ar_order)
        fr, p_b = ar_psd_from_coeffs(a_b, e_b)
        runtimes_ms["Burg_AR"].append((time.perf_counter() - t0) * 1000.0)
        e1, e2 = extract_top2_peaks(fr, p_b)
        mae_b = 0.5 * (abs(e1 - f1_true) + abs(e2 - f2_true))
        maes["Burg_AR"].append(mae_b)
        resolved["Burg_AR"].append(1.0 if (abs(e1 - f1_true) <= 0.006 and abs(e2 - f2_true) <= 0.006) else 0.0)

        t0 = time.perf_counter()
        a_y, e_y = yule_walker_ld(x, order=ar_order)
        fr, p_y = ar_psd_from_coeffs(a_y, e_y)
        runtimes_ms["YuleWalker_LD"].append((time.perf_counter() - t0) * 1000.0)
        e1, e2 = extract_top2_peaks(fr, p_y)
        mae_y = 0.5 * (abs(e1 - f1_true) + abs(e2 - f2_true))
        maes["YuleWalker_LD"].append(mae_y)
        resolved["YuleWalker_LD"].append(1.0 if (abs(e1 - f1_true) <= 0.006 and abs(e2 - f2_true) <= 0.006) else 0.0)

        t0 = time.perf_counter()
        fr, p_f = periodogram_hann(x)
        runtimes_ms["Periodogram_FFT"].append((time.perf_counter() - t0) * 1000.0)
        e1, e2 = extract_top2_peaks(fr, p_f)
        mae_f = 0.5 * (abs(e1 - f1_true) + abs(e2 - f2_true))
        maes["Periodogram_FFT"].append(mae_f)
        resolved["Periodogram_FFT"].append(1.0 if (abs(e1 - f1_true) <= 0.006 and abs(e2 - f2_true) <= 0.006) else 0.0)

        t0 = time.perf_counter()
        fr, p_w = welch_psd(x)
        runtimes_ms["Welch_PSD"].append((time.perf_counter() - t0) * 1000.0)
        e1, e2 = extract_top2_peaks(fr, p_w)
        mae_w = 0.5 * (abs(e1 - f1_true) + abs(e2 - f2_true))
        maes["Welch_PSD"].append(mae_w)
        resolved["Welch_PSD"].append(1.0 if (abs(e1 - f1_true) <= 0.006 and abs(e2 - f2_true) <= 0.006) else 0.0)

    summary = {}
    for m in methods:
        summary[m] = {
            "mae_mean": float(np.mean(maes[m])),
            "mae_std": float(np.std(maes[m], ddof=1)),
            "mae_median": float(np.median(maes[m])),
            "mae_iqr": float(np.percentile(maes[m], 75) - np.percentile(maes[m], 25)),
            "resolve_rate": float(np.mean(resolved[m])),
            "runtime_ms_mean": float(np.mean(runtimes_ms[m])),
            "per_seed_mae": [float(v) for v in maes[m]],
        }
    tests = {}
    for base in ["YuleWalker_LD", "Periodogram_FFT", "Welch_PSD"]:
        md, sd, tv, sig = paired_ttest(maes["Burg_AR"], maes[base])
        tests[f"Burg_AR_vs_{base}"] = {
            "mean_diff": md,
            "sd_diff": sd,
            "t_stat": tv,
            "significant_better": bool(sig and md < 0),
        }
    return summary, tests


def self_test():
    # Pure noiseless single sinusoid at f=0.25 should be recovered accurately by Burg & Periodogram
    t = np.arange(64, dtype=float)
    x = np.cos(2.0 * np.pi * 0.25 * t)
    a_b, e_b = burg_ar(x, order=6)
    assert len(a_b) == 7 and abs(a_b[0] - 1.0) < 1e-12
    # Check AR filter stability (all roots inside unit circle)
    roots = np.roots(a_b)
    assert np.all(np.abs(roots) < 1.0 + 1e-6), f"Unstable Burg poles: {np.abs(roots)}"
    a_y, e_y = yule_walker_ld(x, order=6)
    roots_y = np.roots(a_y)
    assert np.all(np.abs(roots_y) < 1.0 + 1e-6), f"Unstable YW poles: {np.abs(roots_y)}"
    fr, psd = ar_psd_from_coeffs(a_b, e_b)
    f_peak = float(fr[int(np.argmax(psd))])
    assert abs(f_peak - 0.25) < 0.002, f"Peak mismatch: {f_peak}"
    print("SELF-TEST PASS: Burg & Yule-Walker stability and f=0.25 peak recovery verified.")


def run_benchmark(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sum12, tests12 = evaluate_regime(snr_db=12.0, ar_order=12, n_samples=64)
    sum6, tests6 = evaluate_regime(snr_db=6.0, ar_order=12, n_samples=64)

    all_sig_12 = all(v["significant_better"] for v in tests12.values())
    all_sig_6 = all(v["significant_better"] for v in tests6.values())
    any_sig_12 = any(v["significant_better"] for v in tests12.values())

    if all_sig_12 and all_sig_6:
        verdict_cn = "成立"
        verdict_en = "SUPPORTED"
    elif all_sig_12 and not all_sig_6:
        verdict_cn = "有条件成立"
        verdict_en = "CONDITIONALLY SUPPORTED"
    elif any_sig_12:
        verdict_cn = "部分成立"
        verdict_en = "PARTIALLY SUPPORTED"
    else:
        verdict_cn = "已否证"
        verdict_en = "FALSIFIED"

    results = {
        "project": "levinson-durbin-burg-yule-ar-spec-lab--gem40j7--p11",
        "seeds": SEEDS,
        "n_samples": 64,
        "ar_order": 12,
        "t_crit_df11": T_CRIT_DF11,
        "verdict_cn": verdict_cn,
        "verdict_en": verdict_en,
        "regime_snr12db": {"summary": sum12, "paired_tests": tests12},
        "regime_snr6db": {"summary": sum6, "paired_tests": tests6},
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    # Plot
    methods = ["Burg_AR", "YuleWalker_LD", "Periodogram_FFT", "Welch_PSD"]
    labels = ["Burg AR(12)", "Yule-Walker LD", "Hann FFT", "Welch PSD"]
    colors = ["#2563eb", "#7c3aed", "#d97706", "#64748b"]

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=140)
    for ax, (title, summ) in zip(
        axes,
        [("SNR = 12 dB (Primary Regime, N=64)", sum12), ("SNR = 6 dB (Stress Regime, N=64)", sum6)],
    ):
        means = [summ[m]["mae_mean"] for m in methods]
        stds = [summ[m]["mae_std"] for m in methods]
        x_pos = np.arange(len(methods))
        bars = ax.bar(x_pos, means, yerr=stds, capsize=5, color=colors, alpha=0.9, edgecolor="#1e293b", linewidth=0.8)
        top_max = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, top_max * 1.28 + 0.002)
        for bar, m_val, s_val, meth in zip(bars, means, stds, methods):
            rate = summ[meth]["resolve_rate"] * 100.0
            y_txt = m_val + s_val + top_max * 0.04
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                y_txt,
                f"{m_val:.4f}\n({rate:.0f}% res)",
                ha="center",
                va="bottom",
                fontsize=8.5,
                color="#0f172a",
            )
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_ylabel("Dual-Peak Frequency MAE (cycles/sample)", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    fig.suptitle(
        f"P11 Autoregressive Spectral Estimation (12 Seeds, N=64) | Verdict: {verdict_en}",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)

    print(f"P11 Verdict: {verdict_cn} ({verdict_en})")
    for reg_name, summ, tst in [("SNR=12dB", sum12, tests12), ("SNR=6dB", sum6, tests6)]:
        print(f"  [{reg_name}]")
        for m in methods:
            print(
                f"    {m:16s}: MAE={summ[m]['mae_mean']:.5f} +/- {summ[m]['mae_std']:.5f}, "
                f"Resolve={summ[m]['resolve_rate']*100:.1f}%, {summ[m]['runtime_ms_mean']:.2f}ms"
            )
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
