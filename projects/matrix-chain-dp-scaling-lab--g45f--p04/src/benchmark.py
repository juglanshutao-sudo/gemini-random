"""Single-threaded CPU-time scaling benchmark for Matrix Chain Multiplication solvers."""

from __future__ import annotations

import json
import random
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import (
    mcm_bottom_up_diagonal,
    mcm_bottom_up_row_order,
    mcm_greedy_max_dim,
    mcm_top_down_memo,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SIZES = [15, 30, 45, 60, 90, 120]
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_ms(fn: Callable[[], None]) -> dict[str, float]:
    fn()
    t0 = time.process_time()
    fn()
    dt = max(time.process_time() - t0, 1e-9)
    loops = max(1, min(300, int(TARGET_CPU_S / dt)))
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
    }


def run_benchmark() -> dict:
    rng = random.Random(4504)
    regimes = {"uniform_dims": [], "skewed_log_dims": []}
    for n in SIZES:
        u_dims = [rng.randint(10, 200) for _ in range(n + 1)]
        s_dims = [int(2 ** rng.uniform(2, 11)) for _ in range(n + 1)]
        for reg, dims in [("uniform_dims", u_dims), ("skewed_log_dims", s_dims)]:
            opt_cost = mcm_bottom_up_row_order(dims)
            greedy_cost = mcm_greedy_max_dim(dims)
            gap_pct = ((greedy_cost - opt_cost) / opt_cost) * 100.0 if opt_cost else 0.0
            row = {"n": n, "greedy_gap_pct": gap_pct, "algorithms": {}}
            for name, fn in [
                ("Top-Down Memo", mcm_top_down_memo),
                ("Bottom-Up Diagonal", mcm_bottom_up_diagonal),
                ("Bottom-Up Row-Transposed", mcm_bottom_up_row_order),
                ("Greedy Max-Dim (Approx)", mcm_greedy_max_dim),
            ]:
                row["algorithms"][name] = _measure_ms(lambda f=fn, d=dims: f(d))
            regimes[reg].append(row)

    payload = {
        "benchmark": "matrix-chain-dp-scaling-lab",
        "timer": "time.process_time",
        "sizes": SIZES,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Top-Down Memo": ("#CC79A7", "D", ":"),
        "Bottom-Up Diagonal": ("#E69F00", "s", "--"),
        "Bottom-Up Row-Transposed": ("#0072B2", "o", "-"),
        "Greedy Max-Dim (Approx)": ("#009E73", "^", "-."),
    }
    titles = [
        ("uniform_dims", "Uniform Dimensions ($d_i \in [10, 200]$)"),
        ("skewed_log_dims", "Log-Skewed Dimensions ($d_i \in [4, 2048]$)"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        max_gap = max(r["greedy_gap_pct"] for r in rows)
        for alg, (color, marker, ls) in styles.items():
            vx = [r["n"] for r in rows]
            med = [r["algorithms"][alg]["median_ms"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_ms"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_ms"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_yscale("log")
        ax.set_xticks(SIZES)
        ax.set_xlabel("Chain Length ($n$ matrices)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        ax.text(0.04, 0.92, f"Greedy max cost gap: +{max_gap:.2f}%", transform=ax.transAxes,
                fontsize=8.5, color="#445", bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel("Median CPU Time (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Matrix Chain Multiplication DP vs Greedy Scaling (CPU Median & IQR)", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (n={last['n']}, greedy_gap=+{last['greedy_gap_pct']:.2f}%) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:26s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f})")
