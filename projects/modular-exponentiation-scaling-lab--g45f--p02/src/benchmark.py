"""Single-threaded CPU-time scaling benchmark for Modular Exponentiation algorithms."""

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
    modpow_binary,
    modpow_fixed_window,
    modpow_montgomery_ladder,
    modpow_sliding_window,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

BITS = [64, 128, 256, 512, 1024, 2048]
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


def _make_sparse_exp(bits: int, weight: int, rng: random.Random) -> int:
    e = 1 << (bits - 1)
    positions = rng.sample(range(bits - 1), min(weight - 1, bits - 1))
    for p in positions:
        e |= 1 << p
    return e


def run_benchmark() -> dict:
    rng = random.Random(4502)
    regimes = {"dense_random": [], "sparse_hamming8": []}
    for b in BITS:
        mod = rng.getrandbits(b) | (1 << (b - 1)) | 1
        base = rng.randrange(2, mod - 1)
        dense_e = rng.getrandbits(b) | (1 << (b - 1))
        sparse_e = _make_sparse_exp(b, 8, rng)
        for reg_name, exp in [("dense_random", dense_e), ("sparse_hamming8", sparse_e)]:
            row = {"bits": b, "algorithms": {}}
            for name, fn in [
                ("Binary Sq-Mul", lambda a=base, e=exp, m=mod: modpow_binary(a, e, m)),
                ("Fixed Window (k=4)", lambda a=base, e=exp, m=mod: modpow_fixed_window(a, e, m, 4)),
                ("Sliding Window (k=4)", lambda a=base, e=exp, m=mod: modpow_sliding_window(a, e, m, 4)),
                ("Montgomery Ladder", lambda a=base, e=exp, m=mod: modpow_montgomery_ladder(a, e, m)),
            ]:
                row["algorithms"][name] = _measure_ms(fn)
            regimes[reg_name].append(row)

    payload = {
        "benchmark": "modular-exponentiation-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "bits": BITS,
        "repeats": REPEATS,
        "regimes": regimes,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    styles = {
        "Binary Sq-Mul": ("#0072B2", "o", "-"),
        "Fixed Window (k=4)": ("#E69F00", "s", "--"),
        "Sliding Window (k=4)": ("#009E73", "^", "-."),
        "Montgomery Ladder": ("#CC79A7", "D", ":"),
    }
    titles = [
        ("dense_random", "Dense Random Exponents (~50% 1-bits)"),
        ("sparse_hamming8", "Sparse Exponents (Hamming Weight = 8)"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.9), sharey=True)
    for ax, (key, title) in zip(axes, titles):
        rows = payload["regimes"][key]
        for alg, (color, marker, ls) in styles.items():
            vx = [r["bits"] for r in rows]
            med = [r["algorithms"][alg]["median_ms"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_ms"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_ms"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(BITS)
        ax.set_xticklabels([str(b) for b in BITS])
        ax.set_xlabel("Modulus & Exponent Bit Length (bits)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        if key == "sparse_hamming8":
            ax.text(0.04, 0.90, "Montgomery Ladder: constant op-count\n(invariant to Hamming weight)", transform=ax.transAxes,
                    fontsize=8.5, color="#445", va="top", bbox=dict(boxstyle="round,pad=0.25", fc="#f4f6f9", ec="#cbd5e1"))
    axes[0].set_ylabel(r"Median CPU Time per $a^e \;\mathrm{mod}\; m$ (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("Modular Exponentiation Scaling Across Exponent Densities (CPU Median & IQR)", fontsize=13, fontweight="bold", y=0.98)
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 0.915), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} ({last['bits']}b) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:22s}: {st['median_ms']:8.4f} ms (IQR {st['iqr_ms']:.4f}, loops={st['loops']})")
