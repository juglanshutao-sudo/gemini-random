"""Single-threaded CPU-time scaling benchmark for Modular Inverse, Montgomery Batch & CRT."""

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

from src.algorithms import (
    crt_combine,
    modinv_binary_egcd,
    modinv_ext_gcd,
    modinv_fermat_prime,
    modinv_montgomery_batch,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "benchmark_results.json"
PLOT_PATH = ROOT / "assets" / "benchmark.png"

SEED = 4601
BIT_SIZES = [64, 128, 256, 512, 1024, 2048]
CRT_MODULI_COUNTS = [2, 4, 8, 12, 16]
BATCH_K = 64
REPEATS = 9
TARGET_CPU_S = 0.025
MIN_LOOPS = 3

# Verified prime moduli of exact bit lengths 64..2048 (2^b - c)
PRIMES = {
    64: (1 << 64) - 59,
    128: (1 << 128) - 159,
    256: (1 << 256) - 189,
    512: (1 << 512) - 569,
    1024: (1 << 1024) - 105,
    2048: (1 << 2048) - 1942289,
}

# 16 distinct 64-bit primes for CRT reconstruction benchmark
CRT_PRIMES_64 = [
    (1 << 64) - 59, (1 << 64) - 83, (1 << 64) - 95, (1 << 64) - 179,
    (1 << 64) - 189, (1 << 64) - 257, (1 << 64) - 279, (1 << 64) - 323,
    (1 << 64) - 353, (1 << 64) - 363, (1 << 64) - 389, (1 << 64) - 405,
    (1 << 64) - 419, (1 << 64) - 443, (1 << 64) - 465, (1 << 64) - 483,
]


def _measure_us(fn: Callable[[], object], divisor: int = 1) -> dict[str, float | int]:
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
            samples.append(((s1 - s0) / (loops * divisor)) * 1e6)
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
    }


def _batch_list(fn: Callable[[int, int], int], vals: list[int], p: int) -> list[int]:
    return [fn(v, p) for v in vals]


def run_benchmark() -> dict:
    rng = random.Random(SEED)
    single_rows = []
    batch_rows = []
    for bits in BIT_SIZES:
        p = PRIMES[bits]
        vals = [rng.randrange(2, p - 1) for _ in range(BATCH_K)]
        v0 = vals[0]

        # Correctness gate before timing
        ref = pow(v0, -1, p)
        assert modinv_ext_gcd(v0, p) == ref
        assert modinv_binary_egcd(v0, p) == ref
        assert modinv_fermat_prime(v0, p) == ref
        batch_ref = [pow(v, -1, p) for v in vals]
        assert modinv_montgomery_batch(vals, p) == batch_ref

        srow = {"bits": bits, "algorithms": {}}
        for name, fn in [
            ("Extended GCD", lambda a=v0, m=p: modinv_ext_gcd(a, m)),
            ("Binary Ext-GCD", lambda a=v0, m=p: modinv_binary_egcd(a, m)),
            ("Fermat pow(a,p-2,p)", lambda a=v0, m=p: modinv_fermat_prime(a, m)),
            ("Built-in pow(a,-1,p)", lambda a=v0, m=p: pow(a, -1, m)),
        ]:
            srow["algorithms"][name] = _measure_us(fn, divisor=1)
        single_rows.append(srow)

        brow = {"bits": bits, "batch_k": BATCH_K, "algorithms": {}}
        for name, fn in [
            ("Extended GCD (x64)", lambda vs=vals, m=p: _batch_list(modinv_ext_gcd, vs, m)),
            ("Fermat pow (x64)", lambda vs=vals, m=p: _batch_list(modinv_fermat_prime, vs, m)),
            ("Montgomery Batch (k=64)", lambda vs=vals, m=p: modinv_montgomery_batch(vs, m)),
            ("Built-in pow(-1) (x64)", lambda vs=vals, m=p: _batch_list(lambda a, mod: pow(a, -1, mod), vs, m)),
        ]:
            brow["algorithms"][name] = _measure_us(fn, divisor=BATCH_K)
        batch_rows.append(brow)

    # CRT reconstruction sweep across k = 2..16 64-bit prime moduli
    crt_rows = []
    for k in CRT_MODULI_COUNTS:
        mods = CRT_PRIMES_64[:k]
        rems = [rng.randrange(1, m - 1) for m in mods]
        x, M = crt_combine(rems, mods)
        for r, m in zip(rems, mods):
            assert x % m == r
        crt_rows.append({
            "moduli_count": k,
            "product_bits": M.bit_length(),
            "algorithms": {
                "Incremental CRT": _measure_us(lambda rs=rems, ms=mods: crt_combine(rs, ms), divisor=1),
            },
        })

    payload = {
        "benchmark": "modinv_crt_scaling",
        "timer": "time.process_time",
        "python_version": platform.python_version(),
        "platform": {"system": platform.system(), "machine": platform.machine()},
        "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "seed": SEED,
        "target_cpu_s": TARGET_CPU_S,
        "min_loops": MIN_LOOPS,
        "gc_disabled": True,
        "bit_sizes": BIT_SIZES,
        "batch_k": BATCH_K,
        "repeats": REPEATS,
        "regimes": {
            "single_inverse": single_rows,
            "amortized_batch_64": batch_rows,
            "crt_reconstruction_64b": crt_rows,
        },
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    _plot(payload)
    return payload


def _plot(payload: dict) -> None:
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10})
    fig, axes = plt.subplots(1, 3, figsize=(15.6, 5.0))
    styles = {
        "Extended GCD": ("#0072B2", "o", "-"),
        "Binary Ext-GCD": ("#E69F00", "s", "--"),
        "Fermat pow(a,p-2,p)": ("#CC79A7", "D", ":"),
        "Built-in pow(a,-1,p)": ("#009E73", "^", "-."),
        "Extended GCD (x64)": ("#0072B2", "o", "-"),
        "Fermat pow (x64)": ("#CC79A7", "D", ":"),
        "Montgomery Batch (k=64)": ("#D55E00", "P", "--"),
        "Built-in pow(-1) (x64)": ("#009E73", "^", "-."),
    }

    for ax, key, title in [
        (axes[0], "single_inverse", r"Single Modular Inverse ($a^{-1}\ \mathrm{mod}\ p$)"),
        (axes[1], "amortized_batch_64", r"Amortized Cost per Inverse (Batch $k=64$)"),
    ]:
        rows = payload["regimes"][key]
        algs = list(rows[0]["algorithms"].keys())
        for alg in algs:
            color, marker, ls = styles[alg]
            vx = [r["bits"] for r in rows]
            med = [r["algorithms"][alg]["median_us"] for r in rows]
            q1 = [r["algorithms"][alg]["q1_us"] for r in rows]
            q3 = [r["algorithms"][alg]["q3_us"] for r in rows]
            ax.plot(vx, med, label=alg, color=color, marker=marker, linestyle=ls, linewidth=2.0, markersize=6,
                    markerfacecolor="white" if marker == "s" else color)
            ax.fill_between(vx, q1, q3, color=color, alpha=0.18)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks(BIT_SIZES)
        ax.set_xticklabels([str(b) for b in BIT_SIZES])
        ax.set_xlabel("Prime Modulus Bit Length (bits)")
        ax.set_title(title, fontweight="bold")
        ax.grid(True, which="major", linestyle=":", alpha=0.45)
        ax.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", framealpha=0.92)
    axes[0].set_ylabel(r"Median CPU Time per Inverse ($\mu$s, log)")

    # Panel 3: CRT reconstruction scaling
    ax3 = axes[2]
    crows = payload["regimes"]["crt_reconstruction_64b"]
    cx = [r["moduli_count"] for r in crows]
    cmed = [r["algorithms"]["Incremental CRT"]["median_us"] for r in crows]
    cq1 = [r["algorithms"]["Incremental CRT"]["q1_us"] for r in crows]
    cq3 = [r["algorithms"]["Incremental CRT"]["q3_us"] for r in crows]
    ax3.plot(cx, cmed, label="Incremental CRT (64b primes)", color="#0072B2", marker="o", linewidth=2.0, markersize=6)
    ax3.fill_between(cx, cq1, cq3, color="#0072B2", alpha=0.18)
    ax3.set_xticks(CRT_MODULI_COUNTS)
    ax3.set_xlabel(r"Number of 64-bit Prime Moduli ($k$)")
    ax3.set_ylabel(r"Median CPU Time per CRT Solve ($\mu$s)")
    ax3.set_title("CRT Reconstruction Scaling", fontweight="bold")
    ax3.grid(True, which="major", linestyle=":", alpha=0.45)
    ax3.legend(loc="upper left", fontsize=8.5, frameon=True, facecolor="white", framealpha=0.92)

    fig.suptitle("Modular Inverse, Montgomery Batch & CRT Scaling (CPU Median, GC Disabled)", fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(PLOT_PATH, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    res = run_benchmark()
    for reg in ("single_inverse", "amortized_batch_64"):
        last = res["regimes"][reg][-1]
        print(f"=== {reg} ({last['bits']}b) ===")
        for alg, st in last["algorithms"].items():
            print(f"  {alg:24s}: {st['median_us']:9.3f} us (IQR {st['iqr_us']:.3f}, loops={st['loops']})")
    clast = res["regimes"]["crt_reconstruction_64b"][-1]
    print(f"=== crt_reconstruction_64b (k={clast['moduli_count']}, {clast['product_bits']}b) ===")
    for alg, st in clast["algorithms"].items():
        print(f"  {alg:24s}: {st['median_us']:9.3f} us (IQR {st['iqr_us']:.3f}, loops={st['loops']})")
