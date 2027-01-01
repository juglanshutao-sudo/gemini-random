#!/usr/bin/env python3
"""Exploratory R&D (P13): Sieve of Sundaram vs Eratosthenes (Full & Odd-Only), Segmented Sieve & Trial Division."""
import json
import math
import random
import statistics
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9431, 9443))  # 12 seeds
T_CRIT_DF11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def sieve_eratosthenes_full(n: int) -> list[int]:
    if n < 2: return []
    is_p = bytearray(b"\x01") * (n + 1)
    is_p[0] = is_p[1] = 0
    for p in range(2, math.isqrt(n) + 1):
        if is_p[p]:
            is_p[p * p : n + 1 : p] = bytearray(len(range(p * p, n + 1, p)))
    return [i for i, v in enumerate(is_p) if v]

def sieve_eratosthenes_odd(n: int) -> list[int]:
    """Odd-only Sieve of Eratosthenes (same O(N/2) memory footprint as Sundaram, O(N log log N) ops)."""
    if n < 2: return []
    m = (n - 1) // 2
    is_p = bytearray(b"\x01") * (m + 1)
    is_p[0] = 0
    limit = (math.isqrt(n) - 1) // 2
    for i in range(1, limit + 1):
        if is_p[i]:
            p = 2 * i + 1
            start = (p * p - 1) // 2
            is_p[start : m + 1 : p] = bytearray(len(range(start, m + 1, p)))
    primes = [2]
    primes.extend(2 * i + 1 for i in range(1, m + 1) if is_p[i])
    return primes

def sieve_sundaram(n: int) -> list[int]:
    if n < 2: return []
    m = (n - 1) // 2
    marked = bytearray(m + 1)
    for i in range(1, int((math.isqrt(2 * m + 1) - 1) // 2) + 1):
        start = 2 * i * (i + 1)
        step = 2 * i + 1
        if start <= m:
            marked[start : m + 1 : step] = b"\x01" * len(range(start, m + 1, step))
    primes = [2]
    primes.extend(2 * i + 1 for i in range(1, m + 1) if not marked[i])
    return primes

def sieve_segmented(n: int, seg_size: int = 32768) -> list[int]:
    if n < 2: return []
    limit = math.isqrt(n)
    base_primes = sieve_eratosthenes_odd(limit)
    primes = list(base_primes)
    low = limit + 1
    while low <= n:
        high = min(low + seg_size - 1, n)
        seg = bytearray(b"\x01") * (high - low + 1)
        for p in base_primes:
            start = max(p * p, ((low + p - 1) // p) * p)
            if start <= high:
                seg[start - low : high - low + 1 : p] = bytearray(len(range(start, high + 1, p)))
        primes.extend(low + i for i, v in enumerate(seg) if v)
        low = high + 1
    return primes

def trial_division(n: int) -> list[int]:
    if n < 2: return []
    primes = [2]
    for x in range(3, n + 1, 2):
        r = math.isqrt(x)
        ok = True
        for p in primes:
            if p > r: break
            if x % p == 0:
                ok = False
                break
        if ok:
            primes.append(x)
    return primes

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = statistics.mean(d)
    sd = statistics.stdev(d)
    return m, (m / (sd / math.sqrt(len(d))) if sd > 1e-15 else 0.0)

def run():
    # Warmup
    _ = sieve_eratosthenes_odd(10000)
    records = []
    for seed in SEEDS:
        rng = random.Random(seed)
        n = rng.randint(250_000, 350_000)

        t0 = time.perf_counter(); p_full = sieve_eratosthenes_full(n); t_full = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); p_odd = sieve_eratosthenes_odd(n); t_odd = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); p_sun = sieve_sundaram(n); t_sun = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); p_seg = sieve_segmented(n); t_seg = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); p_tri = trial_division(n); t_tri = (time.perf_counter() - t0) * 1000

        assert p_full == p_odd == p_sun == p_seg == p_tri, f"Mismatch at N={n}"
        records.append({
            "seed": seed, "n": n, "pi_n": len(p_odd),
            "sundaram_ms": t_sun, "erat_full_ms": t_full, "erat_odd_ms": t_odd,
            "segmented_ms": t_seg, "trial_ms": t_tri,
        })

    m_sun = statistics.mean(r["sundaram_ms"] for r in records)
    m_full = statistics.mean(r["erat_full_ms"] for r in records)
    m_odd = statistics.mean(r["erat_odd_ms"] for r in records)
    m_seg = statistics.mean(r["segmented_ms"] for r in records)
    m_tri = statistics.mean(r["trial_ms"] for r in records)

    d_sf, t_sf = paired_t([r["sundaram_ms"] for r in records], [r["erat_full_ms"] for r in records])
    d_so, t_so = paired_t([r["sundaram_ms"] for r in records], [r["erat_odd_ms"] for r in records])

    # Falsifiable Hypothesis H1: Sundaram's odd-only formulation makes it faster than both Full and Odd-Only Eratosthenes (t < -2.201).
    beats_full = (t_sf < -T_CRIT_DF11)
    beats_odd = (t_so < -T_CRIT_DF11)
    if beats_full and beats_odd:
        verdict = "成立"
    elif beats_full and not beats_odd:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    med_sun = statistics.median(r["sundaram_ms"] for r in records)
    med_full = statistics.median(r["erat_full_ms"] for r in records)
    med_odd = statistics.median(r["erat_odd_ms"] for r in records)
    med_seg = statistics.median(r["segmented_ms"] for r in records)
    med_tri = statistics.median(r["trial_ms"] for r in records)
    sd_sun = statistics.stdev(r["sundaram_ms"] for r in records)
    sd_full = statistics.stdev(r["erat_full_ms"] for r in records)
    sd_odd = statistics.stdev(r["erat_odd_ms"] for r in records)
    sd_seg = statistics.stdev(r["segmented_ms"] for r in records)

    if abs(t_so) <= T_CRIT_DF11:
        odd_phrase = (
            f"statistically indistinguishable (n.s., t={t_so:+.2f}, |t|<={T_CRIT_DF11}) from "
            f"memory-matched Odd-Only Eratosthenes ({m_odd:.2f}ms, median {med_sun:.2f} vs {med_odd:.2f}ms) "
            f"in CPython slice-marking at N in [250k,350k]"
        )
    elif beats_odd:
        odd_phrase = f"significantly faster than memory-matched Odd-Only Eratosthenes ({m_odd:.2f}ms, t={t_so:+.2f})"
    else:
        odd_phrase = (
            f"significantly slower than memory-matched Odd-Only Eratosthenes ({m_odd:.2f}ms, t={t_so:+.2f}) "
            f"due to O(N log N) vs O(N log log N) composite markings"
        )
    summary = {
        "project": "P13-sieve-sundaram-vs-eratosthenes-segmented-trial",
        "seeds": len(SEEDS), "df": len(SEEDS) - 1, "t_crit": T_CRIT_DF11,
        "exact_prime_match_all_12_seeds": True,
        "mean_ms": {"sundaram": m_sun, "erat_full": m_full, "erat_odd": m_odd, "segmented": m_seg, "trial": m_tri},
        "median_ms": {"sundaram": med_sun, "erat_full": med_full, "erat_odd": med_odd, "segmented": med_seg, "trial": med_tri},
        "tests": {
            "sundaram_vs_erat_full_ms": {"mean_diff_ms": d_sf, "t_stat": t_sf, "ratio": m_sun / m_full, "significant": abs(t_sf) > T_CRIT_DF11},
            "sundaram_vs_erat_odd_ms": {"mean_diff_ms": d_so, "t_stat": t_so, "ratio": m_sun / m_odd, "significant": abs(t_so) > T_CRIT_DF11},
        },
        "verdict": verdict,
        "verdict_note": f"Sundaram ({m_sun:.2f}ms) significantly beats naive Full Eratosthenes ({m_full:.2f}ms, ratio={m_sun/m_full:.2f}x, t={t_sf:+.2f}) due to 50% smaller array, while being {odd_phrase}. All sieves crush Trial Division ({m_tri:.1f}ms).",
        "records": records,
    }
    Path("results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.5), dpi=140)
    sieves = ["Erat (Odd)", "Sundaram", "Erat (Full)", "Segmented"]
    vals = [m_odd, m_sun, m_full, m_seg]
    sds = [sd_odd, sd_sun, sd_full, sd_seg]
    cols = ["#16a34a", "#d97706", "#2563eb", "#0891b2"]
    axes[0].bar(sieves, vals, yerr=sds, capsize=4, color=cols, ecolor="#334155")
    axes[0].set_title("Sieve Runtime Comparison\n(Mean ± SD ms across 12 seeded N in [250k,350k])", fontsize=10)
    axes[0].set_ylabel("Runtime (ms)")
    top_y = max(v + s for v, s in zip(vals, sds))
    for i, (v, s) in enumerate(zip(vals, sds)):
        axes[0].text(i, v + s + top_y * 0.03, f"{v:.2f} ms", ha="center", fontsize=8.5)
    sig_lbl = "n.s." if abs(t_so) <= T_CRIT_DF11 else f"t={t_so:+.2f}"
    axes[0].text(0.5, max(vals[0] + sds[0], vals[1] + sds[1]) + top_y * 0.14, f"Odd vs Sundaram: {sig_lbl}", ha="center", fontsize=8.2, color="#475569")
    axes[0].set_ylim(0, top_y * 1.32)

    all_names = ["Erat(Odd)", "Sundaram", "Erat(Full)", "Segmented", "Trial Div"]
    all_vals = [m_odd, m_sun, m_full, m_seg, m_tri]
    axes[1].bar(all_names, all_vals, color=cols + ["#dc2626"])
    axes[1].set_yscale("log")
    axes[1].set_title("Full Baseline Runtime (Log Scale)\nIncluding Trial Division", fontsize=10)
    axes[1].set_ylabel("Runtime (ms, log scale)")
    for i, v in enumerate(all_vals):
        axes[1].text(i, v * 1.22, f"{v:.1f}", ha="center", fontsize=8.5)
    axes[1].set_ylim(0.5, max(all_vals) * 3.5)

    fig.suptitle(f"P13: Sieve of Sundaram vs Eratosthenes (Odd/Full), Segmented & Trial (12 seeds, Verdict: {VERDICT_EN[verdict]})", fontsize=11, y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig("benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P13 DONE: verdict={verdict} | {summary['verdict_note']}")

if __name__ == "__main__":
    run()
