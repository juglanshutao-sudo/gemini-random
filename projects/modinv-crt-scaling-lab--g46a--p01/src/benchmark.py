"""Single-threaded CPU-time scaling benchmark for Modular Inverse & Batch Inversion algorithms."""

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
    modinv_binary_egcd,
    modinv_ext_gcd,
    modinv_fermat_prime,
    modinv_montgomery_batch,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

# Verified primes (2^b - c) for clean reproducible bit-length scaling
PRIMES = {
    64: (1 << 64) - 59,
    128: (1 << 128) - 159,
    256: (1 << 256) - 189,
    512: (1 << 512) - 569,
    1024: (1 << 1024) - 105,
    2048: (1 << 2048) - 1942289,
}
BITS = [64, 128, 256, 512, 1024, 2048]
BATCH_K = 64
REPEATS = 9
TARGET_CPU_S = 0.015


def _measure_us(fn: Callable[[], int], n_ops: int) -> dict[str, float | int]:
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
        samples.append(((s1 - s0) / (loops * n_ops)) * 1e6)
    samples.sort()
    q1 = statistics.median(samples[: len(samples) // 2])
    q3 = statistics.median(samples[(len(samples) + 1) // 2 :])
    return {
        "median_us": statistics.median(samples),
        "q1_us": q1,
        "q3_us": q3,
        "iqr_us": q3 - q1,
        "loops": loops,
    }


def _batch_loop(fn: Callable[[int, int], int], vals: list[int], p: int) -> int:
    acc = 0
    for v in vals:
        acc ^= fn(v, p)
    return acc


def run_benchmark() -> dict:
    rng = random.Random(4601)
    single_rows = []
    batch_rows = []
    for b in BITS:
        p = PRIMES[b]
        vals = [rng.randrange(2, p - 1) for _ in range(BATCH_K)]
        v0 = vals[0]
        srow = {"bits": b, "algorithms": {}}
        for name, fn in [
            ("Extended GCD", lambda a=v0, m=p: modinv_ext_gcd(a, m)),
            ("Binary Ext-GCD", lambda a=v0, m=p: modinv_binary_egcd(a, m)),
            ("Fermat pow(a,p-2,p)", lambda a=v0, m=p: modinv_fermat_prime(a, m)),
            ("Built-in pow(a,-1,p)", lambda a=v0, m=p: pow(a, -1, m)),
        ]:
            srow["algorithms"][name] = _measure_us(fn, 1)
        single_rows.append(srow)

        brow = {"bits": b, "algorithms": {}}
        for name, fn in [
            ("Extended GCD (x64)", lambda vs=vals, m=p: _batch_loop(modinv_ext_gcd, vs, m)),
            ("Fermat pow (x64)", lambda vs=vals, m=p: _batch_loop(modinv_fermat_prime, vs, m)),
            ("Montgomery Batch (k=64)", lambda vs=vals, m=p: len(modinv_montgomery_batch(vs, m))),
            ("Built-in pow(-1) (x64)", lambda vs=vals, m=p: _batch_loop(lambda x, mod: pow(x, -1, mod), vs, m)),
        ]:
            brow["algorithms"][name] = _measure_us(fn, BATCH_K)
        batch_rows.append(brow)

    payload = {
        "benchmark": "modinv-crt-scaling-lab",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "bits": BITS,
        "batch_k": BATCH_K,
        "repeats": REPEATS,
        "regimes": {"single_inverse": single_rows, "amortized_batch_64": batch_rows},
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.9), sharey=True)
    left_styles = {
        "Extended GCD": ("#0072B2", "o", "-"),
        "Binary Ext-GCD": ("#E69F00", "s", "--"),
        "Fermat pow(a,p-2,p)": ("#CC79A7", "D", ":"),
        "Built-in pow(a,-1,p)": ("#009E73", "^", "-."),
    }
    right_styles = {
        "Extended GCD (x64)": ("#0072B2", "o", "-"),
        "Fermat pow (x64)": ("#CC79A7", "D", ":"),
        "Montgomery Batch (k=64)": ("#D55E00", "P", "--"),
        "Built-in pow(-1) (x64)": ("#009E73", "^", "-."),
    }
    for ax, key, title, st_map in [
        (axes[0], "single_inverse", "Single Modular Inverse ($a^{-1}\ \mathrm{mod}\ p$)", left_styles),
        (axes[1], "amortized_batch_64", f"Amortized Cost per Inverse (Batch $k={BATCH_K}$)", right_styles),
    ]:
        rows = payload["regimes"][key]
        for alg, (color, marker, ls) in st_map.items():
            vx = [r["bits"] for r in rows]
            med = [r["algorithms"][alg]["median_us"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_us"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_us"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(BITS)
        ax.set_xticklabels([str(b) for b in BITS])
        ax.set_xlabel("Prime Modulus Bit Length (bits)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        ax.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", framealpha=0.9)
    axes[0].set_ylabel(r"Median CPU Time per Inverse ($\mu$s, log)")
    fig.suptitle("Modular Inverse & Montgomery Batch Inversion Scaling (CPU Median & IQR)", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg, rows in res["regimes"].items():
        last = rows[-1]
        print(f"=== {reg} ({last['bits']}b) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:25s}: {st['median_us']:9.3f} us (IQR {st['iqr_us']:.3f}, loops={st['loops']})")
