"""Single-threaded CPU-time & iteration scaling benchmark for 1D Root-Finding algorithms."""

from __future__ import annotations

import gc
import json
import math
import platform
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import root_bisection, root_brent, root_newton, root_secant

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

TOLS = [1e-3, 1e-5, 1e-7, 1e-9, 1e-11, 1e-13]
REPEATS = 9
TARGET_CPU_S = 0.012


def _measure_us(fn: Callable[[], tuple[float, int]]) -> dict[str, float | int]:
    _, iters = fn()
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
        samples.append(((s1 - s0) / loops) * 1e6)
    samples.sort()
    q1 = statistics.median(samples[: len(samples) // 2])
    q3 = statistics.median(samples[(len(samples) + 1) // 2 :])
    return {
        "median_us": statistics.median(samples),
        "q1_us": q1,
        "q3_us": q3,
        "iqr_us": q3 - q1,
        "iterations": iters,
        "loops": loops,
    }


def run_benchmark() -> dict:
    problems = {
        "smooth_cubic": (
            lambda x: x * x * x - 2.0 * x - 5.0,
            lambda x: 3.0 * x * x - 2.0,
            1.0, 3.0, 2.8,
        ),
        "transcendental_exp": (
            lambda x: math.exp(x) - 3.0 * x - 2.0,
            lambda x: math.exp(x) - 3.0,
            1.0, 3.0, 2.9,
        ),
        "triple_root_slow": (
            lambda x: (x - 1.25) ** 3,
            lambda x: 3.0 * (x - 1.25) ** 2,
            0.0, 3.0, 2.8,
        ),
    }
    regimes = {k: [] for k in problems}
    for key, (f, df, a, b, x0) in problems.items():
        for tol in TOLS:
            row = {"tol": tol, "algorithms": {}}
            for name, fn in [
                ("Bisection", lambda t=tol: root_bisection(f, a, b, t)),
                ("Secant", lambda t=tol: root_secant(f, x0, x0 - 0.15, t)),
                ("Newton-Raphson", lambda t=tol: root_newton(f, df, x0, t)),
                ("Brent-Dekker", lambda t=tol: root_brent(f, a, b, t)),
            ]:
                row["algorithms"][name] = _measure_us(fn)
            regimes[key].append(row)

    payload = {
        "benchmark": "root-finding-scalar-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "tolerances": TOLS,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Bisection": ("#CC79A7", "D", ":"),
        "Secant": ("#E69F00", "s", "--"),
        "Newton-Raphson": ("#0072B2", "o", "-"),
        "Brent-Dekker": ("#009E73", "^", "-."),
    }
    titles = [
        ("smooth_cubic", r"Smooth Cubic ($x^3 - 2x - 5 = 0$)"),
        ("transcendental_exp", r"Transcendental ($e^x - 3x - 2 = 0$)"),
        ("triple_root_slow", r"Triple Root ($(x - 1.25)^3 = 0$)"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls) in styles.items():
            vx = [int(round(-math.log10(r["tol"]))) for r in rows]
            med = [r["algorithms"][alg]["median_us"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_us"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_us"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_yscale("log")
        ax.set_xticks([3, 5, 7, 9, 11, 13])
        ax.set_xticklabels([f"$10^{{-{k}}}$" for k in (3, 5, 7, 9, 11, 13)])
        ax.set_xlabel(r"Target Tolerance ($\epsilon$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        if key == "triple_root_slow":
            ax.text(0.04, 0.92, "Multiplicity $m=3$: Newton degrades\nfrom quadratic to linear convergence",
                    transform=ax.transAxes, fontsize=8.2, color="#445", va="top",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel(r"Median CPU Time per Solve ($\mu$s, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Scalar Root-Finding Convergence Scaling Across Precision Targets (CPU Median & IQR)", fontsize=12.5, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (tol={last['tol']:.0e}) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:18s}: {st['median_us']:8.3f} us (iters={st['iterations']}, IQR {st['iqr_us']:.3f})")
