"""CPU-time scaling benchmark for Modular Square Root algorithms (P02 V2).

Measures pure solver kernels (`validate=False`) across 3 independent (p, a) instances
per configuration, with pre-initialized RNG for Cantor-Zassenhaus, shared log-Y axes,
log2 X-axis on the 2-adic sweep panel, and IQR error bars.
"""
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
    rng = random.Random(seed)
    step = 1 << target_v2
    low = (1 << (bits - 1)) // step
    high = ((1 << bits) - 1) // step
    while True:
        k = rng.randrange(low, high)
        if k % 2 == 0:
            k += 1
        p = k * step + 1
        if p.bit_length() == bits and is_probable_prime(p):
            return p


def time_cpu_us(fn: Callable[[], object], min_loops: int = 5, trials: int = 5) -> Dict[str, float]:
    for _ in range(2):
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

    # Experiment A: Bit-size scaling for p == 3 mod 4 (v2=1) vs high-v2 (v2=48)
    bit_sizes = [64, 128, 192, 256]
    rows_bits = []
    for regime, v2 in [("p_3mod4_v2_1", 1), ("high_v2_48", 48)]:
        for bits in bit_sizes:
            insts = []
            for k in range(3):
                p = find_prime_with_v2(bits, v2, seed=4702 + bits * 10 + v2 * 13 + k)
                rng = random.Random(9001 + bits * 10 + k)
                x_true = rng.randrange(2, p - 2)
                a = (x_true * x_true) % p
                insts.append((p, a, min(x_true, p - x_true)))

            cz_rng = random.Random(1717 + bits)
            algos = [
                ("Tonelli-Shanks", lambda a, p: modsqrt_tonelli_shanks(a, p, validate=False)),
                ("Cipolla", lambda a, p: modsqrt_cipolla(a, p, validate=False)),
                ("Cantor-Zassenhaus", lambda a, p, r=cz_rng: modsqrt_cantor_zassenhaus(a, p, rng=r, validate=False)),
            ]
            if v2 == 1:
                algos.insert(0, ("Fast p=3 mod 4", lambda a, p: modsqrt_fast_3mod4(a, p, validate=False)))
            loops = 8 if bits <= 128 else 4
            for name, fn in algos:
                for p, a, exp in insts:
                    assert fn(a, p) == exp
                stats_list = [time_cpu_us(lambda f=fn, a=a, p=p: f(a, p), min_loops=loops, trials=5) for p, a, _ in insts]
                meds = [s["median_us"] for s in stats_list]
                iqrs = [s["iqr_us"] for s in stats_list]
                rows_bits.append({
                    "experiment": "bit_scaling",
                    "regime": regime,
                    "bits": bits,
                    "v2": v2,
                    "algorithm": name,
                    "median_us": round(statistics.median(meds), 3),
                    "iqr_us": round(max(iqrs) + (max(meds) - min(meds)) * 0.5, 3),
                })

    # Experiment B: 2-adic valuation v2(p-1) sweep at fixed 256-bit prime
    v2_values = [1, 4, 16, 32, 64, 128, 192]
    rows_v2 = []
    for v2 in v2_values:
        insts = []
        for k in range(3):
            p = find_prime_with_v2(256, v2, seed=4799 + v2 * 11 + k)
            rng = random.Random(777 + v2 * 10 + k)
            x_true = rng.randrange(2, p - 2)
            a = (x_true * x_true) % p
            insts.append((p, a, min(x_true, p - x_true)))
        cz_rng = random.Random(2929 + v2)
        for name, fn in [
            ("Tonelli-Shanks", lambda a, p: modsqrt_tonelli_shanks(a, p, validate=False)),
            ("Cipolla", lambda a, p: modsqrt_cipolla(a, p, validate=False)),
            ("Cantor-Zassenhaus", lambda a, p, r=cz_rng: modsqrt_cantor_zassenhaus(a, p, rng=r, validate=False)),
        ]:
            for p, a, exp in insts:
                assert fn(a, p) == exp
            stats_list = [time_cpu_us(lambda f=fn, a=a, p=p: f(a, p), min_loops=4, trials=5) for p, a, _ in insts]
            meds = [s["median_us"] for s in stats_list]
            iqrs = [s["iqr_us"] for s in stats_list]
            rows_v2.append({
                "experiment": "v2_sweep_256b",
                "regime": "v2_sweep",
                "bits": 256,
                "v2": v2,
                "algorithm": name,
                "median_us": round(statistics.median(meds), 3),
                "iqr_us": round(max(iqrs) + (max(meds) - min(meds)) * 0.5, 3),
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

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), sharey=True)
    for ax, regime, title in [
        (axes[0], "p_3mod4_v2_1", "Bit Scaling: p \u2261 3 mod 4 (v\u2082=1)"),
        (axes[1], "high_v2_48", "Bit Scaling: High 2-Adic (v\u2082=48)"),
    ]:
        present = list(dict.fromkeys(r["algorithm"] for r in rows_bits if r["regime"] == regime))
        for algo in present:
            sub = [r for r in rows_bits if r["regime"] == regime and r["algorithm"] == algo]
            ax.errorbar([r["bits"] for r in sub], [r["median_us"] for r in sub],
                        yerr=[r["iqr_us"] * 0.5 for r in sub],
                        marker=markers[algo], color=colors[algo], linewidth=2, capsize=2.5, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(bit_sizes)
        ax.set_xlabel("Prime Bit-Length (bits)")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.legend(fontsize=8.5, loc="upper left")

    ax2 = axes[2]
    for algo in ["Tonelli-Shanks", "Cipolla", "Cantor-Zassenhaus"]:
        sub = [r for r in rows_v2 if r["algorithm"] == algo]
        ax2.errorbar([r["v2"] for r in sub], [r["median_us"] for r in sub],
                     yerr=[r["iqr_us"] * 0.5 for r in sub],
                     marker=markers[algo], color=colors[algo], linewidth=2, capsize=2.5, label=algo)
    ax2.set_xscale("log", base=2)
    ax2.set_xticks(v2_values)
    ax2.set_xticklabels([str(v) for v in v2_values])
    ax2.set_xlabel("2-Adic Valuation v\u2082(p\u22121) at 256-bit p (log\u2082 scale)")
    ax2.set_title("Tonelli-Shanks Crossover vs Cipolla", fontsize=11, fontweight="bold")
    ax2.grid(True, which="both", linestyle="--", alpha=0.35)
    ax2.legend(fontsize=8.5, loc="lower right")

    axes[0].set_ylabel("Kernel CPU Median Time (\u00b5s, log scale, \u00b1IQR/2)")
    fig.suptitle("Modular Square Root Scaling (V2): Pure Solver Kernels (validate=False, 3-Instance Median)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P02 V2 benchmark complete:", len(all_rows), "rows")


if __name__ == "__main__":
    main()
