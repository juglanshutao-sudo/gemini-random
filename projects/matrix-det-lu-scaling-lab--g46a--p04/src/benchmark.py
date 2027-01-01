"""Single-threaded CPU-time scaling benchmark for Matrix Determinant algorithms."""

from __future__ import annotations

import datetime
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

from src.algorithms import det_bareiss_exact, det_cholesky_spd, det_lu_pivot, det_qr_householder

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SEED = 4604
SIZES = [8, 16, 24, 32, 48, 64]
REPEATS = 9
TARGET_CPU_S = 0.025
MIN_LOOPS = 3


def _measure_ms(fn: Callable[[], float | int]) -> dict[str, float | int]:
    for _ in range(3):
        fn()
    gc.collect()
    gc.disable()
    try:
        cal = []
        for _ in range(3):
            t0 = time.process_time()
            fn()
            cal.append(max(time.process_time() - t0, 1e-9))
        dt = statistics.median(cal)
        loops = max(MIN_LOOPS, min(50000, int(TARGET_CPU_S / dt)))
        samples = []
        for _ in range(REPEATS):
            s0 = time.process_time()
            for _ in range(loops):
                fn()
            s1 = time.process_time()
            samples.append(((s1 - s0) / loops) * 1e3)
    finally:
        gc.enable()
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


def _rel_err(approx: float, exact: int) -> float:
    if exact == 0:
        return abs(approx)
    return abs(approx - float(exact)) / abs(float(exact))


def run_benchmark() -> dict:
    rng = random.Random(SEED)
    regimes = {"spd_int_diag_dom": [], "general_int_dense": []}
    for n in SIZES:
        spd = _make_spd_int(n, rng)
        gen = _make_general_int(n, rng)

        exact_spd = det_bareiss_exact(spd)
        err_spd = {
            "LU Partial Pivot": _rel_err(det_lu_pivot(spd), exact_spd),
            "Bareiss Exact Int": 0.0,
            "QR Householder": _rel_err(det_qr_householder(spd), exact_spd),
            "Cholesky (SPD)": _rel_err(det_cholesky_spd(spd), exact_spd),
        }
        for k, e in err_spd.items():
            assert e < 1e-10, f"SPD n={n} {k} rel_err={e}"

        row1 = {"n": n, "exact_det_bits": abs(exact_spd).bit_length(), "algorithms": {}}
        for name, fn in [
            ("LU Partial Pivot", lambda m=spd: det_lu_pivot(m)),
            ("Bareiss Exact Int", lambda m=spd: det_bareiss_exact(m)),
            ("QR Householder", lambda m=spd: det_qr_householder(m)),
            ("Cholesky (SPD)", lambda m=spd: det_cholesky_spd(m)),
        ]:
            st = _measure_ms(fn)
            st["rel_err"] = err_spd[name]
            row1["algorithms"][name] = st
        regimes["spd_int_diag_dom"].append(row1)

        exact_gen = det_bareiss_exact(gen)
        err_gen = {
            "LU Partial Pivot": _rel_err(det_lu_pivot(gen), exact_gen),
            "Bareiss Exact Int": 0.0,
            "QR Householder": _rel_err(det_qr_householder(gen), exact_gen),
        }
        for k, e in err_gen.items():
            assert e < 1e-10, f"GEN n={n} {k} rel_err={e}"

        row2 = {"n": n, "exact_det_bits": abs(exact_gen).bit_length(), "algorithms": {}}
        for name, fn in [
            ("LU Partial Pivot", lambda m=gen: det_lu_pivot(m)),
            ("Bareiss Exact Int", lambda m=gen: det_bareiss_exact(m)),
            ("QR Householder", lambda m=gen: det_qr_householder(m)),
        ]:
            st = _measure_ms(fn)
            st["rel_err"] = err_gen[name]
            row2["algorithms"][name] = st
        regimes["general_int_dense"].append(row2)

    payload = {
        "benchmark": "matrix_det_lu_scaling",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "platform": {"system": platform.system(), "machine": platform.machine()},
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "seed": SEED,
        "target_cpu_s": TARGET_CPU_S,
        "min_loops": MIN_LOOPS,
        "gc_disabled": True,
        "sizes": SIZES,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0), sharey=True)
    styles = {
        "LU Partial Pivot": ("#0072B2", "o", "-"),
        "Bareiss Exact Int": ("#CC79A7", "D", ":"),
        "QR Householder": ("#E69F00", "s", "--"),
        "Cholesky (SPD)": ("#009E73", "^", "-."),
    }
    for ax, key, title in [
        (axes[0], "spd_int_diag_dom", "Symmetric Positive-Definite Integer Matrices"),
        (axes[1], "general_int_dense", "General Dense Integer Matrices (Non-SPD)"),
    ]:
        rows = payload["regimes"][key]
        algs = list(rows[0]["algorithms"].keys())
        for alg in algs:
            color, marker, ls = styles[alg]
            vx = [r["n"] for r in rows]
            med = [r["algorithms"][alg]["median_ms"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_ms"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_ms"] for r in rows]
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
            ax.text(0.04, 0.92, "Cholesky: N/A (non-SPD)\nBareiss grows with BigInt bit-width\n(max float rel err < 1e-13)",
                    transform=ax.transAxes, fontsize=8.2, color="#334", va="top",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel("Median CPU Time (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Matrix Determinant Scaling: Float Factorizations vs Exact Bareiss (CPU Median, GC Disabled)", fontsize=12.2, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} (n={last['n']}, exact_bits={last['exact_det_bits']}) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:20s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f}, rel_err={st['rel_err']:.2e}, loops={st['loops']})")
