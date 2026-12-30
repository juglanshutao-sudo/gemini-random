#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 20 P13):
Prime Sieving Algorithms in CPython — Classic Eratosthenes vs Odd-Only Bytearray Sieve
vs Euler Linear Sieve O(N) vs Segmented Eratosthenes Sieve.
"""
import argparse
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def sieve_classic_eratosthenes(n: int) -> int:
    if n < 2:
        return 0
    sieve = bytearray(b"\x01") * (n + 1)
    sieve[0] = sieve[1] = 0
    limit = math.isqrt(n)
    for p in range(2, limit + 1):
        if sieve[p]:
            start = p * p
            count = ((n - start) // p) + 1
            sieve[start : n + 1 : p] = b"\x00" * count
    return sum(sieve)


def sieve_odd_only(n: int) -> int:
    if n < 2:
        return 0
    if n == 2:
        return 1
    size = (n - 1) // 2  # index i represents odd number 2*i + 3
    sieve = bytearray(b"\x01") * size
    limit = math.isqrt(n)
    for i in range((limit - 1) // 2):
        if sieve[i]:
            p = 2 * i + 3
            start = (p * p - 3) // 2
            count = ((size - 1 - start) // p) + 1
            sieve[start::p] = b"\x00" * count
    return 1 + sum(sieve)


def sieve_euler_linear(n: int) -> int:
    if n < 2:
        return 0
    is_comp = bytearray(n + 1)
    primes = []
    for i in range(2, n + 1):
        if not is_comp[i]:
            primes.append(i)
        for p in primes:
            ip = i * p
            if ip > n:
                break
            is_comp[ip] = 1
            if i % p == 0:
                break
    return len(primes)


def sieve_segmented(n: int, seg_size: int = 32768) -> int:
    if n < 2:
        return 0
    limit = math.isqrt(n)
    small = bytearray(b"\x01") * (limit + 1)
    small[0] = small[1] = 0
    for p in range(2, math.isqrt(limit) + 1):
        if small[p]:
            start = p * p
            small[start : limit + 1 : p] = b"\x00" * (((limit - start) // p) + 1)
    base_primes = [p for p in range(2, limit + 1) if small[p]]

    total = len(base_primes)
    low = limit + 1
    while low <= n:
        high = min(low + seg_size - 1, n)
        length = high - low + 1
        block = bytearray(b"\x01") * length
        for p in base_primes:
            start = ((low + p - 1) // p) * p
            if start < p * p:
                start = p * p
            if start <= high:
                off = start - low
                cnt = ((high - start) // p) + 1
                block[off::p] = b"\x00" * cnt
        total += sum(block)
        low = high + 1
    return total


def self_test():
    expected = {10: 4, 100: 25, 1000: 168, 10000: 1229, 100000: 9592}
    for n, exp in expected.items():
        a = sieve_classic_eratosthenes(n)
        b = sieve_odd_only(n)
        c = sieve_euler_linear(n)
        d = sieve_segmented(n)
        assert a == b == c == d == exp, f"Mismatch at n={n}: {a},{b},{c},{d} vs {exp}"
    print(json.dumps({"self_test": "PASS", "verified_pi_n": expected}))


def run_benchmark(out_dir: Path):
    sizes = [100_000, 500_000, 1_000_000, 2_000_000]
    seeds = list(range(301, 313))  # 12 randomized trial orderings
    algos = [
        ("classic_erat", sieve_classic_eratosthenes),
        ("odd_only", sieve_odd_only),
        ("euler_linear", sieve_euler_linear),
        ("segmented", sieve_segmented),
    ]
    summary = {}
    for n in sizes:
        timings = {name: [] for name, _ in algos}
        expected_pi = None
        for s in seeds:
            order = list(algos)
            random.Random(s + n).shuffle(order)
            for name, fn in order:
                t0 = time.perf_counter()
                cnt = fn(n)
                dt = (time.perf_counter() - t0) * 1000.0
                if expected_pi is None:
                    expected_pi = cnt
                else:
                    assert cnt == expected_pi
                timings[name].append(dt)
        def _iqr(xs):
            q = statistics.quantiles(xs, n=4)
            return round(q[2] - q[0], 3)
        summary[str(n)] = {
            "pi_n": expected_pi,
            "classic_erat_median_ms": round(statistics.median(timings["classic_erat"]), 3),
            "classic_erat_iqr_ms": _iqr(timings["classic_erat"]),
            "odd_only_median_ms": round(statistics.median(timings["odd_only"]), 3),
            "odd_only_iqr_ms": _iqr(timings["odd_only"]),
            "euler_linear_median_ms": round(statistics.median(timings["euler_linear"]), 3),
            "euler_linear_iqr_ms": _iqr(timings["euler_linear"]),
            "segmented_median_ms": round(statistics.median(timings["segmented"]), 3),
            "segmented_iqr_ms": _iqr(timings["segmented"]),
        }

    s2m = summary["2000000"]
    ratio_euler_over_odd = s2m["euler_linear_median_ms"] / max(s2m["odd_only_median_ms"], 1e-6)
    ratio_seg_over_odd = s2m["segmented_median_ms"] / max(s2m["odd_only_median_ms"], 1e-6)

    h1_pass = ratio_euler_over_odd >= 5.0
    h2_pass = s2m["segmented_median_ms"] < s2m["odd_only_median_ms"]

    if h1_pass and h2_pass:
        verdict = "成立"
    elif h1_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Prime Sieves in CPython: Classic Eratosthenes vs Odd-Only vs Euler Linear O(N) vs Segmented",
        "sizes": sizes,
        "trials_per_size": len(seeds),
        "preregistered_hypotheses": {
            "H1": "At N=2,000,000 in CPython, Odd-Only Bytearray Eratosthenes beats theoretically O(N) Euler Linear Sieve by >=5.0x due to C-level slice assignment.",
            "H2": "At N=2,000,000, cache-friendly Segmented Eratosthenes beats Odd-Only Bytearray Eratosthenes in wall-clock time.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "euler_over_odd_ratio_2M": round(ratio_euler_over_odd, 2),
            "segmented_over_odd_ratio_2M": round(ratio_seg_over_odd, 2),
        },
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    x_n = [n / 1e6 for n in sizes]
    ax = axes[0]
    ax.plot(x_n, [summary[str(n)]["euler_linear_median_ms"] for n in sizes], "o-", label="Euler Linear O(N)", color="#ef4444", linewidth=2)
    ax.plot(x_n, [summary[str(n)]["segmented_median_ms"] for n in sizes], "s-", label="Segmented Eratosthenes", color="#f59e0b", linewidth=2)
    ax.plot(x_n, [summary[str(n)]["classic_erat_median_ms"] for n in sizes], "^-", label="Classic Eratosthenes", color="#6366f1", linewidth=2)
    ax.plot(x_n, [summary[str(n)]["odd_only_median_ms"] for n in sizes], "d-", label="Odd-Only Bytearray", color="#10b981", linewidth=2)
    ax.set_yscale("log")
    ax.set_xlabel("Upper Bound N (Millions)")
    ax.set_ylabel("Median Runtime (ms, log scale)")
    ax.set_title("CPython Prime Sieve Scaling (12 Randomized Trials)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)

    ax2 = axes[1]
    alg_labels = ["Odd-Only\nBytearray", "Classic\nEratosthenes", "Segmented\n(32KB)", "Euler Linear\nO(N)"]
    vals_2m = [
        s2m["odd_only_median_ms"],
        s2m["classic_erat_median_ms"],
        s2m["segmented_median_ms"],
        s2m["euler_linear_median_ms"],
    ]
    colors = ["#10b981", "#6366f1", "#f59e0b", "#ef4444"]
    bars = ax2.bar(alg_labels, vals_2m, color=colors, width=0.55)
    ax2.set_yscale("log")
    ax2.set_ylabel("Median Runtime at N=2,000,000 (ms, log)")
    ax2.set_title(f"N=2M Breakdown (Euler/Odd = {ratio_euler_over_odd:.1f}x)")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in bars:
        h = bar.get_height()
        ax2.annotate(f"{h:.1f} ms", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=8.5, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Prime Sieve Asymptotics vs CPython Constant Factors — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
