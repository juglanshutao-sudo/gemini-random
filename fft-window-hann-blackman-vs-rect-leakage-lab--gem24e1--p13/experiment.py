#!/usr/bin/env python3
"""12-seed Exploratory R&D: FFT Periodic Window Leakage vs Main-Lobe Resolution Trade-off (V3)."""
import argparse, json, os, statistics
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(2431, 2443))

def get_windows(N):
    # Periodic (DFT-even) windows: denominator N instead of N-1
    n = np.arange(N)
    w_rect = np.ones(N)
    w_hann = 0.5 - 0.5 * np.cos(2 * np.pi * n / N)
    w_hamm = 0.54 - 0.46 * np.cos(2 * np.pi * n / N)
    w_bh = (0.35875
            - 0.48829 * np.cos(2 * np.pi * n / N)
            + 0.14128 * np.cos(4 * np.pi * n / N)
            - 0.01168 * np.cos(6 * np.pi * n / N))
    return {
        "Rectangular": w_rect,
        "Hann": w_hann,
        "Hamming": w_hamm,
        "Blackman-Harris": w_bh,
    }

def spectrum_db(x, w):
    xw = x * w
    mag = np.abs(np.fft.rfft(xw)) / (np.sum(w) / 2.0)
    return 20.0 * np.log10(np.maximum(mag, 1e-12))

def measure_twotone_dip(db_b, left_slice=(319, 323), right_slice=(326, 330)):
    """Require two distinct peaks with a strict interior minimum between their indices."""
    i1 = left_slice[0] + int(np.argmax(db_b[left_slice[0]:left_slice[1]]))
    i2 = right_slice[0] + int(np.argmax(db_b[right_slice[0]:right_slice[1]]))
    if i2 - i1 < 2:
        return 0.0
    interior = db_b[i1 + 1:i2]
    valley = float(np.min(interior))
    p_min = float(min(db_b[i1], db_b[i2]))
    return max(0.0, p_min - valley)

def self_test():
    N = 256
    wins = get_windows(N)
    assert len(wins) == 4
    t = np.arange(N) / N
    sig = np.cos(2 * np.pi * 20.0 * t)
    db = spectrum_db(sig, wins["Rectangular"])
    assert np.argmax(db) == 20 and abs(db[20]) < 0.1
    print("[PASS] P13 FFT Windowing V3 self-test passed")

def run_experiment():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    N = 512
    t = np.arange(N) / N
    wins = get_windows(N)

    res_a = {k: [] for k in wins}
    res_b = {k: [] for k in wins}

    for s in SEEDS:
        rng = np.random.default_rng(s)
        phi1, phi2 = rng.uniform(0, 2*np.pi, size=2)
        # Time-domain sigma=1e-4 -> per-bin FFT noise floor ~ -104 dB (with +24 dB FFT processing gain)
        noise = rng.normal(0, 1e-4, size=N)

        sig_a = np.cos(2*np.pi*40.37*t + phi1) + (10**(-55/20))*np.cos(2*np.pi*64.0*t + phi2) + noise
        sig_b = np.cos(2*np.pi*80.25*t + phi1) + np.cos(2*np.pi*81.75*t + phi2) + noise

        for name, w in wins.items():
            db_a = spectrum_db(sig_a, w)
            bg = np.median(np.concatenate([db_a[58:62], db_a[67:71]]))
            res_a[name].append(float(db_a[64] - bg))

            zp = np.zeros(N * 4)
            zp[:N] = sig_b * w
            mag_b = np.abs(np.fft.rfft(zp)) / (np.sum(w) / 2.0)
            db_b = 20.0 * np.log10(np.maximum(mag_b, 1e-12))
            res_b[name].append(measure_twotone_dip(db_b))

    summary = {}
    for name in wins:
        summary[name] = {
            "weak_tone_snr_db_mean": round(statistics.mean(res_a[name]), 2),
            "weak_tone_snr_db_std": round(statistics.stdev(res_a[name]), 2),
            "twotone_1p5bin_dip_db_mean": round(statistics.mean(res_b[name]), 2),
            "twotone_1p5bin_dip_db_std": round(statistics.stdev(res_b[name]), 2),
        }

    bh_snr_gain = summary["Blackman-Harris"]["weak_tone_snr_db_mean"] - summary["Rectangular"]["weak_tone_snr_db_mean"]
    h1_pass = bh_snr_gain >= 20.0
    h2_pass = summary["Blackman-Harris"]["twotone_1p5bin_dip_db_mean"] >= 3.0
    if h1_pass and h2_pass:
        verdict_zh, verdict_en = "成立", "Supported"
    elif h1_pass or h2_pass:
        verdict_zh, verdict_en = "部分成立", "Partially Supported"
    else:
        verdict_zh, verdict_en = "已否证", "Refuted"

    payload = {
        "experiment": "FFT Periodic Windowing Leakage vs 1.5-Bin Two-Tone Resolution (N=512, 12 seeds)",
        "seeds": SEEDS,
        "hypothesis": "H1: Blackman-Harris gains >=20 dB weak-tone SNR over Rectangular on a -55 dB tone near a 40.37-bin interferer. H2: Blackman-Harris simultaneously resolves a 1.5-bin two-tone pair with >=3 dB interior valley dip.",
        "failure_criteria": "If Blackman-Harris fails either weak-tone SNR gain (>=20 dB) or 1.5-bin dip (>=3 dB), downgrade verdict.",
        "metrics": {
            "bh_vs_rect_weak_tone_gain_db": round(bh_snr_gain, 2),
            "bh_1p5bin_dip_db": summary["Blackman-Harris"]["twotone_1p5bin_dip_db_mean"],
            "rect_1p5bin_dip_db": summary["Rectangular"]["twotone_1p5bin_dip_db_mean"],
        },
        "summary": summary,
        "official_verdict": verdict_zh,
        "verdict_en": verdict_en,
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8))
    names = list(wins.keys())
    cols = ["#64748b", "#38bdf8", "#22c55e", "#a855f7"]

    means_a = [summary[k]["weak_tone_snr_db_mean"] for k in names]
    stds_a = [summary[k]["weak_tone_snr_db_std"] for k in names]
    axes[0].bar(names, means_a, yerr=stds_a, capsize=4, color=cols)
    axes[0].set_ylabel("Weak-Tone Local SNR (dB)")
    axes[0].set_title("Task A: -55 dB Weak Tone Near Off-Bin Interferer")
    axes[0].tick_params(axis="x", rotation=15)
    axes[0].grid(axis="y", alpha=0.3)

    means_b = [summary[k]["twotone_1p5bin_dip_db_mean"] for k in names]
    stds_b = [summary[k]["twotone_1p5bin_dip_db_std"] for k in names]
    axes[1].bar(names, means_b, yerr=stds_b, capsize=4, color=cols)
    axes[1].axhline(3.0, color="#ef4444", linestyle="--", linewidth=1.2, label="3 dB Resolution Threshold")
    axes[1].set_ylabel("Interior Peak-to-Valley Dip (dB)")
    axes[1].set_title("Task B: 1.5-Bin Closely Spaced Two-Tone Resolution")
    axes[1].tick_params(axis="x", rotation=15)
    axes[1].legend(); axes[1].grid(axis="y", alpha=0.3)

    fig.suptitle(f"FFT Periodic Window Trade-off (N=512, 12 Seeds) — Verdict: {verdict_en}", fontsize=11.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), dpi=140)
    plt.close(fig)
    print(f"[DONE] P13 V3 verdict={verdict_zh} ({verdict_en}) | BH SNR gain={bh_snr_gain:.2f} dB | 1.5-bin dip: Rect={summary['Rectangular']['twotone_1p5bin_dip_db_mean']} dB, BH={summary['Blackman-Harris']['twotone_1p5bin_dip_db_mean']} dB")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test(); run_experiment()
