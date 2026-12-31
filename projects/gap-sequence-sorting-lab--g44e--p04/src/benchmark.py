"""V2 single-threaded reproducible benchmark for Gap-Sequence vs Elementary Sorts using CPU process_time."""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"

import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.algorithms import (
    cocktail_shaker_sort,
    comb_sort,
    shell_sort_ciura,
    shell_sort_knuth,
)

PALETTE = {
    "Shell Sort (Ciura)": ("#0072B2", "o", "-", 6),
    "Shell Sort (Knuth)": ("#E69F00", "s", "--", 5),
    "Comb Sort (1.3x)": ("#009E73", "^", "-.", 4),
    "Cocktail Shaker Sort": ("#CC79A7", "D", ":", 3),
}


def _gen_arrays(n: int, regime: str, seed: int) -> list[list[int]]:
    rng = random.Random(seed)
    if regime == "random":
        return [[rng.randrange(n * 10) for _ in range(n)] for _ in range(3)]
    if regime == "nearly_sorted":
        out = []
        for _ in range(3):
            arr = list(range(n))
            swaps = max(1, n // 40)
            for _ in range(swaps):
                i = rng.randrange(n)
                j = min(n - 1, max(0, i + rng.randint(-5, 5)))
                arr[i], arr[j] = arr[j], arr[i]
            out.append(arr)
        return out
    return [list(range(n, 0, -1))]


def _time_batch(fn, arrays: list[list[int]], repeats: int = 9, target_ms: float = 15.0) -> dict:
    sink = fn(arrays[0])[0]

    iters = 1
    while iters < 128:
        probes = []
        for _ in range(3):
            gc.collect()
            was_en = gc.isenabled()
            gc.disable()
            try:
                t0 = time.process_time()
                for _ in range(iters):
                    for a in arrays:
                        sink ^= fn(a)[0]
                probes.append((time.process_time() - t0) * 1000.0)
            finally:
                if was_en:
                    gc.enable()
        if statistics.median(probes) >= target_ms:
            break
        iters *= 2

    samples_ms = []
    total = iters * len(arrays)
    for _ in range(repeats):
        gc.collect()
        was_en = gc.isenabled()
        gc.disable()
        try:
            t0 = time.process_time()
            for _ in range(iters):
                for a in arrays:
                    sink ^= fn(a)[0]
            elapsed_ms = (time.process_time() - t0) * 1000.0 / total
        finally:
            if was_en:
                gc.enable()
        samples_ms.append(elapsed_ms)

    samples_ms.sort()
    p25 = float(np.percentile(samples_ms, 25))
    p50 = float(statistics.median(samples_ms))
    p75 = float(np.percentile(samples_ms, 75))
    return {
        "median_ms": round(p50, 4),
        "p25_ms": round(p25, 4),
        "p75_ms": round(p75, 4),
        "iqr_ms": round(p75 - p25, 4),
        "min_ms": round(samples_ms[0], 4),
        "max_ms": round(samples_ms[-1], 4),
        "iters": iters,
        "checksum_bit": sink & 1,
    }


def run_benchmark() -> dict:
    sizes = [250, 500, 1000, 2000, 4000, 8000]
    algos = [
        ("Shell Sort (Ciura)", shell_sort_ciura, 8000),
        ("Shell Sort (Knuth)", shell_sort_knuth, 8000),
        ("Comb Sort (1.3x)", comb_sort, 8000),
        ("Cocktail Shaker Sort", cocktail_shaker_sort, 2000),
    ]
    results = {
        "meta": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "clock": "time.process_time",
            "clock_resolution_s": time.get_clock_info("process_time").resolution,
            "single_threaded": True,
            "repeats": 9,
            "target_ms": 15.0,
            "sizes": sizes,
            "caps_n": {"random": {"Cocktail Shaker Sort": 2000}, "reversed": {"Cocktail Shaker Sort": 2000}},
        },
        "regimes": {},
    }

    for regime in ("random", "nearly_sorted", "reversed"):
        reg_data = {name: [] for name, _, _ in algos}
        for n in sizes:
            arrays = _gen_arrays(n, regime, seed=4404 + n)
            expected = sorted(arrays[0])
            for name, fn, max_n in algos:
                if regime != "nearly_sorted" and n > max_n:
                    continue
                assert fn(arrays[0]) == expected
                stats = _time_batch(fn, arrays)
                stats["n"] = n
                reg_data[name].append(stats)
        results["regimes"][regime] = reg_data

    root = Path(__file__).resolve().parent.parent
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "assets").mkdir(parents=True, exist_ok=True)
    with open(root / "data" / "benchmark_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    _plot(results, root / "assets" / "benchmark.png")
    return results


def _plot(results: dict, out_path: Path) -> None:
    sizes = results["meta"]["sizes"]
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8), dpi=160, sharey=True)
    titles = [
        ("random", "Uniform Random Arrays (3 Seeds)"),
        ("nearly_sorted", "Nearly-Sorted (2.5% Local Swaps)"),
        ("reversed", "Strictly Reversed Arrays"),
    ]
    for idx, (ax, (reg_key, title)) in enumerate(zip(axes, titles)):
        reg = results["regimes"][reg_key]
        for name, (color, marker, ls, zo) in PALETTE.items():
            rows = reg[name]
            xs = [r["n"] for r in rows]
            med = [r["median_ms"] for r in rows]
            p25 = [r["p25_ms"] for r in rows]
            p75 = [r["p75_ms"] for r in rows]
            ax.plot(xs, med, label=name, color=color, marker=marker, linestyle=ls,
                    linewidth=2.0, markersize=6, zorder=zo,
                    markerfacecolor="white" if ls == "--" else color)
            ax.fill_between(xs, p25, p75, color=color, alpha=0.14, zorder=zo - 2)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(sizes)
        ax.set_xticklabels([str(s) for s in sizes], fontsize=8.5)
        ax.set_xlabel("Array Size (n)", fontsize=10)
        if idx == 0:
            ax.set_ylabel("Median CPU Sort Time (ms, log)", fontsize=9.5)
        if reg_key in ("random", "reversed"):
            ax.text(0.03, 0.96, "Capped: Cocktail <=2000", transform=ax.transAxes,
                    fontsize=8.0, va="top", color="#475569",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#cbd5e1", alpha=0.88))
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.55)
        ax.grid(True, which="minor", linestyle=":", alpha=0.22)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.955), fontsize=9.5)
    fig.suptitle("Gap-Sequence vs Elementary Sorting Scaling (CPU Median & IQR)",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(out_path, bbox_inches="tight", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("random", "nearly_sorted", "reversed"):
        print(f"=== {reg} ===")
        for name, rows in res["regimes"][reg].items():
            r = rows[-1]
            print(f"  {name:22s} (n={r['n']:4d}): {r['median_ms']:8.4f} ms (IQR {r['iqr_ms']:.4f})")
