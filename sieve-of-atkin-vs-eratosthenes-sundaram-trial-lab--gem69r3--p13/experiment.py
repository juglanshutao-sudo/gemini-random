#!/usr/bin/env python3
"""Exploratory Lab P13: Sieve of Atkin vs Eratosthenes, Sundaram & Trial Division (12 randomized runs)."""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(6931, 6943))
T_CRIT_11 = 2.201
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}


def paired_t_df11(a: list[float], b: list[float]) -> dict:
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}


def sieve_atkin(limit: int) -> list[int]:
    if limit < 2:
        return []
    is_prime = bytearray(limit + 1)
    root = math.isqrt(limit)
    for x in range(1, root + 1):
        xx = x * x
        for y in range(1, root + 1):
            yy = y * y
            n = 4 * xx + yy
            if n <= limit and (n % 12 == 1 or n % 12 == 5):
                is_prime[n] ^= 1
            n = 3 * xx + yy
            if n <= limit and n % 12 == 7:
                is_prime[n] ^= 1
            if x > y:
                n = 3 * xx - yy
                if n <= limit and n % 12 == 11:
                    is_prime[n] ^= 1
    for r in range(5, root + 1):
        if is_prime[r]:
            rr = r * r
            for k in range(rr, limit + 1, rr):
                is_prime[k] = 0
    primes = [2, 3] if limit >= 3 else [2]
    primes.extend(i for i in range(5, limit + 1, 2) if is_prime[i])
    return primes


def sieve_eratosthenes(limit: int) -> list[int]:
    if limit < 2:
        return []
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0] = sieve[1] = 0
    sieve[4::2] = bytearray(len(sieve[4::2]))
    for i in range(3, math.isqrt(limit) + 1, 2):
        if sieve[i]:
            start = i * i
            step = 2 * i
            sieve[start::step] = bytearray((limit - start) // step + 1)
    return [2] + [i for i in range(3, limit + 1, 2) if sieve[i]]


def sieve_sundaram(limit: int) -> list[int]:
    if limit < 2:
        return []
    m = (limit - 1) // 2
    marked = bytearray(m + 1)
    for i in range(1, math.isqrt(m) + 1):
        step = 2 * i + 1
        start = i + i + 2 * i * i
        if start <= m:
            marked[start::step] = bytearray(b"\x01") * ((m - start) // step + 1)
    return [2] + [2 * i + 1 for i in range(1, m + 1) if not marked[i]]


def trial_division(limit: int) -> list[int]:
    if limit < 2:
        return []
    primes = [2]
    for n in range(3, limit + 1, 2):
        r = math.isqrt(n)
        is_p = True
        for p in primes:
            if p > r:
                break
            if n % p == 0:
                is_p = False
                break
        if is_p:
            primes.append(n)
    return primes


def main():
    limits = [50000, 100000, 200000]
    algos = {
        "Atkin": sieve_atkin,
        "Eratosthenes": sieve_eratosthenes,
        "Sundaram": sieve_sundaram,
        "TrialDiv": trial_division,
    }
    raw = {N: {k: [] for k in algos} for N in limits}
    expected_counts = {50000: 5133, 100000: 9592, 200000: 17984}

    for N in limits:
        for seed in SEEDS:
            rng = random.Random(seed)
            order = list(algos.keys())
            rng.shuffle(order)
            for name in order:
                t0 = time.perf_counter()
                ps = algos[name](N)
                dt = (time.perf_counter() - t0) * 1000.0
                assert len(ps) == expected_counts[N], f"{name} count mismatch at N={N}: {len(ps)}"
                raw[N][name].append(dt)

    summary = {}
    t_tests = {}
    for N in limits:
        summary[str(N)] = {k: {"mean_ms": statistics.mean(v), "std_ms": statistics.stdev(v)} for k, v in raw[N].items()}
        t_tests[str(N)] = {
            "Atkin_vs_Eratosthenes": paired_t_df11(raw[N]["Atkin"], raw[N]["Eratosthenes"]),
            "Atkin_vs_Sundaram": paired_t_df11(raw[N]["Atkin"], raw[N]["Sundaram"]),
            "Atkin_vs_TrialDiv": paired_t_df11(raw[N]["Atkin"], raw[N]["TrialDiv"]),
        }

    # Falsifiable hypothesis H0: Sieve of Atkin's O(N/log log N) asymptotic advantage translates into faster wall-clock time
    # than odd-only Sieve of Eratosthenes in CPython for N in [50k, 200k].
    atkin_faster_than_erat = any(t_tests[str(N)]["Atkin_vs_Eratosthenes"]["mean_diff"] < 0 and t_tests[str(N)]["Atkin_vs_Eratosthenes"]["significant"] for N in limits)
    if atkin_faster_than_erat:
        verdict = "有条件成立"
    else:
        verdict = "已否证"

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps({"limits": limits, "seeds": len(SEEDS), "verdict": verdict, "summary": summary, "paired_t_tests_df11": t_tests}, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=160)
    colors = ["#2563eb", "#059669", "#7c3aed", "#dc2626"]
    names = list(algos.keys())
    for ax, N in zip(axes, limits):
        means = [summary[str(N)][k]["mean_ms"] for k in names]
        stds = [summary[str(N)][k]["std_ms"] for k in names]
        bars = ax.bar(names, means, yerr=stds, capsize=4, color=colors, alpha=0.88)
        ax.set_title(f"N = {N:,} (π(N) = {expected_counts[N]:,})", fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Wall-clock time (ms)" if N == limits[0] else "")
        ax.tick_params(axis="x", rotation=18, labelsize=8.5)
        ax.grid(axis="y", alpha=0.28)
        ymax = max(m + s for m, s in zip(means, stds))
        ax.set_ylim(0, ymax * 1.18)
        for b, m, s in zip(bars, means, stds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.03, f"{m:.1f}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"Sieve of Atkin vs Eratosthenes, Sundaram & TrialDiv (12 runs) — Verdict: {EN_VERDICT[verdict]}", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_dir / "benchmark_plot.png", dpi=160)
    plt.close(fig)

    print(f"P13 VERDICT={verdict}")
    for N in limits:
        print(f"  N={N}:", ", ".join(f"{k}={summary[str(N)][k]['mean_ms']:.2f}ms" for k in names))


if __name__ == "__main__":
    main()
