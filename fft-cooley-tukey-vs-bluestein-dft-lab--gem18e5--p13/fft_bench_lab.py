#!/usr/bin/env python3
"""Exploratory R&D Lab P13: Discrete Fourier Transform — Naive DFT vs Radix-2 Cooley-Tukey vs Bluestein Chirp-Z.
Preregistered Hypotheses (12 seeds):
  H1 (pow2_512, N=512): Radix-2 Cooley-Tukey uses <= 5% of Naive DFT complex multiply-adds,
     runs >= 15.0x faster than Naive DFT, and matches numpy.fft.fft within <= 1e-10 max abs error.
  H2 (prime_509, N=509 prime): Bluestein Chirp-Z runs >= 4.0x faster than Naive DFT on prime length
     while matching numpy.fft.fft within <= 1e-10 max abs error.
"""
import argparse, cmath, json, math, time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def naive_dft(x: list[complex]) -> tuple[list[complex], int]:
    n = len(x)
    out = [0j] * n
    two_pi_n = -2.0 * math.pi / n
    # Precompute N roots of unity (fair arithmetic baseline without N^2 trig calls)
    roots = [complex(math.cos(two_pi_n * t), math.sin(two_pi_n * t)) for t in range(n)]
    for k in range(n):
        s = 0j
        idx = 0
        for j in range(n):
            s += x[j] * roots[idx]
            idx += k
            if idx >= n:
                idx -= n
        out[k] = s
    return out, n * n

def cooley_tukey_radix2(x: list[complex]) -> tuple[list[complex], int]:
    n = len(x)
    assert (n & (n - 1)) == 0 and n > 0, "Length must be power of 2"
    a = list(x)
    # Bit-reversal permutation
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    muls = 0
    length = 2
    while length <= n:
        half = length >> 1
        ang = -2.0 * math.pi / length
        wlen = complex(math.cos(ang), math.sin(ang))
        for i in range(0, n, length):
            w = 1.0 + 0j
            for k in range(half):
                u = a[i + k]
                v = a[i + k + half] * w
                a[i + k] = u + v
                a[i + k + half] = u - v
                w *= wlen
                muls += 1
        length <<= 1
    return a, muls

def bluestein_fft(x: list[complex]) -> tuple[list[complex], int]:
    n = len(x)
    m = 1
    while m < 2 * n - 1:
        m <<= 1
    chirp = [cmath.exp(-1j * math.pi * (k * k % (2 * n)) / n) for k in range(n)]
    a = [0j] * m
    b = [0j] * m
    for k in range(n):
        a[k] = x[k] * chirp[k]
        b[k] = chirp[k].conjugate()
    for k in range(1, n):
        b[m - k] = b[k]
    fa, m1 = cooley_tukey_radix2(a)
    fb, m2 = cooley_tukey_radix2(b)
    fc = [fa[i] * fb[i] for i in range(m)]
    # Inverse FFT via conjugate trick
    fc_conj = [z.conjugate() for z in fc]
    inv_raw, m3 = cooley_tukey_radix2(fc_conj)
    inv = [z.conjugate() / m for z in inv_raw]
    out = [inv[k] * chirp[k] for k in range(n)]
    return out, m1 + m2 + m3 + m + 2 * n

def run_experiment(seeds: int = 12) -> dict:
    summary = {}
    # Scenario 1: N=512 (power of 2)
    agg512 = {k: {"ms": [], "muls": [], "err": []} for k in ("Naive_DFT", "Cooley_Tukey", "Bluestein_CZT", "NumPy_FFT")}
    for sd in range(seeds):
        rng = np.random.default_rng(3000 + sd)
        arr = rng.standard_normal(512) + 1j * rng.standard_normal(512)
        xl = arr.tolist()
        t0 = time.perf_counter(); ref = np.fft.fft(arr); t_np = (time.perf_counter() - t0) * 1000.0
        agg512["NumPy_FFT"]["ms"].append(t_np); agg512["NumPy_FFT"]["muls"].append(0); agg512["NumPy_FFT"]["err"].append(0.0)
        for name, fn in [("Naive_DFT", naive_dft), ("Cooley_Tukey", cooley_tukey_radix2), ("Bluestein_CZT", bluestein_fft)]:
            t0 = time.perf_counter(); out, muls = fn(xl); dt = (time.perf_counter() - t0) * 1000.0
            err = float(np.max(np.abs(np.array(out) - ref)))
            agg512[name]["ms"].append(dt); agg512[name]["muls"].append(muls); agg512[name]["err"].append(err)
    summary["pow2_512"] = {
        k: {"mean_ms": round(float(np.mean(v["ms"])), 3), "mean_muls": int(np.mean(v["muls"])), "max_err": float(np.max(v["err"]))}
        for k, v in agg512.items()
    }

    # Scenario 2: N=509 (prime)
    agg509 = {k: {"ms": [], "muls": [], "err": []} for k in ("Naive_DFT", "Bluestein_CZT", "NumPy_FFT")}
    for sd in range(seeds):
        rng = np.random.default_rng(4000 + sd)
        arr = rng.standard_normal(509) + 1j * rng.standard_normal(509)
        xl = arr.tolist()
        t0 = time.perf_counter(); ref = np.fft.fft(arr); t_np = (time.perf_counter() - t0) * 1000.0
        agg509["NumPy_FFT"]["ms"].append(t_np); agg509["NumPy_FFT"]["muls"].append(0); agg509["NumPy_FFT"]["err"].append(0.0)
        for name, fn in [("Naive_DFT", naive_dft), ("Bluestein_CZT", bluestein_fft)]:
            t0 = time.perf_counter(); out, muls = fn(xl); dt = (time.perf_counter() - t0) * 1000.0
            err = float(np.max(np.abs(np.array(out) - ref)))
            agg509[name]["ms"].append(dt); agg509[name]["muls"].append(muls); agg509[name]["err"].append(err)
    summary["prime_509"] = {
        k: {"mean_ms": round(float(np.mean(v["ms"])), 3), "mean_muls": int(np.mean(v["muls"])), "max_err": float(np.max(v["err"]))}
        for k, v in agg509.items()
    }

    p2 = summary["pow2_512"]; pr = summary["prime_509"]
    derived = {
        "h1_pow2_ct_vs_naive_muls_pct": round(100.0 * p2["Cooley_Tukey"]["mean_muls"] / p2["Naive_DFT"]["mean_muls"], 2),
        "h1_pow2_ct_speedup_x": round(p2["Naive_DFT"]["mean_ms"] / max(1e-6, p2["Cooley_Tukey"]["mean_ms"]), 2),
        "h1_pow2_ct_max_err": p2["Cooley_Tukey"]["max_err"],
        "h2_prime_bluestein_speedup_x": round(pr["Naive_DFT"]["mean_ms"] / max(1e-6, pr["Bluestein_CZT"]["mean_ms"]), 2),
        "h2_prime_bluestein_max_err": pr["Bluestein_CZT"]["max_err"],
    }
    return {"seeds": seeds, "summary": summary, "derived": derived}

def save_plot(res: dict, out_path: Path):
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    # Left: N=512
    k1 = ["Naive_DFT", "Bluestein_CZT", "Cooley_Tukey", "NumPy_FFT"]
    l1 = ["Naive\nDFT", "Bluestein\nCZT", "Cooley-Tukey\nRadix-2", "NumPy\nFFT"]
    v1 = [res["summary"]["pow2_512"][k]["mean_ms"] for k in k1]
    c1 = ["#dc2626", "#f59e0b", "#16a34a", "#2563eb"]
    b1 = axes[0].bar(l1, v1, color=c1, width=0.55)
    axes[0].set_title("Power-of-2 Length (N = 512)", fontsize=11, fontweight="bold")
    axes[0].set_ylabel("Mean Runtime (ms)")
    axes[0].set_ylim(0, max(v1) * 1.24)
    axes[0].grid(axis="y", alpha=0.25)
    for b, v in zip(b1, v1):
        axes[0].text(b.get_x() + b.get_width()/2, v + max(v1)*0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Right: N=509 prime
    k2 = ["Naive_DFT", "Bluestein_CZT", "NumPy_FFT"]
    l2 = ["Naive\nDFT", "Bluestein\nCZT", "NumPy\nFFT"]
    v2 = [res["summary"]["prime_509"][k]["mean_ms"] for k in k2]
    c2 = ["#dc2626", "#16a34a", "#2563eb"]
    b2 = axes[1].bar(l2, v2, color=c2, width=0.5)
    axes[1].set_title("Prime Length (N = 509)", fontsize=11, fontweight="bold")
    axes[1].set_ylabel("Mean Runtime (ms)")
    axes[1].set_ylim(0, max(v2) * 1.24)
    axes[1].grid(axis="y", alpha=0.25)
    for b, v in zip(b2, v2):
        axes[1].text(b.get_x() + b.get_width()/2, v + max(v2)*0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Discrete Fourier Transform Benchmark: Naive DFT vs Cooley-Tukey vs Bluestein Chirp-Z (12 Seeds)", fontsize=12, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_path)
    plt.close(fig)

def self_test() -> int:
    rng = np.random.default_rng(1)
    for n in (32, 37):
        arr = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        ref = np.fft.fft(arr)
        d_out, _ = naive_dft(arr.tolist())
        b_out, _ = bluestein_fft(arr.tolist())
        assert np.max(np.abs(np.array(d_out) - ref)) < 1e-10
        assert np.max(np.abs(np.array(b_out) - ref)) < 1e-10
        if (n & (n - 1)) == 0:
            c_out, _ = cooley_tukey_radix2(arr.tolist())
            assert np.max(np.abs(np.array(c_out) - ref)) < 1e-10
    print("fft_bench_lab self-test: PASS (Naive, Cooley-Tukey & Bluestein match numpy.fft < 1e-10)")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
