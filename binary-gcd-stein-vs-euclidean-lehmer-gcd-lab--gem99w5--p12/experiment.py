#!/usr/bin/env python3
"""Exploratory Benchmark (Batch 99 P12): Stein Binary GCD vs Euclidean Mod, Lehmer-Step & Binary-Mod Hybrid."""
import json
import math
import random
import statistics
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(9901, 9913))
PAIRS_PER_SEED = 250
T_CRIT_11 = 2.201

def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "deterministic": True}
    t_stat = mean_d / math.sqrt(var_d / n)
    return {"mean_diff": mean_d, "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_11, "deterministic": False}

def gcd_euclid_mod(a, b):
    a, b = abs(a), abs(b)
    iters = mods = 0
    while b:
        a, b = b, a % b
        iters += 1
        mods += 1
    return a, iters, mods

def gcd_stein_binary(a, b):
    a, b = abs(a), abs(b)
    iters = 0
    if a == 0: return b, 0, 0
    if b == 0: return a, 0, 0
    # Strip common powers of 2 via trailing-zero count
    tz_a = (a & -a).bit_length() - 1
    tz_b = (b & -b).bit_length() - 1
    shift = min(tz_a, tz_b)
    a >>= tz_a
    b >>= tz_b
    while a != b:
        iters += 1
        if a > b:
            a -= b
            a >>= (a & -a).bit_length() - 1
        else:
            b -= a
            b >>= (b & -b).bit_length() - 1
    return a << shift, iters, 0

def gcd_lehmer_step(a, b):
    """Lehmer-style multi-step reduction using top-30-bit quotient approximations."""
    a, b = abs(a), abs(b)
    iters = mods = 0
    if a < b:
        a, b = b, a
    BASE_BITS = 30
    while b > (1 << BASE_BITS):
        sh = a.bit_length() - BASE_BITS
        if sh <= 0:
            break
        ah, bh = a >> sh, b >> sh
        A, B, C, D = 1, 0, 0, 1
        inner = 0
        while True:
            if bh + C == 0 or bh + D == 0:
                break
            q = (ah + A) // (bh + C)
            if q != (ah + B) // (bh + D):
                break
            A, B, C, D = C, D, A - q * C, B - q * D
            ah, bh = bh, ah - q * bh
            inner += 1
        iters += 1
        if B == 0:
            a, b = b, a % b
            mods += 1
        else:
            t = A * a + B * b
            u = C * a + D * b
            a, b = t, u
            if a < 0: a = -a
            if b < 0: b = -b
            if a < b: a, b = b, a
    while b:
        a, b = b, a % b
        iters += 1
        mods += 1
    return a, iters, mods

def gcd_euclid_even_hybrid(a, b):
    """Hybrid: strip factors of 2 first, then run Euclidean modulo."""
    a, b = abs(a), abs(b)
    iters = mods = 0
    if a == 0: return b, 0, 0
    if b == 0: return a, 0, 0
    tz_a = (a & -a).bit_length() - 1
    tz_b = (b & -b).bit_length() - 1
    shift = min(tz_a, tz_b)
    a >>= tz_a
    b >>= tz_b
    while b:
        a, b = b, a % b
        iters += 1
        mods += 1
        if b:
            b >>= (b & -b).bit_length() - 1
    return a << shift, iters, mods

def gen_pairs(regime, seed):
    rng = random.Random(seed)
    pairs = []
    if regime == "random_64bit":
        for _ in range(PAIRS_PER_SEED):
            pairs.append((rng.getrandbits(64) | 1, rng.getrandbits(64) | 1))
    elif regime == "fibonacci_worst":
        fibs = [1, 1]
        for _ in range(95):
            fibs.append(fibs[-1] + fibs[-2])
        for _ in range(PAIRS_PER_SEED):
            k = rng.randint(55, 90)
            pairs.append((fibs[k], fibs[k - 1]))
    elif regime == "power2_heavy":
        for _ in range(PAIRS_PER_SEED):
            k1, k2 = rng.randint(15, 45), rng.randint(15, 45)
            pairs.append(((rng.getrandbits(20) | 1) << k1, (rng.getrandbits(20) | 1) << k2))
    return pairs

ALGOS = [
    ("SteinBinary", gcd_stein_binary),
    ("EuclidMod", gcd_euclid_mod),
    ("LehmerStep", gcd_lehmer_step),
    ("EvenHybrid", gcd_euclid_even_hybrid),
]
REGIMES = ["random_64bit", "fibonacci_worst", "power2_heavy"]

def main():
    out = {"seeds": SEEDS, "pairs_per_seed": PAIRS_PER_SEED, "regimes": {}}
    for reg in REGIMES:
        res = {name: {"iters": [], "mods": []} for name, _ in ALGOS}
        for s in SEEDS:
            pairs = gen_pairs(reg, s)
            for name, fn in ALGOS:
                tot_i = tot_m = 0
                for a, b in pairs:
                    g, it, md = fn(a, b)
                    assert g == math.gcd(a, b), f"GCD mismatch in {name} for ({a},{b})"
                    tot_i += it
                    tot_m += md
                res[name]["iters"].append(tot_i / PAIRS_PER_SEED)
                res[name]["mods"].append(tot_m / PAIRS_PER_SEED)
        summary = {
            name: {
                "mean_iters": round(statistics.mean(res[name]["iters"]), 2),
                "mean_mods": round(statistics.mean(res[name]["mods"]), 2),
            }
            for name, _ in ALGOS
        }
        tests = {
            "stein_vs_euclid_iters": paired_t_df11(res["SteinBinary"]["iters"], res["EuclidMod"]["iters"]),
            "lehmer_vs_euclid_mods": paired_t_df11(res["LehmerStep"]["mods"], res["EuclidMod"]["mods"]),
            "hybrid_vs_euclid_mods": paired_t_df11(res["EvenHybrid"]["mods"], res["EuclidMod"]["mods"]),
        }
        out["regimes"][reg] = {"summary": summary, "tests": tests}

    r64 = out["regimes"]["random_64bit"]["summary"]
    p2 = out["regimes"]["power2_heavy"]["summary"]
    fib = out["regimes"]["fibonacci_worst"]["summary"]
    stein_zero_mod = r64["SteinBinary"]["mean_mods"] == 0 and p2["SteinBinary"]["mean_mods"] == 0
    stein_more_iters = out["regimes"]["random_64bit"]["tests"]["stein_vs_euclid_iters"]["significant"] and r64["SteinBinary"]["mean_iters"] > r64["EuclidMod"]["mean_iters"]
    verdict = "有条件成立" if (stein_zero_mod and stein_more_iters) else ("成立" if stein_zero_mod else "部分成立")
    out["verdict"] = verdict
    out["key_finding"] = (
        f"Stein Binary GCD eliminates 100% of modulo divisions (0.0 vs {r64['EuclidMod']['mean_mods']:.1f} on random_64bit), "
        f"but needs {r64['SteinBinary']['mean_iters']:.1f} vs {r64['EuclidMod']['mean_iters']:.1f} loop steps on random_64bit; "
        f"on fibonacci_worst, EvenHybrid ({fib['EvenHybrid']['mean_mods']:.1f}) and LehmerStep ({fib['LehmerStep']['mean_mods']:.1f}) both cut modulo ops sharply vs EuclidMod ({fib['EuclidMod']['mean_mods']:.1f}); "
        f"on power2_heavy, SteinBinary (0.0) and LehmerStep ({p2['LehmerStep']['mean_mods']:.1f}) use the fewest modulo ops, while EvenHybrid ({p2['EvenHybrid']['mean_mods']:.1f}) also beats EuclidMod ({p2['EuclidMod']['mean_mods']:.1f})."
    )
    base = Path(__file__).parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), dpi=150, constrained_layout=True)
    names = [n for n, _ in ALGOS]
    short = ["Stein", "Euclid", "Lehmer", "Hybrid"]
    for ax, reg, title in zip(axes, REGIMES, ["Random 64-bit Pairs", "Fibonacci Worst-Case", "Power-of-2 Heavy Pairs"]):
        s = out["regimes"][reg]["summary"]
        iters = [s[n]["mean_iters"] for n in names]
        mods = [s[n]["mean_mods"] for n in names]
        x = list(range(len(names)))
        w = 0.36
        ax.bar([i - w/2 for i in x], iters, width=w, label="Loop Iterations", color="#2563eb")
        ax.bar([i + w/2 for i in x], mods, width=w, label="Modulo Divisions", color="#dc2626")
        ax.set_xticks(x)
        ax.set_xticklabels(short, fontsize=9)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Mean Ops / Pair (12 seeds)")
        ax.grid(axis="y", alpha=0.3)
        ymax = max(max(iters), max(mods))
        ax.set_ylim(0, ymax * 1.2)
        for i, (it, md) in enumerate(zip(iters, mods)):
            ax.text(i - w/2, it + ymax * 0.02, f"{it:.1f}", ha="center", va="bottom", fontsize=7.5)
            ax.text(i + w/2, md + ymax * 0.02, f"{md:.1f}", ha="center", va="bottom", fontsize=7.5)
    axes[0].legend(loc="upper right", fontsize=8.5)
    fig.suptitle("P12: Stein Binary GCD vs Euclidean Mod, Lehmer-Step & Even-Hybrid", fontsize=12, fontweight="bold")
    fig.savefig(base / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P12_DONE:", verdict, "|", out["key_finding"])

if __name__ == "__main__":
    main()
