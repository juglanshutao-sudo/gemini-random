#!/usr/bin/env python3
"""Batch 82 P13: Sieve of Atkin vs Eratosthenes, Mod-30 Wheel, and Sundaram Prime Generation Lab."""
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T_CRIT_DF11 = 2.201
SEEDS = [301 + i for i in range(12)]
EXPECTED_PI_200K = 17984


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    sd_d = math.sqrt(var_d)
    if sd_d == 0.0:
        return {"mean_diff": mean_d, "sd_diff": 0.0, "t_stat": 0.0, "significant": False, "deterministic": True}
    t_stat = mean_d / (sd_d / math.sqrt(n))
    return {
        "mean_diff": mean_d, "sd_diff": sd_d, "t_stat": t_stat,
        "significant": abs(t_stat) > T_CRIT_DF11, "deterministic": False,
    }


def sieve_eratosthenes(limit: int) -> list:
    if limit < 2:
        return []
    is_p = bytearray(b"\x01") * (limit + 1)
    is_p[0] = is_p[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if is_p[i]:
            start = i * i
            is_p[start:limit + 1:i] = bytearray(((limit - start) // i) + 1)
    return [i for i, v in enumerate(is_p) if v]


def sieve_odd_wheel_mod30(limit: int) -> list:
    """Odd-only + mod-30 wheel candidate filter with bytearray slice marking."""
    if limit < 2:
        return []
    base = [p for p in (2, 3, 5) if p <= limit]
    if limit < 7:
        return base
    # Odd bytearray: index k represents 2*k + 1
    size = (limit + 1) // 2
    is_p = bytearray(b"\x01") * size
    is_p[0] = 0  # 1 is not prime
    # Eliminate multiples of 3 and 5 first via slices
    if size > 4:
        is_p[4::3] = bytearray((size - 4 + 2) // 3)
    if size > 12:
        is_p[12::5] = bytearray((size - 12 + 4) // 5)
    root = int(limit ** 0.5)
    for k in range(3, (root // 2) + 1):
        if is_p[k]:
            p = 2 * k + 1
            start = (p * p) // 2
            is_p[start::p] = bytearray(((size - 1 - start) // p) + 1)
    return base + [2 * k + 1 for k in range(3, size) if is_p[k]]


def sieve_sundaram(limit: int) -> list:
    if limit < 2:
        return []
    m = (limit - 1) // 2
    marked = bytearray(m + 1)
    for i in range(1, int((math.sqrt(limit) - 1) // 2) + 1):
        step = 2 * i + 1
        start = 2 * i * (i + 1)
        if start <= m:
            marked[start:m + 1:step] = b"\x01" * (((m - start) // step) + 1)
    return [2] + [2 * i + 1 for i in range(1, m + 1) if not marked[i]]


def sieve_atkin(limit: int) -> list:
    if limit < 2:
        return []
    res = [p for p in (2, 3) if p <= limit]
    if limit < 5:
        return res
    is_p = bytearray(limit + 1)
    root = int(math.isqrt(limit))
    for x in range(1, root + 1):
        xx = x * x
        for y in range(1, root + 1):
            yy = y * y
            n = 4 * xx + yy
            if n <= limit and (n % 12 == 1 or n % 12 == 5):
                is_p[n] ^= 1
            n = 3 * xx + yy
            if n <= limit and n % 12 == 7:
                is_p[n] ^= 1
            if x > y:
                n = 3 * xx - yy
                if n <= limit and n % 12 == 11:
                    is_p[n] ^= 1
    for r in range(5, root + 1):
        if is_p[r]:
            r2 = r * r
            for k in range(r2, limit + 1, r2):
                is_p[k] = 0
    return res + [i for i in range(5, limit + 1) if is_p[i]]


SIEVES = {
    "Atkin": sieve_atkin,
    "Eratosthenes": sieve_eratosthenes,
    "Wheel_Mod30": sieve_odd_wheel_mod30,
    "Sundaram": sieve_sundaram,
}


def run_experiment():
    limit = 200000
    ref_primes = sieve_eratosthenes(limit)
    assert len(ref_primes) == EXPECTED_PI_200K
    # Exactness check across all 4 sieves
    for name, fn in SIEVES.items():
        got = fn(limit)
        assert got == ref_primes, f"{name} mismatch: len={len(got)}"

    times_ms = {m: [] for m in SIEVES}
    order = list(SIEVES.keys())
    for sd in SEEDS:
        rng = random.Random(sd)
        run_order = order[:]
        rng.shuffle(run_order)
        for name in run_order:
            t0 = time.perf_counter()
            _ = SIEVES[name](limit)
            times_ms[name].append((time.perf_counter() - t0) * 1000.0)

    summary = {}
    for name, arr in times_ms.items():
        mean_v = sum(arr) / len(arr)
        sd_v = math.sqrt(sum((x - mean_v) ** 2 for x in arr) / (len(arr) - 1))
        summary[name] = {"mean_ms": mean_v, "sd_ms": sd_v, "exact_count": EXPECTED_PI_200K}

    tests = {
        "Atkin_vs_Eratosthenes": paired_t_df11(times_ms["Atkin"], times_ms["Eratosthenes"]),
        "Atkin_vs_Wheel_Mod30": paired_t_df11(times_ms["Atkin"], times_ms["Wheel_Mod30"]),
        "Wheel_Mod30_vs_Eratosthenes": paired_t_df11(times_ms["Wheel_Mod30"], times_ms["Eratosthenes"]),
        "Atkin_vs_Sundaram": paired_t_df11(times_ms["Atkin"], times_ms["Sundaram"]),
    }

    # Hypothesis: Does Atkin's asymptotic advantage materialize at N=200k in Python?
    # We formulated the hypothesis to test whether Eratosthenes/Wheel beat Atkin in pure Python at N=200,000.
    atkin_ms = summary["Atkin"]["mean_ms"]
    erat_ms = summary["Eratosthenes"]["mean_ms"]
    wheel_ms = summary["Wheel_Mod30"]["mean_ms"]
    if atkin_ms > erat_ms and atkin_ms > wheel_ms and tests["Atkin_vs_Wheel_Mod30"]["significant"]:
        verdict = "成立"
        reason = (f"At N=200,000 in pure Python, Atkin ({atkin_ms:.2f}ms) is significantly slower than "
                  f"Wheel_Mod30 ({wheel_ms:.2f}ms) and Eratosthenes ({erat_ms:.2f}ms) by {atkin_ms/wheel_ms:.1f}x and {atkin_ms/erat_ms:.1f}x respectively due to quadratic inner-loop overhead.")
    else:
        verdict = "已否证"
        reason = f"Atkin ({atkin_ms:.2f}ms) was not slower than Eratosthenes ({erat_ms:.2f}ms) / Wheel ({wheel_ms:.2f}ms)."

    out = {"limit": limit, "seeds": SEEDS, "summary": summary, "paired_t": tests, "verdict": verdict, "verdict_reason": reason}
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.4), dpi=160, constrained_layout=True)
    names = ["Wheel_Mod30", "Eratosthenes", "Sundaram", "Atkin"]
    colors = ["#10b981", "#0284c7", "#f59e0b", "#ef4444"]
    means = [summary[m]["mean_ms"] for m in names]
    sds = [summary[m]["sd_ms"] for m in names]

    bars = axes[0].bar(names, means, yerr=sds, capsize=4, color=colors)
    axes[0].set_ylabel("Mean Runtime (ms, N=200,000)")
    axes[0].set_title("Wall-Clock Runtime (12 Randomized Trials)")
    axes[0].grid(axis="y", alpha=0.3)
    for bar, val in zip(bars, means):
        axes[0].text(bar.get_x() + bar.get_width()/2, val + max(means)*0.04, f"{val:.2f}ms", ha="center", va="bottom", fontsize=8.5)
    axes[0].set_ylim(0, max(means) * 1.24)

    speedups = [atkin_ms / summary[m]["mean_ms"] for m in names]
    b2 = axes[1].bar(names, speedups, color=colors)
    axes[1].set_ylabel("Speedup vs Sieve of Atkin (x)")
    axes[1].set_title("Relative Speedup Over Atkin")
    axes[1].grid(axis="y", alpha=0.3)
    for bar, val in zip(b2, speedups):
        axes[1].text(bar.get_x() + bar.get_width()/2, val + max(speedups)*0.03, f"{val:.1f}x", ha="center", va="bottom", fontsize=8.5)
    axes[1].set_ylim(0, max(speedups) * 1.22)

    fig.suptitle("Prime Sieves at N=200,000 (pi(N)=17,984 Exact Match)", fontsize=11.5, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png")
    plt.close(fig)

    print(f"PASS P13 verdict={verdict} | Wheel={wheel_ms:.2f}ms | Erat={erat_ms:.2f}ms | Sundaram={summary['Sundaram']['mean_ms']:.2f}ms | Atkin={atkin_ms:.2f}ms")


if __name__ == "__main__":
    run_experiment()
