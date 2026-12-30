"""Single-threaded DFT/FFT accuracy & scaling benchmark (Batch g20z P01)."""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter

from fft_algos import naive_dft, cooley_tukey_radix2, cooley_tukey_iradix2, bluestein_fft, bluestein_ifft, scipy_pocketfft, parseval_rel_error


def fit_power_law(ns: list[int], vals: list[float]) -> dict:
    x = np.log(np.array(ns, dtype=np.float64))
    y = np.log(np.maximum(np.array(vals, dtype=np.float64), 1e-12))
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    ss_res = float(np.sum((y - y_hat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2)) + 1e-15
    r2 = 1.0 - ss_res / ss_tot
    se = math.sqrt(ss_res / max(len(ns) - 2, 1)) / math.sqrt(float(np.sum((x - np.mean(x)) ** 2)) + 1e-15)
    return {"slope": round(float(slope), 3), "ci95": round(2.57 * se, 3), "r2": round(float(r2), 4)}


def bench_ms(fn, x: np.ndarray, reps: int = 7) -> tuple[float, float, float]:
    fn(x)  # warmup
    times = []
    for _ in range(reps):
        t0 = time.perf_counter()
        fn(x)
        times.append((time.perf_counter() - t0) * 1000.0)
    return float(np.median(times)), float(np.percentile(times, 25)), float(np.percentile(times, 75))


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(202601)

    pow2_ns = [64, 128, 256, 512, 1024, 2048]
    prime_ns = [67, 131, 257, 521, 1031, 2053]

    pow2_ms = {k: [] for k in ["Naive DFT", "Cooley-Tukey (Radix-2)", "Bluestein (Chirp-Z)", "SciPy PocketFFT"]}
    pow2_err = {k: [] for k in ["Naive DFT", "Cooley-Tukey (Radix-2)", "Bluestein (Chirp-Z)"]}
    pow2_parseval = {k: [] for k in ["Cooley-Tukey (Radix-2)", "Bluestein (Chirp-Z)", "SciPy PocketFFT"]}

    for n in pow2_ns:
        x = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        ref = scipy_pocketfft(x)
        for name, fn in [
            ("Naive DFT", naive_dft),
            ("Cooley-Tukey (Radix-2)", cooley_tukey_radix2),
            ("Bluestein (Chirp-Z)", bluestein_fft),
            ("SciPy PocketFFT", scipy_pocketfft),
        ]:
            med, _, _ = bench_ms(fn, x, reps=5 if (name == "Naive DFT" and n >= 1024) else 7)
            pow2_ms[name].append(med)
            out = fn(x)
            if name in pow2_err:
                pow2_err[name].append(float(np.linalg.norm(out - ref) / np.linalg.norm(ref)))
            if name in pow2_parseval:
                pow2_parseval[name].append(parseval_rel_error(x, out))

    prime_ms = {k: [] for k in ["Naive DFT", "Bluestein (Chirp-Z)", "SciPy PocketFFT"]}
    prime_err = {"Bluestein (Chirp-Z)": []}
    for n in prime_ns:
        x = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        ref = scipy_pocketfft(x)
        for name, fn in [
            ("Naive DFT", naive_dft),
            ("Bluestein (Chirp-Z)", bluestein_fft),
            ("SciPy PocketFFT", scipy_pocketfft),
        ]:
            med, _, _ = bench_ms(fn, x, reps=5 if (name == "Naive DFT" and n >= 1024) else 7)
            prime_ms[name].append(med)
            if name == "Bluestein (Chirp-Z)":
                out = fn(x)
                prime_err[name].append(float(np.linalg.norm(out - ref) / np.linalg.norm(ref)))

    pow2_pl = {k: fit_power_law(pow2_ns, v) for k, v in pow2_ms.items()}
    prime_pl = {k: fit_power_law(prime_ns, v) for k, v in prime_ms.items()}

    metrics = {
        "pow2_ns": pow2_ns,
        "prime_ns": prime_ns,
        "pow2_ms": pow2_ms,
        "pow2_rel_err": pow2_err,
        "pow2_parseval_err": pow2_parseval,
        "pow2_power_law": pow2_pl,
        "prime_ms": prime_ms,
        "prime_rel_err": prime_err,
        "prime_power_law": prime_pl,
    }
    (out_dir / "fft_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # 3-panel publication plot
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), dpi=150)
    styles = {
        "Naive DFT": ("#d62728", "s", "-"),
        "Cooley-Tukey (Radix-2)": ("#1f77b4", "o", "-"),
        "Bluestein (Chirp-Z)": ("#ff7f0e", "^", "-"),
        "SciPy PocketFFT": ("#111111", "x", "--"),
    }

    ax = axes[0]
    for k, vals in pow2_ms.items():
        c, m, ls = styles[k]
        pl = pow2_pl[k]
        ax.loglog(pow2_ns, vals, color=c, marker=m, linestyle=ls, linewidth=2,
                  label=f"{k} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
    ax.set_title("A. Power-of-2 Runtime Scaling", fontweight="bold")
    ax.set_xlabel("Signal Length N (2^k)")
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_xticks(pow2_ns)
    ax.set_xticklabels([str(x) for x in pow2_ns])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.5, loc="upper left")

    ax = axes[1]
    for k, vals in prime_ms.items():
        c, m, ls = styles[k]
        pl = prime_pl[k]
        ax.loglog(prime_ns, vals, color=c, marker=m, linestyle=ls, linewidth=2,
                  label=f"{k} (α={pl['slope']:.2f}±{pl['ci95']:.2f})")
    ax.set_title("B. Prime-Length Runtime Scaling", fontweight="bold")
    ax.set_xlabel("Prime Signal Length N")
    ax.set_ylabel("Median Runtime (ms)")
    ax.set_xticks(prime_ns)
    ax.set_xticklabels([str(x) for x in prime_ns])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.5, loc="upper left")

    ax = axes[2]
    for k, vals in pow2_err.items():
        c, m, ls = styles[k]
        ax.loglog(pow2_ns, vals, color=c, marker=m, linestyle=ls, linewidth=2, label=f"{k} (2^k)")
    ax.loglog(prime_ns, prime_err["Bluestein (Chirp-Z)"], color="#2ca02c", marker="d", linestyle=":", linewidth=2,
              label="Bluestein (Prime N)")
    ax.set_title("C. Relative L2 Error vs SciPy PocketFFT", fontweight="bold")
    ax.set_xlabel("Signal Length N")
    ax.set_ylabel("‖X − X_ref‖₂ / ‖X_ref‖₂")
    ax.set_xticks(pow2_ns)
    ax.set_xticklabels([str(x) for x in pow2_ns])
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7.5, loc="upper left")

    fig.suptitle("Discrete Fourier Transform Algorithms: Cooley-Tukey vs Bluestein vs Naive DFT (Batch g20z P01)", fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "fft_benchmark.png", dpi=150)
    plt.close(fig)
    print("P01 V1 benchmark complete.")


if __name__ == "__main__":
    main()
