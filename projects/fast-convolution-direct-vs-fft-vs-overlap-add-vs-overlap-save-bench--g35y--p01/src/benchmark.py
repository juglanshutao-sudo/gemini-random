"""Run P01 1D Fast Convolution Benchmark & generate 4-panel Median +/- IQR figure."""
from __future__ import annotations
import csv
import gc
import json
import os
import statistics
import time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from src.conv_engines import ENGINES, conv_direct

ROOT = Path(__file__).resolve().parents[1]
SEEDS = [11, 23, 37, 53, 71]
SIGNAL_LENS = [512, 2048, 8192, 32768]
KERNEL_LENS = [16, 64, 256]
REPEATS = 5


def _time_fn(fn, x, h) -> float:
    fn(x, h)  # warmup
    times = []
    for _ in range(REPEATS):
        gc.collect()
        gc.disable()
        t0 = time.perf_counter()
        fn(x, h)
        t1 = time.perf_counter()
        gc.enable()
        times.append((t1 - t0) * 1000.0)
    return statistics.median(times)


def run() -> None:
    records = []
    rng_order = np.random.default_rng(2026)
    names = list(ENGINES.keys())
    for klen in KERNEL_LENS:
        for slen in SIGNAL_LENS:
            for seed in SEEDS:
                rng = np.random.default_rng(seed * 1000 + slen + klen)
                x = rng.standard_normal(slen)
                h = rng.standard_normal(klen)
                ref = conv_direct(x, h)
                order = list(names)
                rng_order.shuffle(order)
                for name in order:
                    fn = ENGINES[name]
                    t_ms = _time_fn(fn, x, h)
                    y = fn(x, h)
                    max_err = float(np.max(np.abs(y - ref)))
                    rel_err = float(np.linalg.norm(y - ref) / max(np.linalg.norm(ref), 1e-15))
                    records.append({
                        "signal_len": slen,
                        "kernel_len": klen,
                        "seed": seed,
                        "method": name,
                        "time_ms": round(t_ms, 5),
                        "max_abs_err": max_err,
                        "rel_l2_err": rel_err,
                    })

    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with (ROOT / "data/benchmark_raw.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)
    (ROOT / "data/benchmark_results.json").write_text(
        json.dumps({"seeds": SEEDS, "signal_lens": SIGNAL_LENS, "kernel_lens": KERNEL_LENS, "records": records}, indent=2),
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
        "Direct Time-Domain": "#D55E00",
        "Single-Shot FFT": "#009E73",
        "Overlap-Add (OLA)": "#0072B2",
        "Overlap-Save (OLS)": "#CC79A7",
    }
    markers = {
        "Direct Time-Domain": "o",
        "Single-Shot FFT": "s",
        "Overlap-Add (OLA)": "^",
        "Overlap-Save (OLS)": "D",
    }
    methods = list(colors.keys())
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), dpi=160)
    fig.suptitle("1D Fast Convolution Benchmark — Median ± IQR (5 Seeds × 5 Repeats)", fontsize=14, fontweight="bold", y=0.98)

    # Panel A: Scaling vs Signal Length at K=256
    ax = axes[0, 0]
    for m in methods:
        ys, lo, hi = [], [], []
        for n in SIGNAL_LENS:
            sub = [r["time_ms"] for r in records if r["kernel_len"] == 256 and r["signal_len"] == n and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.errorbar(SIGNAL_LENS, ys, yerr=[lo, hi], color=colors[m], marker=markers[m], linewidth=2, capsize=3, label=m)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIGNAL_LENS)
    ax.set_title("A. Runtime Scaling vs Signal Length N (Kernel K = 256)")
    ax.set_xlabel("Signal Length N (log2)"); ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, alpha=0.25)

    # Panel B: Kernel Length Sensitivity at N=32768
    ax = axes[0, 1]
    x_pos = np.arange(len(KERNEL_LENS))
    width = 0.19
    for idx, m in enumerate(methods):
        ys, lo, hi = [], [], []
        for k in KERNEL_LENS:
            sub = [r["time_ms"] for r in records if r["signal_len"] == 32768 and r["kernel_len"] == k and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(dlo); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.5) * width, ys, width, yerr=[lo, hi], color=colors[m], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels([f"K = {k}" for k in KERNEL_LENS])
    ax.set_title("B. Kernel Length Sensitivity at N = 32,768")
    ax.set_ylabel("Wall Time (ms, log)")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel C: Speedup over Direct Time-Domain at K=256
    ax = axes[1, 0]
    for m in methods[1:]:
        sp = []
        for n in SIGNAL_LENS:
            d_med = statistics.median([r["time_ms"] for r in records if r["kernel_len"] == 256 and r["signal_len"] == n and r["method"] == "Direct Time-Domain"])
            m_med = statistics.median([r["time_ms"] for r in records if r["kernel_len"] == 256 and r["signal_len"] == n and r["method"] == m])
            sp.append(d_med / max(m_med, 1e-9))
        ax.plot(SIGNAL_LENS, sp, color=colors[m], marker=markers[m], linewidth=2)
    ax.axhline(1.0, color="#444444", linestyle="--", linewidth=1)
    ax.set_xscale("log", base=2); ax.set_yscale("log")
    ax.set_xticks(SIGNAL_LENS)
    ax.set_title("C. Median Speedup Over Direct Time-Domain (K = 256)")
    ax.set_xlabel("Signal Length N (log2)"); ax.set_ylabel("Speedup Factor (×, log)")
    ax.grid(True, alpha=0.25)

    # Panel D: Numerical Accuracy (Relative L2 Error vs Direct) at N=32768
    ax = axes[1, 1]
    for idx, m in enumerate(methods[1:]):
        ys, lo, hi = [], [], []
        for k in KERNEL_LENS:
            sub = [max(r["rel_l2_err"], 1e-17) for r in records if r["signal_len"] == 32768 and r["kernel_len"] == k and r["method"] == m]
            med, dlo, dhi = _med_iqr(sub)
            ys.append(med); lo.append(min(dlo, med * 0.9)); hi.append(dhi)
        ax.bar(x_pos + (idx - 1.0) * 0.24, ys, 0.24, yerr=[lo, hi], color=colors[m], alpha=0.9, capsize=2.5)
    ax.set_yscale("log")
    ax.set_xticks(x_pos); ax.set_xticklabels([f"K = {k}" for k in KERNEL_LENS])
    ax.set_title("D. Relative L2 Error vs Direct Reference (N = 32,768)")
    ax.set_ylabel("Relative L2 Error (log)")
    ax.grid(True, axis="y", alpha=0.25)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.935), ncol=4, frameon=True, fontsize=10)
    plt.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(ROOT / "assets/benchmark.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    run()
