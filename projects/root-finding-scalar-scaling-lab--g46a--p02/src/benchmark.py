"""Single-threaded CPU-time scaling benchmark for Scalar Root-Finding algorithms (strict xtol)."""

from __future__ import annotations

import datetime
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
from matplotlib.ticker import FixedLocator, ScalarFormatter

from src.algorithms import root_bisection, root_brent, root_newton, root_secant

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

TOLS = [1e-3, 1e-5, 1e-7, 1e-9, 1e-11, 1e-13]
REPEATS = 9
TARGET_CPU_S = 0.015
MIN_LOOPS = 5


def _measure_us(fn: Callable[[], tuple[float, int]]) -> dict[str, float | int]:
    root, iters = fn()
    for _ in range(2):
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
            samples.append(((s1 - s0) / loops) * 1e6)
    finally:
        gc.enable()
    samples.sort()
    q1 = statistics.median(samples[: len(samples) // 2])
    q3 = statistics.median(samples[(len(samples) + 1) // 2 :])
    return {
        "median_us": statistics.median(samples),
        "q1_us": q1,
        "q3_us": q3,
        "iqr_us": q3 - q1,
        "loops": loops,
        "iterations": iters,
        "root": root,
    }


def _count_nfev(solver: Callable[[], tuple[float, int]], f_orig: Callable[[float], float]) -> int:
    # Helper used via closure in run_benchmark
    return 0


def run_benchmark() -> dict:
    problems = {
        "smooth_cubic": (
            lambda x: x * x * x - 2.0 * x - 5.0,
            lambda x: 3.0 * x * x - 2.0,
            1.0,
            3.0,
            2.8,
            2.0945514815423265,
        ),
        "transcendental_exp": (
            lambda x: math.exp(x) - 3.0 * x - 2.0,
            lambda x: math.exp(x) - 3.0,
            1.0,
            3.0,
            2.8,
            2.1253911988111297,
        ),
        "triple_root_slow": (
            lambda x: (x - 1.25) ** 3,
            lambda x: 3.0 * (x - 1.25) ** 2,
            0.0,
            3.0,
            2.9,
            1.25,
        ),
    }
    regimes = {}
    for key, (f, df, a, b, x0, true_root) in problems.items():
        rows = []
        for tol in TOLS:
            row = {"tol": tol, "algorithms": {}}
            for name, fn_builder in [
                ("Bisection", lambda ff, _df, t=tol: root_bisection(ff, a, b, tol=t, ftol=0.0)),
                ("Secant", lambda ff, _df, t=tol: root_secant(ff, x0, x0 - 0.15, tol=t, ftol=0.0)),
                ("Newton-Raphson", lambda ff, dff, t=tol: root_newton(ff, dff, x0, tol=t, ftol=0.0)),
                ("Brent-Dekker", lambda ff, _df, t=tol: root_brent(ff, a, b, tol=t, ftol=0.0)),
            ]:
                # Measure nfev / ndev separately outside timed hot loop
                cnt = [0, 0]
                def f_cnt(x: float, _f=f, _c=cnt) -> float:
                    _c[0] += 1
                    return _f(x)
                def df_cnt(x: float, _df=df, _c=cnt) -> float:
                    _c[1] += 1
                    return _df(x)
                r_chk, _ = fn_builder(f_cnt, df_cnt)
                abs_err = abs(r_chk - true_root)
                # Correctness gate: on simple roots error <= 10*tol; on triple root <= 100*tol (linear rate 2/3)
                bound = tol * (100.0 if key == "triple_root_slow" else 10.0)
                assert abs_err <= max(bound, 1e-11), f"{key}/{name} tol={tol} err={abs_err}"

                stats = _measure_us(lambda fb=fn_builder, _f=f, _df=df: fb(_f, _df))
                stats["nfev"] = cnt[0]
                stats["ndev"] = cnt[1]
                stats["abs_err"] = abs_err
                row["algorithms"][name] = stats
            rows.append(row)
        regimes[key] = rows

    payload = {
        "benchmark": "root_finding_scalar_scaling",
        "timer": "time.process_time",
        "stopping_criterion": "strict_xtol (ftol=0.0)",
        "python_version": platform.python_version(),
        "platform": {"system": platform.system(), "machine": platform.machine()},
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "target_cpu_s": TARGET_CPU_S,
        "min_loops": MIN_LOOPS,
        "gc_disabled": True,
        "tols": TOLS,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, axes = plt.subplots(1, 3, figsize=(15.2, 4.9), sharey=True)
    styles = {
        "Bisection": ("#CC79A7", "D", ":"),
        "Secant": ("#E69F00", "s", "--"),
        "Newton-Raphson": ("#0072B2", "o", "-"),
        "Brent-Dekker": ("#009E73", "^", "-."),
    }
    panels = [
        ("smooth_cubic", r"Smooth Cubic ($x^3 - 2x - 5 = 0$)"),
        ("transcendental_exp", r"Transcendental ($e^x - 3x - 2 = 0$)"),
        ("triple_root_slow", r"Triple Root ($(x - 1.25)^3 = 0$)"),
    ]
    for ax, (key, title) in zip(axes, panels):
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
        ax.set_xlabel(r"Domain Tolerance ($\epsilon_x$, tightening $\rightarrow$)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        if key == "triple_root_slow":
            ax.text(0.04, 0.94, "Strict xtol (ftol=0):\nMultiplicity m=3 degrades\nNewton/Secant to linear",
                    transform=ax.transAxes, fontsize=8.2, color="#334", va="top",
                    bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel(r"Median CPU Time per Solve ($\mu$s, log)")
    axes[0].yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 5, 10, 20]))
    axes[0].yaxis.set_major_formatter(ScalarFormatter())
    axes[0].yaxis.set_minor_formatter(plt.NullFormatter())
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Scalar Root-Finding Scaling Under Strict Domain Tolerance xtol (CPU Median, GC Disabled)", fontsize=12.2, fontweight="bold", y=0.98)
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
            print(f"  {alg:18s}: {st['median_us']:8.3f} us (iters={st['iterations']}, nfev={st['nfev']}, err={st['abs_err']:.2e})")
