"""Single-threaded V2 benchmark for P01 Exact Subset-Sum solvers (with IQR bands & crossover)."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import platform
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    from src.algorithms import SOLVERS
except ImportError:
    from algorithms import SOLVERS

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
DATA_DIR.mkdir(exist_ok=True)
ASSETS_DIR.mkdir(exist_ok=True)

PALETTE = {
    "MITM (Horowitz-Sahni)": "#0072B2",
    "Dense 1D DP": "#E69F00",
    "Bitset-Shift DP": "#009E73",
    "Branch-and-Bound": "#CC79A7",
}
MARKERS = {
    "MITM (Horowitz-Sahni)": "o",
    "Dense 1D DP": "s",
    "Bitset-Shift DP": "^",
    "Branch-and-Bound": "D",
}


def make_instance(n: int, max_val: int, seed: int, feasible: bool = False) -> tuple[List[int], int]:
    rng = random.Random(seed)
    if feasible:
        nums = [rng.randint(1, max_val) for _ in range(n)]
        chosen = rng.sample(nums, k=max(1, n // 2))
        target = sum(chosen)
    else:
        nums = [rng.randint(1, max(1, max_val // 2)) * 2 for _ in range(n)]
        target = (sum(nums) // 2) | 1
    return nums, target


def time_solver(fn, nums: List[int], target: int, repeats: int = 9) -> Dict:
    t0 = time.perf_counter()
    ans0, ops0 = fn(nums, target)
    probe = time.perf_counter() - t0
    inner = max(1, min(200, int(0.002 / max(probe, 1e-7))))

    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            for _ in range(inner):
                ans, _ = fn(nums, target)
            t1 = time.perf_counter()
            assert ans == ans0
            times.append(((t1 - t0) * 1000.0) / inner)
    finally:
        gc.enable()
    times.sort()
    q1 = times[len(times) // 4]
    q3 = times[(3 * len(times)) // 4]
    return {
        "reachable": ans0,
        "ops": ops0,
        "median_ms": round(statistics.median(times), 5),
        "p25_ms": round(q1, 5),
        "p75_ms": round(q3, 5),
        "iqr_ms": round(q3 - q1, 5),
        "min_ms": round(times[0], 5),
        "max_ms": round(times[-1], 5),
    }


def run_benchmark() -> Dict:
    n_values = [12, 16, 20, 24]
    regime_a = []
    for n in n_values:
        nums, target = make_instance(n=n, max_val=400, seed=4300 + n, feasible=False)
        row = {"n": n, "target": target, "solvers": {}}
        answers = set()
        for name, fn in SOLVERS.items():
            res = time_solver(fn, nums, target, repeats=9)
            row["solvers"][name] = res
            answers.add(res["reachable"])
        assert len(answers) == 1
        regime_a.append(row)

    # Panel B: Fixed base structure scaled by factor so BnB is not confounded by lucky seeds,
    # extending up to target ~1.1M to expose the MITM vs Bitset-Shift DP crossover!
    base_nums, _ = make_instance(n=20, max_val=200, seed=4401, feasible=False)
    scales = [1, 10, 100, 1000]
    regime_b = []
    for sc in scales:
        nums = [x * sc for x in base_nums]
        target = (sum(nums) // 2) | 1
        row = {"n": 20, "scale": sc, "target": target, "solvers": {}}
        answers = set()
        for name, fn in SOLVERS.items():
            if name == "Dense 1D DP" and target > 150_000:
                row["solvers"][name] = None
                continue
            res = time_solver(fn, nums, target, repeats=7)
            row["solvers"][name] = res
            answers.add(res["reachable"])
        assert len(answers) == 1
        regime_b.append(row)

    payload = {
        "benchmark": "P01 Exact Subset-Sum Solvers (V2 Single-Threaded)",
        "env": {"python": sys.version.split()[0], "platform": platform.platform()},
        "note": "Bitset-Shift DP leverages CPython big-int bit-parallelism O(nT/w); Dense 1D DP skipped for T>150k.",
        "regime_a_n_scaling": regime_a,
        "regime_b_target_scaling": regime_b,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.3), dpi=150)

    ns = [r["n"] for r in payload["regime_a_n_scaling"]]
    for name in SOLVERS:
        ys = [r["solvers"][name]["median_ms"] for r in payload["regime_a_n_scaling"]]
        lo = [r["solvers"][name]["p25_ms"] for r in payload["regime_a_n_scaling"]]
        hi = [r["solvers"][name]["p75_ms"] for r in payload["regime_a_n_scaling"]]
        ax1.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
        ax1.fill_between(ns, lo, hi, color=PALETTE[name], alpha=0.14)
    ax1.set_xticks(ns)
    ax1.set_yscale("log")
    ax1.set_title(r"Panel A: Scaling $n$ ($M=400$, Infeasible, IQR Shaded)", fontsize=10.8, pad=10)
    ax1.set_xlabel(r"Number of items $n$", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    for name in SOLVERS:
        xs, ys, lo, hi = [], [], [], []
        for r in payload["regime_b_target_scaling"]:
            val = r["solvers"][name]
            if val is not None:
                xs.append(r["target"])
                ys.append(val["median_ms"])
                lo.append(val["p25_ms"])
                hi.append(val["p75_ms"])
        ax2.plot(xs, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
        ax2.fill_between(xs, lo, hi, color=PALETTE[name], alpha=0.14)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_title(r"Panel B: Scaling Target $T$ (Fixed $n=20$, Scaled Instance)", fontsize=10.8, pad=10)
    ax2.set_xlabel(r"Target sum $T$ (log scale)", fontsize=10)
    ax2.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Exact Subset-Sum Benchmark: Exponential vs Pseudo-Polynomial Crossover (V2)", fontsize=12.8, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.1)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.25)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    run_benchmark()
    print("P01 V2 benchmark complete.")
