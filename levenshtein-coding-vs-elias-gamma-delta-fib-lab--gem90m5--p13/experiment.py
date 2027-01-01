#!/usr/bin/env python3
"""
Exploratory Lab P13 (gem90m5):
Levenshtein Universal Coding vs Elias Gamma vs Elias Delta vs Fibonacci (Zeckendorf) Coding
across 3 positive integer distributions (12 seeds, lossless prefix-free decode verified).
"""
import json
import math
import os
import random
import statistics
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}
SEEDS = list(range(101, 113))
T_CRIT_11 = 2.201
N_INTS = 4000

# Precompute Fibonacci numbers up to > 10^9
FIBS = [1, 2]
while FIBS[-1] < 2_000_000_000:
    FIBS.append(FIBS[-1] + FIBS[-2])


def enc_gamma(xs):
    parts = []
    for x in xs:
        if x < 1:
            raise ValueError(f"Elias Gamma requires positive integers >= 1, got {x}")
        b = bin(x)[2:]
        parts.append("0" * (len(b) - 1) + b)
    return "".join(parts)


def dec_gamma(bits):
    out = []
    i, n = 0, len(bits)
    while i < n:
        z = 0
        while bits[i] == "0":
            z += 1
            i += 1
        out.append(int(bits[i:i + z + 1], 2))
        i += z + 1
    return out


def enc_delta(xs):
    parts = []
    for x in xs:
        if x < 1:
            raise ValueError(f"Elias Delta requires positive integers >= 1, got {x}")
        b = bin(x)[2:]
        lb = bin(len(b))[2:]
        parts.append("0" * (len(lb) - 1) + lb + b[1:])
    return "".join(parts)


def dec_delta(bits):
    out = []
    i, n = 0, len(bits)
    while i < n:
        z = 0
        while bits[i] == "0":
            z += 1
            i += 1
        length = int(bits[i:i + z + 1], 2)
        i += z + 1
        rem = length - 1
        out.append(int("1" + bits[i:i + rem], 2))
        i += rem
    return out


def enc_levenshtein_one(n):
    # Standard Levenshtein universal code for non-negative integers; we map positive x -> x
    if n == 0:
        return "0"
    c = 1
    segs = []
    cur = n
    while True:
        b = bin(cur)[2:]
        segs.append(b[1:])
        m = len(b) - 1
        if m == 0:
            break
        cur = m
        c += 1
    segs.reverse()
    return "1" * c + "0" + "".join(segs)


def enc_levenshtein(xs):
    return "".join(enc_levenshtein_one(x) for x in xs)


def dec_levenshtein(bits):
    out = []
    i, n = 0, len(bits)
    while i < n:
        c = 0
        while bits[i] == "1":
            c += 1
            i += 1
        i += 1
        if c == 0:
            out.append(0)
            continue
        val = 1
        for _ in range(c - 1):
            nxt = int("1" + bits[i:i + val], 2)
            i += val
            val = nxt
        out.append(val)
    return out


def enc_fibonacci(xs):
    parts = []
    for x in xs:
        if x < 1:
            raise ValueError(f"Fibonacci coding requires positive integers >= 1, got {x}")
        rem = x
        # Find largest fib <= rem
        k = len(FIBS) - 1
        while k >= 0 and FIBS[k] > rem:
            k -= 1
        top = k
        bits = ["0"] * (top + 1)
        while k >= 0 and rem > 0:
            if FIBS[k] <= rem:
                bits[k] = "1"
                rem -= FIBS[k]
                k -= 2
            else:
                k -= 1
        parts.append("".join(bits) + "1")
    return "".join(parts)


def dec_fibonacci(bits):
    out = []
    i, n = 0, len(bits)
    while i < n:
        val = 0
        idx = 0
        prev1 = False
        while True:
            ch = bits[i]
            i += 1
            if ch == "1":
                if prev1:
                    break
                val += FIBS[idx]
                prev1 = True
            else:
                prev1 = False
            idx += 1
        out.append(val)
    return out


def gen_workloads(seed):
    rng = random.Random(seed)
    # 1. Geometric p=0.5 (x >= 1)
    geom = [1 + int(math.floor(math.log(1.0 - rng.random()) / math.log(0.5))) for _ in range(N_INTS)]
    # 2. Heavy-tailed Pareto-like (x = floor(u^(-1/0.6)), capped at 10^8)
    heavy = [min(100_000_000, max(1, int((1.0 - rng.random()) ** (-1.0 / 0.6)))) for _ in range(N_INTS)]
    # 3. Large uniform [10^5, 10^8]
    large = [rng.randint(100_000, 100_000_000) for _ in range(N_INTS)]
    return {"Geom(p=0.5)": geom, "HeavyTail": heavy, "Large[1e5,1e8]": large}


def paired_t_df11(xs, ys):
    ds = [x - y for x, y in zip(xs, ys)]
    mean_d = statistics.mean(ds)
    var_d = statistics.variance(ds)
    if var_d <= 1e-18:
        return {"mean_diff": mean_d, "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_stat = mean_d / math.sqrt(var_d / len(ds))
    return {"mean_diff": mean_d, "t_stat": t_stat, "significant": abs(t_stat) > T_CRIT_11, "note": "paired_t"}


def run_experiment():
    codecs = {
        "Levenshtein": (enc_levenshtein, dec_levenshtein),
        "EliasDelta": (enc_delta, dec_delta),
        "EliasGamma": (enc_gamma, dec_gamma),
        "Fibonacci": (enc_fibonacci, dec_fibonacci),
    }
    w_names = ["Geom(p=0.5)", "HeavyTail", "Large[1e5,1e8]"]
    bpi = {w: {c: [] for c in codecs} for w in w_names}
    dec_ms = {w: {c: [] for c in codecs} for w in w_names}

    for seed in SEEDS:
        wls = gen_workloads(seed)
        for w, arr in wls.items():
            for cname, (efn, dfn) in codecs.items():
                bits = efn(arr)
                t0 = time.perf_counter()
                dec = dfn(bits)
                dt = (time.perf_counter() - t0) * 1e3
                assert dec == arr, f"Lossless check failed for {cname} on {w}"
                bpi[w][cname].append(len(bits) / len(arr))
                dec_ms[w][cname].append(dt)

    summary = {
        w: {
            c: {
                "bpi_mean": statistics.mean(bpi[w][c]),
                "bpi_sd": statistics.stdev(bpi[w][c]),
                "dec_ms_mean": statistics.mean(dec_ms[w][c]),
                "dec_ms_sd": statistics.stdev(dec_ms[w][c]),
            }
            for c in codecs
        }
        for w in w_names
    }
    tests = {
        "large_lev_vs_gamma": paired_t_df11(bpi["Large[1e5,1e8]"]["Levenshtein"], bpi["Large[1e5,1e8]"]["EliasGamma"]),
        "large_lev_vs_delta": paired_t_df11(bpi["Large[1e5,1e8]"]["Levenshtein"], bpi["Large[1e5,1e8]"]["EliasDelta"]),
        "large_lev_vs_fib": paired_t_df11(bpi["Large[1e5,1e8]"]["Levenshtein"], bpi["Large[1e5,1e8]"]["Fibonacci"]),
        "geom_lev_vs_fib": paired_t_df11(bpi["Geom(p=0.5)"]["Levenshtein"], bpi["Geom(p=0.5)"]["Fibonacci"]),
    }

    beats_gamma_large = tests["large_lev_vs_gamma"]["significant"] and tests["large_lev_vs_gamma"]["mean_diff"] < 0
    beats_fib_large = tests["large_lev_vs_fib"]["significant"] and tests["large_lev_vs_fib"]["mean_diff"] < 0
    beats_delta_large = tests["large_lev_vs_delta"]["significant"] and tests["large_lev_vs_delta"]["mean_diff"] < 0

    # Honest verdict: Levenshtein beats Gamma & Fibonacci on large integers,
    # but check whether Elias Delta still beats Levenshtein in [1e5, 1e8] (crossover is at huge integers!)
    if beats_gamma_large and beats_fib_large and beats_delta_large:
        verdict = "有条件成立"
    elif beats_gamma_large and beats_fib_large:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {
        "experiment": "P13_Levenshtein_vs_Universal_Codes",
        "domain_note": "Positive integers x >= 1 (0 reserved for '0' in Levenshtein); asymptotic Levenshtein vs Elias Delta crossover lies near ~2^255.",
        "seeds": SEEDS,
        "n_ints": N_INTS,
        "summary": summary,
        "paired_t_tests_df11": tests,
        "verdict": verdict,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), dpi=150)
    c_list = list(codecs.keys())
    colors = ["#7c3aed", "#2563eb", "#d97706", "#16a34a"]
    x = range(len(w_names))
    w_bar = 0.19

    for idx, c in enumerate(c_list):
        vals = [summary[w][c]["bpi_mean"] for w in w_names]
        axes[0].bar([xi + (idx - 1.5) * w_bar for xi in x], vals, width=w_bar, label=c, color=colors[idx])
    axes[0].set_xticks(list(x))
    axes[0].set_xticklabels(w_names, fontsize=8.5)
    axes[0].set_ylabel("Avg Bits / Integer (lower better)")
    axes[0].set_title("Universal Code Length by Distribution")
    axes[0].legend(fontsize=7.5)
    axes[0].grid(axis="y", alpha=0.3)

    # Panel 2: Exact bit-length curve vs log2(n) for powers of 2
    exps = list(range(1, 29, 2))
    for idx, (c, (efn, _)) in enumerate(codecs.items()):
        lens = [len(efn([1 << e])) for e in exps]
        axes[1].plot(exps, lens, marker="o", markersize=4, label=c, color=colors[idx])
    axes[1].set_xlabel("Integer Magnitude log2(x)")
    axes[1].set_ylabel("Code Length (bits)")
    axes[1].set_title("Code Length Scaling (2^1 to 2^27)")
    axes[1].legend(fontsize=7.5)
    axes[1].grid(alpha=0.3)

    # Panel 3: Decode time on HeavyTail
    d_vals = [summary["HeavyTail"][c]["dec_ms_mean"] for c in c_list]
    d_errs = [summary["HeavyTail"][c]["dec_ms_sd"] for c in c_list]
    axes[2].bar(c_list, d_vals, yerr=d_errs, capsize=4, color=colors, alpha=0.88)
    axes[2].set_ylabel("Decode Time (ms / 4k ints)")
    axes[2].set_title("Decode Latency (HeavyTail)")
    axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P13: Levenshtein vs Elias Gamma/Delta & Fibonacci (12 seeds) | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(os.path.join(base, "benchmark_plot.png"), dpi=150)
    plt.close(fig)
    print(f"P13 DONE | Verdict={verdict}")
    for w in w_names:
        print(f"  [{w}] " + " | ".join(f"{c}:{summary[w][c]['bpi_mean']:.2f}b" for c in c_list))


if __name__ == "__main__":
    run_experiment()
