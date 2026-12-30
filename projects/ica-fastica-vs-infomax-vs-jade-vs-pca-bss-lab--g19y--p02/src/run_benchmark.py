"""Run P02 Blind Source Separation (ICA) benchmark (single-threaded)."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from ica_solvers import (
    amari_error,
    fastica_deflation,
    fastica_symmetric,
    generate_sources,
    infomax_natural_grad,
    mean_sir_db,
    pca_baseline,
)


def main():
    out_dir = Path(__file__).resolve().parents[1] / "results"
    out_dir.mkdir(parents=True, exist_ok=True)

    regimes = ["super_gaussian", "sub_gaussian", "mixed_noisy"]
    methods = ["FastICA (Sym)", "FastICA (Defl)", "Extended Infomax", "PCA Whitening"]
    n_samples = 1500
    seeds = 8

    results = {r: {} for r in regimes}

    for r in regimes:
        per_m = {m: {"amari": [], "sir": [], "ms": []} for m in methods}
        for s in range(seeds):
            rng = np.random.default_rng(1902 + s * 13 + regimes.index(r) * 100)
            S = generate_sources(r, n_samples, rng)
            A = rng.standard_normal((4, 4))
            # Ensure well-conditioned mixing
            U, sv, Vt = np.linalg.svd(A)
            A = U @ np.diag(np.linspace(1.5, 0.7, 4)) @ Vt
            X = A @ S
            if r == "mixed_noisy":
                X = X + 0.08 * rng.standard_normal(X.shape)
            W_init = rng.standard_normal((4, 4))

            for m in methods:
                t0 = time.perf_counter()
                if m == "FastICA (Sym)":
                    S_hat, W_unmix = fastica_symmetric(X, W_init)
                elif m == "FastICA (Defl)":
                    S_hat, W_unmix = fastica_deflation(X, W_init)
                elif m == "Extended Infomax":
                    S_hat, W_unmix = infomax_natural_grad(X, W_init)
                else:
                    S_hat, W_unmix = pca_baseline(X)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                per_m[m]["amari"].append(amari_error(W_unmix, A))
                per_m[m]["sir"].append(mean_sir_db(S, S_hat))
                per_m[m]["ms"].append(dt_ms)

        for m in methods:
            results[r][m] = {
                "amari_med": float(np.median(per_m[m]["amari"])),
                "amari_p25": float(np.percentile(per_m[m]["amari"], 25)),
                "amari_p75": float(np.percentile(per_m[m]["amari"], 75)),
                "sir_med": float(np.median(per_m[m]["sir"])),
                "sir_p25": float(np.percentile(per_m[m]["sir"], 25)),
                "sir_p75": float(np.percentile(per_m[m]["sir"], 75)),
                "ms_med": float(np.median(per_m[m]["ms"])),
            }

    payload = {"n_samples": n_samples, "seeds": seeds, "regimes": results}
    (out_dir / "ica_metrics.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # 3-panel chart
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), dpi=160)
    colors = {"FastICA (Sym)": "#1f77b4", "FastICA (Defl)": "#ff7f0e", "Extended Infomax": "#2ca02c", "PCA Whitening": "#7f7f7f"}
    x = np.arange(len(regimes))
    width = 0.19
    regime_labels = ["Super-Gaussian\n(Laplace/t)", "Sub-Gaussian\n(Unif/Saw/Sin)", "Mixed + Noise\n(σ=0.08)"]

    # Panel A: Amari Error (lower is better)
    ax = axes[0]
    for idx_m, m in enumerate(methods):
        meds = [results[r][m]["amari_med"] for r in regimes]
        p25 = [meds[i] - results[r][m]["amari_p25"] for i, r in enumerate(regimes)]
        p75 = [results[r][m]["amari_p75"] - meds[i] for i, r in enumerate(regimes)]
        ax.bar(x + (idx_m - 1.5) * width, meds, width, color=colors[m], label=m, yerr=[p25, p75], capsize=2.5, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_labels, fontsize=8.5)
    ax.set_ylabel("Amari Index (Lower = Better)")
    ax.set_title("A. Unmixing Amari Error (Median ± IQR)", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel B: Mean SIR (dB, higher is better)
    ax = axes[1]
    for idx_m, m in enumerate(methods):
        meds = [results[r][m]["sir_med"] for r in regimes]
        p25 = [meds[i] - results[r][m]["sir_p25"] for i, r in enumerate(regimes)]
        p75 = [results[r][m]["sir_p75"] - meds[i] for i, r in enumerate(regimes)]
        ax.bar(x + (idx_m - 1.5) * width, meds, width, color=colors[m], yerr=[p25, p75], capsize=2.5, alpha=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels(regime_labels, fontsize=8.5)
    ax.set_ylabel("Mean SIR (dB, Higher = Better)")
    ax.set_title("B. Source Recovery SIR (dB)", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel C: Runtime (ms)
    ax = axes[2]
    avg_ms = [float(np.mean([results[r][m]["ms_med"] for r in regimes])) for m in methods]
    bars = ax.barh(methods, avg_ms, color=[colors[m] for m in methods], alpha=0.9)
    for b, val in zip(bars, avg_ms):
        ax.text(val + max(avg_ms) * 0.02, b.get_y() + b.get_height() / 2, f"{val:.2f} ms", va="center", fontsize=8.5)
    ax.set_xlim(0, max(avg_ms) * 1.28)
    ax.set_xlabel("Mean Single-Threaded Runtime (ms)")
    ax.set_title("C. Computational Cost (N=1500, m=4)", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="x", alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=9, frameon=True, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Blind Source Separation (ICA): FastICA vs Extended Infomax vs PCA (Batch g19y P02)", fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0.0, 0.09, 1.0, 0.94])
    fig.savefig(out_dir / "ica_benchmark.png", dpi=160)
    plt.close(fig)
    print("P02 benchmark complete.")


if __name__ == "__main__":
    main()
