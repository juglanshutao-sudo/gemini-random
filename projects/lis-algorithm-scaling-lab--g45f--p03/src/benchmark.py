"""Single-threaded CPU-time scaling benchmark for LIS algorithms."""

from __future__ import annotations

import gc
import json
import platform
import random
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import (
    lis_dp_quadratic,
    lis_fenwick_bit,
    lis_patience_binary,
    lis_segment_tree,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SIZES = [250, 500, 1000, 2000, 4000, 8000]
DP_CAP = 2000
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_ms(fn: Callable[[], int]) -> dict[str, float | int]:
    fn()
    gc.collect()
    cal: list[float] = []
    for _ in range(3):
        t0 = time.process_time()
        fn()
        cal.append(max(time.process_time() - t0, 1e-9))
    dt = statistics.median(cal)
    loops = max(1, min(50000, int(TARGET_CPU_S / dt)))
    samples: list[float] = []
    for _ in range(REPEATS):
        s0 = time.process_time()
        for _ in range(loops):
            fn()
        s1 = time.process_time()
        samples.append(((s1 - s0) / loops) * 1e3)
    samples.sort()
    q1 = statistics.median(samples[: len(samples) // 2])
    q3 = statistics.median(samples[(len(samples) + 1) // 2 :])
    return {
        "median_ms": statistics.median(samples),
        "q1_ms": q1,
        "q3_ms": q3,
        "iqr_ms": q3 - q1,
        "loops": loops,
    }


def _make_nearly_sorted(n: int, rng: random.Random) -> list[int]:
    arr = list(range(n))
    swaps = max(1, int(0.02 * n))
    for _ in range(swaps):
        i = rng.randrange(n)
        j = min(n - 1, max(0, i + rng.randint(-8, 8)))
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def run_benchmark() -> dict:
    rng = random.Random(4503)
    regimes = {"uniform_random": [], "nearly_sorted": [], "strictly_decreasing": []}
    for n in SIZES:
        seqs = {
            "uniform_random": [rng.randrange(n * 4) for _ in range(n)],
            "nearly_sorted": _make_nearly_sorted(n, rng),
            "strictly_decreasing": list(range(n, 0, -1)),
        }
        for reg, seq in seqs.items():
            row = {"n": n, "algorithms": {}}
            algos = [
                ("Patience Binary", lis_patience_binary),
                ("Fenwick BIT", lis_fenwick_bit),
                ("Segment Tree", lis_segment_tree),
            ]
            if n <= DP_CAP:
                algos.insert(0, ("Quadratic DP O(n^2)", lis_dp_quadratic))
            for name, fn in algos:
                row["algorithms"][name] = _measure_ms(lambda f=fn, s=seq: f(s))
            regimes[reg].append(row)

    payload = {
        "benchmark": "lis-algorithm-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "sizes": SIZES,
        "dp_cap": DP_CAP,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Quadratic DP O(n^2)": ("#CC79A7", "D", ":", r"Quadratic DP $O(n^2)$"),
        "Patience Binary": ("#0072B2", "o", "-", "Patience Binary"),
        "Fenwick BIT": ("#009E73", "^", "-.", "Fenwick BIT"),
        "Segment Tree": ("#E69F00", "s", "--", "Segment Tree"),
    }
    titles = [
        ("uniform_random", "Uniform Random Sequences"),
        ("nearly_sorted", "Nearly-Sorted (2% Local Swaps)"),
        ("strictly_decreasing", "Strictly Decreasing Sequences"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls, label) in styles.items():
            pts = [(r["n"], r["algorithms"][alg]) for r in rows if alg in r["algorithms"]]
            vx = [p[0] for p in pts]
            med = [p[1]["median_ms"] for p in pts]
            q1 = [p[1]["q1_ms"] for p in pts]
            q3 = [p[1]["q3_ms"] for p in pts]
            ax.plot(vx, med, label=label, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(SIZES)
        ax.set_xticklabels([str(s) for s in SIZES])
        ax.set_xlabel("Sequence Length ($n$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        ax.text(0.04, 0.92, rf"Capped: DP $\leq$ {DP_CAP}", transform=ax.transAxes,
                fontsize=8.5, color="#445", bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel("Median CPU Time (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Longest Increasing Subsequence (LIS) Scaling Across Input Regimes (CPU Median & IQR)", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (n={last['n']}) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:22s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f}, loops={st['loops']})")
