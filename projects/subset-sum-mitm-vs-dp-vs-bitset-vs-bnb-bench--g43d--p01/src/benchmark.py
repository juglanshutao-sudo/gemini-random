"""Single-threaded benchmark for P01 Exact Subset-Sum solvers."""
from __future__ import annotations

import os
for _env in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_env] = "1"

import gc
import json
import random
import statistics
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
    # Use odd numbers + even target when infeasible to create genuine worst-case search
    if feasible:
        nums = [rng.randint(1, max_val) for _ in range(n)]
        chosen = rng.sample(nums, k=max(1, n // 2))
        target = sum(chosen)
    else:
        nums = [rng.randint(1, max_val // 2) * 2 for _ in range(n)]
        # Odd target with all-even items is provably infeasible and forces full search
        target = (sum(nums) // 2) | 1
    return nums, target


def time_solver(fn, nums: List[int], target: int, repeats: int = 5):
    # Warmup
    ans0, ops0 = fn(nums, target)
    times = []
    gc.collect()
    gc.disable()
    try:
        for _ in range(repeats):
            t0 = time.perf_counter()
            ans, ops = fn(nums, target)
            t1 = time.perf_counter()
            assert ans == ans0
            times.append((t1 - t0) * 1000.0)
    finally:
        gc.enable()
    return {
        "reachable": ans0,
        "ops": ops0,
        "median_ms": statistics.median(times),
        "min_ms": min(times),
        "max_ms": max(times),
    }


def run_benchmark() -> Dict:
    # Regime A: Scaling item count n at moderate target (max_val=400, infeasible worst-case)
    n_values = [12, 16, 20, 24]
    regime_a = []
    for n in n_values:
        nums, target = make_instance(n=n, max_val=400, seed=4300 + n, feasible=False)
        row = {"n": n, "target": target, "solvers": {}}
        answers = set()
        for name, fn in SOLVERS.items():
            res = time_solver(fn, nums, target, repeats=5)
            row["solvers"][name] = res
            answers.add(res["reachable"])
        assert len(answers) == 1, f"Disagreement at n={n}: {answers}"
        regime_a.append(row)

    # Regime B: Scaling value magnitude M (target grows from ~1e3 to ~1.5e5) at fixed n=22
    m_values = [200, 1000, 5000, 20000]
    regime_b = []
    for m in m_values:
        nums, target = make_instance(n=22, max_val=m, seed=4400 + m, feasible=False)
        row = {"n": 22, "max_val": m, "target": target, "solvers": {}}
        answers = set()
        for name, fn in SOLVERS.items():
            res = time_solver(fn, nums, target, repeats=3)
            row["solvers"][name] = res
            answers.add(res["reachable"])
        assert len(answers) == 1, f"Disagreement at M={m}: {answers}"
        regime_b.append(row)

    payload = {
        "benchmark": "P01 Exact Subset-Sum Solvers (Single-Threaded)",
        "regime_a_n_scaling": regime_a,
        "regime_b_target_scaling": regime_b,
    }
    (DATA_DIR / "benchmark_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    plot_results(payload)
    return payload


def plot_results(payload: Dict) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.2), dpi=150)

    ns = [r["n"] for r in payload["regime_a_n_scaling"]]
    for name in SOLVERS:
        ys = [r["solvers"][name]["median_ms"] for r in payload["regime_a_n_scaling"]]
        ax1.plot(ns, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax1.set_yscale("log")
    ax1.set_title(r"Regime A: Scaling $n$ ($M=400$, Infeasible Worst-Case)", fontsize=11, pad=10)
    ax1.set_xlabel(r"Number of items $n$", fontsize=10)
    ax1.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax1.grid(True, which="both", linestyle="--", alpha=0.35)

    targets = [r["target"] for r in payload["regime_b_target_scaling"]]
    for name in SOLVERS:
        ys = [r["solvers"][name]["median_ms"] for r in payload["regime_b_target_scaling"]]
        ax2.plot(targets, ys, label=name, color=PALETTE[name], marker=MARKERS[name], linewidth=2.2, markersize=6.5)
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_title(r"Regime B: Scaling Target $T$ (Fixed $n=22$, Infeasible)", fontsize=11, pad=10)
    ax2.set_xlabel(r"Target sum $T$ (log scale)", fontsize=10)
    ax2.set_ylabel("Median Wall Time (ms, log scale)", fontsize=10)
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)

    handles, labels = ax1.get_legend_handles_labels()
    fig.suptitle("Exact Subset-Sum Benchmark: Exponential vs Pseudo-Polynomial Crossover", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=True, bbox_to_anchor=(0.5, 0.915), fontsize=9.2)
    fig.subplots_adjust(top=0.79, bottom=0.13, left=0.08, right=0.97, wspace=0.26)
    fig.savefig(ASSETS_DIR / "benchmark.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    print("P01 benchmark complete:", len(res["regime_a_n_scaling"]), "A,", len(res["regime_b_target_scaling"]), "B")
