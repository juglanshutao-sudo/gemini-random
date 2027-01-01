"""Single-threaded CPU-time scaling benchmark for Unbounded Coin Change solvers."""

from __future__ import annotations

import gc
import json
import platform
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import (
    coin_change_bfs,
    coin_change_bottom_up,
    coin_change_branch_and_bound,
    coin_change_top_down_memo,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

AMOUNTS = [100, 250, 500, 1000, 2000, 4000]
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_ms(fn: Callable[[], int]) -> dict[str, float | int]:
    fn()
    gc.collect()
    cal = []
    for _ in range(3):
        t0 = time.process_time()
        fn()
        cal.append(max(time.process_time() - t0, 1e-9))
    dt = statistics.median(cal)
    loops = max(1, min(50000, int(TARGET_CPU_S / dt)))
    samples = []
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


def run_benchmark() -> dict:
    coin_sets = {
        "canonical_us": [1, 5, 10, 25, 50, 100],
        "non_canonical_dense": [1, 3, 4, 7, 13, 29, 53],
        "prime_large_gap": [7, 11, 19, 37, 73, 139],
    }
    regimes = {k: [] for k in coin_sets}
    for key, coins in coin_sets.items():
        for amt in AMOUNTS:
            row = {"amount": amt, "algorithms": {}}
            for name, fn in [
                ("Bottom-Up 1D DP", lambda c=coins, a=amt: coin_change_bottom_up(c, a)),
                ("Top-Down Memo", lambda c=coins, a=amt: coin_change_top_down_memo(c, a)),
                ("BFS Shortest-Path", lambda c=coins, a=amt: coin_change_bfs(c, a)),
                ("Branch & Bound", lambda c=coins, a=amt: coin_change_branch_and_bound(c, a)),
            ]:
                row["algorithms"][name] = _measure_ms(fn)
            regimes[key].append(row)

    payload = {
        "benchmark": "coin-change-dp-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "amounts": AMOUNTS,
        "coin_sets": coin_sets,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Bottom-Up 1D DP": ("#0072B2", "o", "-"),
        "Top-Down Memo": ("#CC79A7", "D", ":"),
        "BFS Shortest-Path": ("#E69F00", "s", "--"),
        "Branch & Bound": ("#009E73", "^", "-."),
    }
    titles = [
        ("canonical_us", "Canonical US Coins ([1,5,10,25,50,100])"),
        ("non_canonical_dense", "Non-Canonical ([1,3,4,7,13,29,53])"),
        ("prime_large_gap", "Prime Denominations ([7,11,19,37,73,139])"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls) in styles.items():
            vx = [r["amount"] for r in rows]
            med = [r["algorithms"][alg]["median_ms"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_ms"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_ms"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(AMOUNTS)
        ax.set_xticklabels([str(a) for a in AMOUNTS])
        ax.set_xlabel("Target Amount ($A$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
    axes[0].set_ylabel("Median CPU Time (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Unbounded Coin Change Solver Scaling Across Denomination Systems (CPU Median & IQR)", fontsize=12.5, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (A={last['amount']}) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:20s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f}, loops={st['loops']})")
