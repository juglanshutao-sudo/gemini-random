"""Single-threaded benchmark for P03 Prime Sieve algorithms."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import statistics
import time
from pathlib import Path
from typing import Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import SIEVES
except ImportError:
    from algorithms import SIEVES

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

PALETTE = {
    "Eratosthenes (Odd)": "#0072B2",
    "Segmented Eratosthenes": "#E69F00",
    "Euler Linear Sieve": "#009E73",
    "Sieve of Atkin": "#CC79A7",
}
MARKERS = {
    "Eratosthenes (Odd)": "o",
    "Segmented Eratosthenes": "s",
    "Euler Linear Sieve": "^",
    "Sieve of Atkin": "D",
}


def time_sieve(fn, n: int, repeats: int = 5) -> Dict:
    p0, ops0 = fn(n)
    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            p1, ops1 = fn(n)
            t1 = time.perf_counter()
            assert len(p1) == len(p0)
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    return {
        "prime_count": len(p0),
        "ops": ops0,
        "ops_per_n": round(ops0 / n, 4),
        "median_ms": statistics.median(times),
    }


def run_benchmark() -> Dict:
    limits = [10_000, 30_000, 100_000, 300_000]
    rows = []
    for n in limits:
        row = {"n": n, "sieves": {}}
        ref_count = None
        for name, fn in SIEVES.items():
            res = time_sieve(fn, n, repeats=5)
            row["sieves"][name] = res
            if ref_count is None:
                ref_count = res["prime_count"]
            else:
                assert res["prime_count"] == ref_count
        rows.append(row)

    payload = {"benchmark": "P03 Prime Sieves (Single-Threaded Pure Python)", "scaling": rows}
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=150)

    ns = [r["n"] for r in payload["scaling"]]
    for name in SIEVES:
        ys = [r["sieves"][name]["median_ms"] for r in payload["scaling"]]
        ax1.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_title(r"Panel A: Median Wall Time vs Limit $N$", fontsize=11, pad=10)
    ax1.set_xlabel(r"Upper bound $N$ (log scale)", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    for name in SIEVES:
        ys = [r["sieves"][name]["ops_per_n"] for r in payload["scaling"]]
        ax2.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax2.set_xscale("log")
    ax2.set_title(r"Panel B: Marking / Toggle Operations per Integer ($ops / N$)", fontsize=11, pad=10)
    ax2.set_xlabel(r"Upper bound $N$ (log scale)", fontsize=10)
    ax2.set_ylabel(r"Marking / Toggle Ops per $N$", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Prime Sieve Benchmark: Constant Factors vs Asymptotic Marking Complexity", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.2)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    print("P03 benchmark complete:", len(res["scaling"]), "limits")
