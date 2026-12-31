"""Run P03 Matrix Multiplication Benchmark & generate 4-panel Median +/- IQR figure."""
from __future__ import annotations
import csv
import gc
import json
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
SIZES = [32, 64, 128, 256]
SCALES = [1.0, 1e4, 1e8]


def _make_pair(n: int, scale: float, seed: int):
    rng = np.random.default_rng(seed)
    A = rng.standard_normal((n, n))
    B = rng.standard_normal((n, n))
    if scale > 1.0:
        d = np.geomspace(1.0, scale, n)
        A = A * d[:, None]
        B = B * (1.0 / d)[None, :]
    return A, B


def _time_fn(fn, A, B) -> float:
    fn(A, B)
    times = []
    for _ in range(3):
        gc.collect(); gc.disable()
        t0 = time.perf_counter()
        fn(A, B)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return statistics.median(times)


def run() -> None:
    records = []
    for scale in SCALES:
        for n in SIZES:
            if scale > 1.0 and n != 128:
                continue
            for seed in SEEDS:
                A, B = _make_pair(n, scale, seed)
                ref = A @ B
                ref_norm = float(np.linalg.norm(ref, "fro"))
                for name, fn in ENGINES.items():
                    t_ms = _time_fn(fn, A, B)
                    C = fn(A, B)
                    rel_err = float(np.linalg.norm(C - ref, "fro") / max(ref_norm, 1e-15))
                    records.append({
                        "n": n,
                        "scale": scale,
                        "seed": seed,
                        "method": name,
                        "time_ms": round(t_ms, 5),
                        "rel_fro_err": rel_err,
                    })

    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"seeds": SEEDS, "sizes": SIZES, "scales": SCALES, "records": records}, indent=2),
        encoding="utf-8",
    )
    plot_results(records)


def _med_iqr(vals):
    arr = np.asarray(vals, dtype=np.float64)
    med = float(np.median(arr))
    q1, q3 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
    return med, max(0.0, med - q1), max(0.0, q3 - med)


def plot_results(records) -> None:
    colors = {
        "Schoolbook Outer-Loop": "#D55E00",
        "Blocked Tiled (bs=32)": "#0072B2",
        "Strassen (18 adds)": "#009E73",
        "Winograd (15 adds)": "#CC79A7",
    }
    markers = {
        "Schoolbook Outer-Loop": "o",
        "Blocked Tiled (bs=32)": "^",
        "Strassen (18 adds)": "s",
        "Winograd (15 adds)": "D",
    }
    methods = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("Dense Matrix Multiplication Benchmark — Median ± IQR (5 Seeds)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Scaling vs N (scale=1.0)
    ax = axes[0, 0]
    for m in methods:
        ys, lo, hi = [], [], []
        for n in SIZES:
            sub = [r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIZES, ys, yerr=[lo, hi], color=colors[m], marker=markers[m], linewidth=2, capsize=3, label=m)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_title("A. Wall-Time Scaling vs Matrix Dimension N")
    ax.set_xlabel("Dimension N (log2)"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Effective GFLOP/s (2*N^3 / time)
    ax = axes[0, 1]
    for m in methods:
        gf = []
        for n in SIZES:
            med_ms = statistics.median([r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == m])
            gf.append((2.0 * (n ** 3)) / (med_ms * 1e6))
        ax.plot(SIZES, gf, color=colors[m], marker=markers[m], linewidth=2)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_title("B. Effective Throughput (2N³ / Wall Time)")
    ax.set_xlabel("Dimension N (log2)"); ax.set_ylabel("Effective GFLOP/s (log)")
    ax.grid(True, alpha=0.25)

    # Panel C: Numerical Stability vs Row/Col Dynamic Range Scale at N=128
    ax = axes[1, 0]
    x_pos = np.arange(len(SCALES))
    w = 0.19
    for idx, m in enumerate(methods):
        ys, lo, hi = [], [], []
        for sc in SCALES:
            sub = [max(r["rel_fro_err"], 1e-17) for r in records if r["n"] == 128 and r["scale"] == sc and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(min(dlo, med * 0.9)); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.5) * w, ys, w, yerr=[lo, hi], color=colors[m], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels(["1× (Well-Scaled)", "10⁴× Dynamic Range", "10⁸× Dynamic Range"])
    ax.set_title("C. Strassen/Winograd Stability Drift vs Dynamic Range (N = 128)")
    ax.set_ylabel("Relative Frobenius Error vs BLAS (log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Speedup over Schoolbook at N=32..256
    ax = axes[1, 1]
    for m in methods[1:]:
        sp = []
        for n in SIZES:
            base = statistics.median([r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == "Schoolbook Outer-Loop"])
            cur = statistics.median([r["time_ms"] for r in records if r["scale"] == 1.0 and r["n"] == n and r["method"] == m])
            sp.append(base / max(cur, 1e-9))
        ax.plot(SIZES, sp, color=colors[m], marker=markers[m], linewidth=2)
    ax.axhline(1.0, color="#444444", linestyle="--", linewidth=1)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIZES)
    ax.set_title("D. Median Speedup Over Schoolbook Baseline")
    ax.set_xlabel("Dimension N (log2)"); ax.set_ylabel("Speedup Factor (×, log)")
    ax.grid(True, alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
