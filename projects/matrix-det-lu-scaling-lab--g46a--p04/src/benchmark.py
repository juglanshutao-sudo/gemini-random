"""Single-threaded CPU-time scaling benchmark for Matrix Determinant algorithms."""

from __future__ import annotations

import gc
import json
import math
import platform
import random
import statistics
import time
from pathlib import Path
from typing import Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.algorithms import det_bareiss_exact, det_cholesky_spd, det_lu_pivot, det_qr_householder

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SIZES = [8, 16, 24, 32, 48, 64]
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_ms(fn: Callable[[], float | int]) -> dict[str, float | int]:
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


def _make_spd_int(n: int, rng: random.Random) -> list[list[int]]:
    # Strictly diagonally dominant symmetric integer matrix -> guaranteed SPD by Gershgorin
    a = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            v = rng.randint(-3, 3)
            a[i][j] = v
            a[j][i] = v
    for i in range(n):
        row_sum = sum(abs(a[i][j]) for j in range(n) if j != i)
        a[i][i] = row_sum + rng.randint(2, 5)
    return a


def _make_general_int(n: int, rng: random.Random) -> list[list[int]]:
    return [[rng.randint(-5, 5) for _ in range(n)] for _ in range(n)]


def run_benchmark() -> dict:
    rng = random.Random(4604)
    regimes = {"spd_int_diag_dom": [], "general_int_dense": []}
    for n in SIZES:
        spd = _make_spd_int(n, rng)
        gen = _make_general_int(n, rng)

        row1 = {"n": n, "algorithms": {}}
        for name, fn in [
            ("LU Partial Pivot", lambda m=spd: det_lu_pivot(m)),
            ("Bareiss Exact Int", lambda m=spd: det_bareiss_exact(m)),
            ("QR Householder", lambda m=spd: det_qr_householder(m)),
            ("Cholesky (SPD)", lambda m=spd: det_cholesky_spd(m)),
        ]:
            row1["algorithms"][name] = _measure_ms(fn)
        regimes["spd_int_diag_dom"].append(row1)

        row2 = {"n": n, "algorithms": {}}
        for name, fn in [
            ("LU Partial Pivot", lambda m=gen: det_lu_pivot(m)),
            ("Bareiss Exact Int", lambda m=gen: det_bareiss_exact(m)),
            ("QR Householder", lambda m=gen: det_qr_householder(m)),
        ]:
            row2["algorithms"][name] = _measure_ms(fn)
        regimes["general_int_dense"].append(row2)

    payload = {
        "benchmark": "matrix-det-lu-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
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
        "LU Partial Pivot": ("#0072B2", "o", "-"),
        "Bareiss Exact Int": ("#CC79A7", "D", ":"),
        "QR Householder": ("#E69F00", "s", "--"),
        "Cholesky (SPD)": ("#009E73", "^", "-."),
    }
    titles = [
        ("spd_int_diag_dom", "Symmetric Positive-Definite Integer Matrices"),
        ("general_int_dense", "General Dense Integer Matrices (Non-SPD)"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls) in styles.items():
            pts = [(r["n"], r["algorithms"][alg]) for r in rows if alg in r["algorithms"]]
            if not pts:
                continue
            vx = [p[0] for p in pts]
            med = [p[1]["median_ms"] for p in pts]
            q1 = [p[1]["q1_ms"] for p in pts]
            q3 = [p[1]["q3_ms"] for p in pts]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(SIZES)
        ax.set_xticklabels([str(s) for s in SIZES])
        ax.set_xlabel(r"Matrix Dimension ($n \times n$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        if key == "general_int_dense":
            ax.text(0.04, 0.92, "Cholesky: N/A (non-SPD)\nBareiss grows with BigInt bit-width",
                    transform=ax.transAxes, fontsize=8.2, color="#445", va="top",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel("Median CPU Time (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Matrix Determinant Algorithm Scaling: Float Factorizations vs Exact Bareiss (CPU Median & IQR)", fontsize=12.5, fontweight="bold", y=0.98)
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
            print(f"  {alg:20s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f}, loops={st['loops']})")
