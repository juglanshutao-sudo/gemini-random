"""CPU-time scaling benchmark for Discrete Logarithm algorithms (P04 V2).

Precomputes group-order factorization for Pohlig-Hellman (avoiding trial-division distortion
on prime-order groups), evaluates 3 independent secrets per (regime, bits) for Pollard's Rho
fairness, labels the X-axis as Subgroup Order Bit-Length, and plots IQR error bars.
"""
from __future__ import annotations

import csv
import gc
import json
import os
import random
import statistics
import time
from typing import Callable, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from dlog_algos import (
    dlog_brute,
    dlog_bsgs,
    dlog_pohlig_hellman,
    dlog_pollard_rho,
    factor_int,
)


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17):
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = (x * x) % n
            if x == n - 1:
                break
        else:
            return False
    return True


def make_safe_prime_group(order_bits: int) -> Tuple[int, int, int]:
    """Return (p, g, q) where q has exact bit_length `order_bits` and p = 2q + 1 is safe prime."""
    q = (1 << (order_bits - 1)) + 1
    while True:
        if is_prime(q) and is_prime(2 * q + 1):
            p = 2 * q + 1
            for cand in range(2, 100):
                g = (cand * cand) % p
                if g != 1 and pow(g, q, p) == 1:
                    return p, g, q
        q += 2


def make_smooth_group(order_bits: int) -> Tuple[int, int, int]:
    """Return (p, g, m) where m = p - 1 is 31-smooth and has exact bit_length `order_bits`."""
    small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
    rng = random.Random(4704 + order_bits)
    low = 1 << (order_bits - 1)
    high = (1 << order_bits) - 1
    while True:
        m = 2
        while m < low:
            m *= rng.choice(small_primes)
        if m <= high and is_prime(m + 1):
            p = m + 1
            facs = list(factor_int(m).keys())
            for g in range(2, 200):
                if all(pow(g, m // f, p) != 1 for f in facs):
                    return p, g, m


def time_cpu_ms(fn: Callable[[], object], min_loops: int = 3, trials: int = 5) -> Dict[str, float]:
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
            dt = (time.process_time() - t0) * 1000.0 / min_loops
            samples.append(dt)
    finally:
        if gc_was:
            gc.enable()
    samples.sort()
    med = statistics.median(samples)
    q1 = samples[len(samples) // 4]
    q3 = samples[(3 * len(samples)) // 4]
    return {"median_ms": med, "iqr_ms": q3 - q1}


def main() -> None:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(root, "data")
    assets_dir = os.path.join(root, "assets")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(assets_dir, exist_ok=True)

    bit_sizes = [14, 18, 22, 26]
    rows = []

    for regime in ["safe_prime_order", "smooth_order_31"]:
        for bits in bit_sizes:
            if regime == "safe_prime_order":
                p, g, order = make_safe_prime_group(bits)
            else:
                p, g, order = make_smooth_group(bits)
            pre_facs = factor_int(order)
            rng = random.Random(8800 + bits + (1 if regime == "smooth_order_31" else 0))
            secrets = [rng.randrange(order // 5, (4 * order) // 5) for _ in range(3)]
            targets = [(x, pow(g, x, p)) for x in secrets]

            algos = [
                ("BSGS", lambda h, g=g, p=p, o=order: dlog_bsgs(g, h, p, o)),
                ("Pollard Rho", lambda h, g=g, p=p, o=order: dlog_pollard_rho(g, h, p, o)),
                ("Pohlig-Hellman", lambda h, g=g, p=p, o=order, f=pre_facs: dlog_pohlig_hellman(g, h, p, o, factors=f)),
            ]
            if bits <= 18:
                algos.insert(0, ("Brute Force (<=18b)", lambda h, g=g, p=p, o=order: dlog_brute(g, h, p, o)))

            loops = 4 if bits <= 18 else 3
            for name, fn in algos:
                for x_s, h in targets:
                    assert fn(h) == x_s
                stats_list = [time_cpu_ms(lambda f=fn, h=h: f(h), min_loops=loops, trials=5) for _, h in targets]
                meds = [s["median_ms"] for s in stats_list]
                iqrs = [s["iqr_us"] if "iqr_us" in s else s["iqr_ms"] for s in stats_list]
                rows.append({
                    "regime": regime,
                    "order_bits": bits,
                    "order": order,
                    "algorithm": name,
                    "median_ms": round(statistics.median(meds), 4),
                    "iqr_ms": round(max(iqrs) + (max(meds) - min(meds)) * 0.5, 4),
                })

    with open(os.path.join(data_dir, "benchmark_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "order_bits", "order", "algorithm", "median_ms", "iqr_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(data_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P04", "rows": rows}, f, indent=2)

    colors = {
        "Brute Force (<=18b)": "#dc2626",
        "BSGS": "#2563eb",
        "Pollard Rho": "#7c3aed",
        "Pohlig-Hellman": "#059669",
    }
    markers = {"Brute Force (<=18b)": "x", "BSGS": "o", "Pollard Rho": "^", "Pohlig-Hellman": "D"}
    titles = {
        "safe_prime_order": "Safe Prime Subgroup (Prime Order q)",
        "smooth_order_31": "31-Smooth Order Group (Pohlig-Hellman Regime)",
    }

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), sharey=True)
    for ax, regime in zip(axes, ["safe_prime_order", "smooth_order_31"]):
        for algo in list(colors.keys()):
            sub = [r for r in rows if r["regime"] == regime and r["algorithm"] == algo]
            if not sub:
                continue
            ax.errorbar([r["order_bits"] for r in sub], [r["median_ms"] for r in sub],
                        yerr=[r["iqr_ms"] * 0.5 for r in sub],
                        marker=markers[algo], color=colors[algo], linewidth=2, capsize=2.5, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(bit_sizes)
        ax.set_xlabel("Subgroup Order Bit-Length (bits)")
        ax.set_title(titles[regime], fontsize=11, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.legend(loc="upper left", fontsize=8.5)
    axes[0].set_ylabel("CPU Median Time (ms, log scale, \u00b1IQR/2)")
    fig.suptitle("Discrete Logarithm Scaling (V2): Pre-Factored PH & 3-Secret Median (Brute Force capped at 18b)",
                 fontsize=12.5, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P04 V2 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    main()
