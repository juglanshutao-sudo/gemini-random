"""CPU-time scaling benchmark for Modular Square Root algorithms (P02)."""
from __future__ import annotations

import csv
import gc
import json
import os
import random
import statistics
import time
from typing import Callable, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from modsqrt_algos import (
    is_probable_prime,
    modsqrt_cantor_zassenhaus,
    modsqrt_cipolla,
    modsqrt_fast_3mod4,
    modsqrt_tonelli_shanks,
)


def find_prime_with_v2(bits: int, target_v2: int, seed: int) -> int:
    """Find a prime p of `bits` bits with exact 2-adic valuation v2(p-1) == target_v2."""
    rng = random.Random(seed)
    step = 1 << target_v2
    low = (1 << (bits - 1)) // step
    high = ((1 << bits) - 1) // step
    while True:
        k = rng.randrange(low, high)
        if k % 2 == 0:
            k += 1  # ensures exact v2(p-1) == target_v2
        p = k * step + 1
        if p.bit_length() == bits and is_probable_prime(p):
            return p


def time_cpu_us(fn: Callable[[], object], min_loops: int = 5, trials: int = 7) -> Dict[str, float]:
    fn()
    samples: List[float] = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for _ in range(trials):
            t0 = time.process_time()
            for _ in range(min_loops):
                fn()
            dt = (time.process_time() - t0) * 1e6 / min_loops
            samples.append(dt)
    finally:
        if gc_was:
            gc.enable()
    samples.sort()
    med = statistics.median(samples)
    q1 = samples[len(samples) // 4]
    q3 = samples[(3 * len(samples)) // 4]
    return {"median_us": med, "iqr_us": q3 - q1}


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(root, "data")
    assets_dir = os.path.join(root, "assets")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    # Experiment A: Bit-size scaling for p == 3 mod 4 (v2=1) vs high-v2 (v2=64)
    bit_sizes = [64, 128, 192, 256]
    rows_bits = []
    for regime, v2 in [("p_3mod4_v2_1", 1), ("high_v2_48", 48)]:
        for bits in bit_sizes:
            p = find_prime_with_v2(bits, v2, seed=4702 + bits + v2 * 13)
            rng = random.Random(9001 + bits)
            x_true = rng.randrange(2, p - 2)
            a = (x_true * x_true) % p
            expected = min(x_true, p - x_true)
            algos = [
                ("Tonelli-Shanks", lambda a=a, p=p: modsqrt_tonelli_shanks(a, p)),
                ("Cipolla", lambda a=a, p=p: modsqrt_cipolla(a, p)),
                ("Cantor-Zassenhaus", lambda a=a, p=p: modsqrt_cantor_zassenhaus(a, p, seed=17)),
            ]
            if v2 == 1:
                algos.insert(0, ("Fast p=3 mod 4", lambda a=a, p=p: modsqrt_fast_3mod4(a, p)))
            loops = 5 if bits <= 128 else 3
            for name, fn in algos:
                got = fn()
                assert got == expected, f"{name} mismatch: {got} != {expected}"
                st = time_cpu_us(fn, min_loops=loops, trials=5)
                rows_bits.append({
                    "experiment": "bit_scaling",
                    "regime": regime,
                    "bits": bits,
                    "v2": v2,
                    "algorithm": name,
                    "median_us": round(st["median_us"], 3),
                    "iqr_us": round(st["iqr_us"], 3),
                })

    # Experiment B: 2-adic valuation v2(p-1) sweep at fixed 256-bit prime
    v2_values = [1, 4, 16, 32, 64, 128, 192]
    rows_v2 = []
    for v2 in v2_values:
        p = find_prime_with_v2(256, v2, seed=4799 + v2 * 7)
        rng = random.Random(777 + v2)
        x_true = rng.randrange(2, p - 2)
        a = (x_true * x_true) % p
        expected = min(x_true, p - x_true)
        for name, fn in [
            ("Tonelli-Shanks", lambda a=a, p=p: modsqrt_tonelli_shanks(a, p)),
            ("Cipolla", lambda a=a, p=p: modsqrt_cipolla(a, p)),
            ("Cantor-Zassenhaus", lambda a=a, p=p: modsqrt_cantor_zassenhaus(a, p, seed=17)),
        ]:
            assert fn() == expected
            st = time_cpu_us(fn, min_loops=4, trials=5)
            rows_v2.append({
                "experiment": "v2_sweep_256b",
                "regime": "v2_sweep",
                "bits": 256,
                "v2": v2,
                "algorithm": name,
                "median_us": round(st["median_us"], 3),
                "iqr_us": round(st["iqr_us"], 3),
            })

    all_rows = rows_bits + rows_v2
    with open(os.path.join(data_dir, "benchmark_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["experiment", "regime", "bits", "v2", "algorithm", "median_us", "iqr_us"])
        w.writeheader()
        w.writerows(all_rows)
    with open(os.path.join(data_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P02", "rows": all_rows}, f, indent=2)

    colors = {
        "Fast p=3 mod 4": "#059669",
        "Tonelli-Shanks": "#2563eb",
        "Cipolla": "#ea580c",
        "Cantor-Zassenhaus": "#7c3aed",
    }
    markers = {"Fast p=3 mod 4": "D", "Tonelli-Shanks": "o", "Cipolla": "^", "Cantor-Zassenhaus": "s"}

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8))
    for ax, regime, title in [
        (axes[0], "p_3mod4_v2_1", "Bit Scaling: p = 3 mod 4 (v2=1)"),
        (axes[1], "high_v2_48", "Bit Scaling: High 2-Adic (v2=48)"),
    ]:
        present = list(dict.fromkeys(r["algorithm"] for r in rows_bits if r["regime"] == regime))
        for algo in present:
            sub = [r for r in rows_bits if r["regime"] == regime and r["algorithm"] == algo]
            ax.plot([r["bits"] for r in sub], [r["median_us"] for r in sub],
                    marker=markers[algo], color=colors[algo], linewidth=2, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(bit_sizes)
        ax.set_xlabel("Prime Bit-Length")
        ax.set_ylabel("CPU Median Time (us, log scale)")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.legend(fontsize=8.5, loc="upper left")

    ax2 = axes[2]
    for algo in ["Tonelli-Shanks", "Cipolla", "Cantor-Zassenhaus"]:
        sub = [r for r in rows_v2 if r["algorithm"] == algo]
        ax2.plot([r["v2"] for r in sub], [r["median_us"] for r in sub],
                 marker=markers[algo], color=colors[algo], linewidth=2, label=algo)
    ax2.set_yscale("log")
    ax2.set_xticks(v2_values)
    ax2.set_xlabel("2-Adic Valuation v2(p - 1) at 256-bit p")
    ax2.set_ylabel("CPU Median Time (us, log scale)")
    ax2.set_title("Tonelli-Shanks Crossover vs Cipolla", fontsize=11, fontweight="bold")
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)
    ax2.legend(fontsize=8.5, loc="upper left")

    fig.suptitle("Modular Square Root Scaling: Tonelli-Shanks vs Cipolla vs Fast 3 mod 4 vs Cantor-Zassenhaus",
                 fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P02 benchmark complete:", len(all_rows), "rows")


if __name__ == "__main__":
    main()
