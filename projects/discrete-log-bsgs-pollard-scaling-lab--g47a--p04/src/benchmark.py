"""CPU-time scaling benchmark for Discrete Logarithm algorithms (P04)."""
from __future__ import annotations

import csv
import gc
import json
import math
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


def make_safe_prime_group(bits: int) -> Tuple[int, int, int]:
    """Return (p, g, q) where p = 2q + 1 is a safe prime and g has prime order q."""
    q = (1 << (bits - 1)) + 1
    while True:
        if is_prime(q) and is_prime(2 * q + 1):
            p = 2 * q + 1
            for cand in range(2, 100):
                g = (cand * cand) % p
                if g != 1 and pow(g, q, p) == 1:
                    return p, g, q
        q += 2


def make_smooth_group(target_bits: int) -> Tuple[int, int, int]:
    """Return (p, g, p-1) where p-1 is smooth (small prime factors <= 31)."""
    small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
    rng = random.Random(4704 + target_bits)
    low = 1 << (target_bits - 1)
    high = (1 << target_bits) - 1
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
            rng = random.Random(8800 + bits + (1 if regime == "smooth_order_31" else 0))
            x_secret = rng.randrange(order // 3, (2 * order) // 3)
            h = pow(g, x_secret, p)

            algos = [
                ("BSGS", lambda g=g, h=h, p=p, o=order: dlog_bsgs(g, h, p, o)),
                ("Pollard Rho", lambda g=g, h=h, p=p, o=order: dlog_pollard_rho(g, h, p, o)),
                ("Pohlig-Hellman", lambda g=g, h=h, p=p, o=order: dlog_pohlig_hellman(g, h, p, o)),
            ]
            if bits <= 18:
                algos.insert(0, ("Brute Force", lambda g=g, h=h, p=p, o=order: dlog_brute(g, h, p, o)))

            loops = 4 if bits <= 18 else 3
            for name, fn in algos:
                got = fn()
                assert got == x_secret, f"{name} mismatch on {regime} {bits}b: {got} != {x_secret}"
                st = time_cpu_ms(fn, min_loops=loops, trials=5)
                rows.append({
                    "regime": regime,
                    "bits": bits,
                    "order": order,
                    "algorithm": name,
                    "median_ms": round(st["median_ms"], 4),
                    "iqr_ms": round(st["iqr_ms"], 4),
                })

    with open(os.path.join(data_dir, "benchmark_results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["regime", "bits", "order", "algorithm", "median_ms", "iqr_ms"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(data_dir, "benchmark_summary.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": "20270101-g47a", "slot": "P04", "rows": rows}, f, indent=2)

    colors = {
        "Brute Force": "#dc2626",
        "BSGS": "#2563eb",
        "Pollard Rho": "#7c3aed",
        "Pohlig-Hellman": "#059669",
    }
    markers = {"Brute Force": "x", "BSGS": "o", "Pollard Rho": "^", "Pohlig-Hellman": "D"}
    titles = {
        "safe_prime_order": "Safe Prime Group (Prime Order q)",
        "smooth_order_31": "31-Smooth Order Group (Pohlig-Hellman Regime)",
    }

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0), sharey=True)
    for ax, regime in zip(axes, ["safe_prime_order", "smooth_order_31"]):
        for algo in ["Brute Force", "BSGS", "Pollard Rho", "Pohlig-Hellman"]:
            sub = [r for r in rows if r["regime"] == regime and r["algorithm"] == algo]
            if not sub:
                continue
            ax.plot([r["bits"] for r in sub], [max(r["median_ms"], 1e-4) for r in sub],
                    marker=markers[algo], color=colors[algo], linewidth=2, label=algo)
        ax.set_yscale("log")
        ax.set_xticks(bit_sizes)
        ax.set_xlabel("Modulus Bit-Length (bits)")
        ax.set_title(titles[regime], fontsize=11, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.35)
        ax.legend(loc="upper left", fontsize=9)
    axes[0].set_ylabel("CPU Median Time (ms, log scale)")
    fig.suptitle("Discrete Logarithm Scaling: BSGS vs Pollard's Rho vs Pohlig-Hellman vs Brute Force",
                 fontsize=13, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(assets_dir, "benchmark.png"), dpi=150)
    plt.close(fig)
    print("P04 benchmark complete:", len(rows), "rows")


if __name__ == "__main__":
    main()
