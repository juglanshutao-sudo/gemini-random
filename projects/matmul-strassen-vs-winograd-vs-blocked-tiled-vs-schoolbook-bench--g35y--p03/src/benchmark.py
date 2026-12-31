"""Run P03 V2 Matrix Multiplication Benchmark (inner-dim cancellation instability, BLAS ref, randomized order)."""
from __future__ import annotations
import csv
import gc
import json
import os
import platform
import statistics
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.matmul_engines import ENGINES

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [11, 22, 33, 44, 55]
SIZES = [64, 128, 256, 512]
SCALES = [1.0, 1e4, 1e8]


def _make_pair(n: int, scale: float, seed: int):
    rng = np.random.default_rng(seed)
    A = rng.standard_normal((n, n))
    B = rng.standard_normal((n, n))
    if scale > 1.0:
        # Scale along the INNER dimension k so A11/A12 and B11/B21 have opposing magnitudes,
        # triggering true Strassen/Winograd Higham cancellation error!
        d = np.geomspace(1.0, scale, n)
        A = A * d[None, :]
        B = B * (1.0 / d)[:, None]
    return A, B


def _time_fn(fn, A, B):
    C = fn(A, B)
    times = []
    for _ in range(3):
        gc.collect(); gc.disable()
        t0 = time.perf_counter()
        C = fn(A, B)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return statistics.median(times), C


def run() -> None:
    records = []
    rng_order = np.random.default_rng(2026)
    names = list(ENGINES.keys())
    for scale in SCALES:
        for n in SIZES:
            if scale > 1.0 and n != 128:
                continue
            for seed in SEEDS:
                A, B = _make_pair(n, scale, seed)
                ref = A @ B
                ref_norm = float(np.linalg.norm(ref, "fro"))
                order = list(names)
                rng_order.shuffle(order)
                for name in order:
                    t_ms, C = _time_fn(ENGINES[name], A, B)
                    rel_err = float(np.linalg.norm(C - ref, "fro") / max(ref_norm, 1e-15))
                    records.append({
                        "n": n,
                        "scale": scale,
                        "seed": seed,
                        "method": name,
                        "time_ms": round(t_ms, 5),
                        "rel_fro_err": rel_err,
                    })

    meta = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "platform": platform.platform(),
        "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS", "unset"),
    }
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"metadata": meta, "seeds": SEEDS, "sizes": SIZES, "scales": SCALES, "records": records}, indent=2),
        encoding="utf-8",
    )
    plot_results(records)


def _med_iqr(vals, floor: float = 0.0):
    arr = np.asarray(vals, dtype=np.float64)
    med = max(float(np.median(arr)), floor)
    q1 = max(float(np.percentile(arr, 25)), floor)
    q3 = max(float(np.percentile(arr, 75)), floor)
    return med, max(0.0, med - q1), max(0.0, q3 - med)


def plot_results(records) -> None:
    colors = {
        "Schoolbook Outer-Loop": "#D55E00",
        "Blocked Tiled (bs=32)": "#0072B2",
        "Strassen (leaf=32)": "#009E73",
        "Winograd (leaf=32)": "#CC79A7",
        "NumPy BLAS (A @ B)": "#333333",
    }
    markers = {"Schoolbook Outer-Loop": "o", "Blocked Tiled (bs=32)": "^", "Strassen (leaf=32)": "s", "Winograd (leaf=32)": "D", "NumPy BLAS (A @ B)": "x"}
    methods = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("Dense Matrix Multiplication Benchmark — Per-Seed Median ± IQR (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Wall-time scaling + O(N^3) & O(N^2.807) reference slopes
    ax = axes[0, 0]
    for m in methods:
        ys, lo, hi = [], [], []
        for n in SIZES:
            sub = [r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub, 1e-4)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[m], marker=markers[m], linewidth=2, capsize=3, label=m)
    # Reference slope O(N^3) anchored near Schoolbook N=64
    s0 = statistics.median([r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == 64 and r["method"] == "Schoolbook Outer-Loop"])
    ax.plot(SIZES, [s0 * (n / 64.0) ** 3 for n in SIZES], ":", color="#888888", linewidth=1.2)
    ax.text(260, s0 * (260 / 64.0) ** 3 * 1.15, "O(N³)", fontsize=8.5, color="#666666")
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES); ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_title("A. Wall-Time Scaling vs Matrix Dimension N")
    ax.set_xlabel("Dimension N"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Effective Throughput with IQR
    ax = axes[0, 1]
    for m in methods:
        ys, lo, hi = [], [], []
        for n in SIZES:
            gfs = [(2.0 * (n ** 3)) / (r["time_ms"] * 1e6) for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == m]
            med, dlo, dhi = _med_iqr(gfs, 1e-3)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[m], marker=markers[m], linewidth=2, capsize=3)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES); ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_title("B. Effective Throughput (2N³ / Wall Time)")
    ax.set_xlabel("Dimension N"); ax.set_ylabel("Effective GFLOP/s (log)")
    ax.grid(True, alpha=0.25)

    # Panel C: True Inner-Dimension Cancellation Instability at N=128
    ax = axes[1, 0]
    x_pos = np.arange(len(SCALES))
    w = 0.19
    non_blas = methods[:4]
    for idx, m in enumerate(non_blas):
        ys, lo, hi = [], [], []
        for sc in SCALES:
            sub = [max(r["rel_fro_err"], 1e-17) for r in records if r["n"] == 128 and r["scale"] == sc and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub, 1e-17)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.5) * w, ys, w, yerr=[lo, hi], color=colors[m], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels(["1× (Well-Scaled)", "10⁴× Inner Scale", "10⁸× Inner Scale"])
    ax.set_title("C. Strassen/Winograd Cancellation Drift vs Inner Scale (N = 128)")
    ax.set_ylabel("Relative Frobenius Error vs BLAS (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Paired Speedup over Schoolbook
    ax = axes[1, 1]
    for m in methods[1:]:
        ys, lo, hi = [], [], []
        for n in SIZES:
            ratios = []
            for s in SEEDS:
                b_t = [r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["seed"] == s and r["method"] == "Schoolbook Outer-Loop"][0]
                m_t = [r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["seed"] == s and r["method"] == m][0]
                ratios.append(b_t / max(m_t, 1e-9))
            med, dlo, dhi = _med_iqr(ratios, 1e-3)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[m], marker=markers[m], linewidth=2, capsize=3)
    ax.axhline(1.0, color="#444444", linestyle="--", linewidth=1)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES); ax.set_xticklabels([str(n) for n in SIZES])
    ax.set_title("D. Paired Speedup Over Schoolbook Baseline")
    ax.set_xlabel("Dimension N"); ax.set_ylabel("Speedup Factor (×, log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=5, frameon=True, fontsize=9)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
