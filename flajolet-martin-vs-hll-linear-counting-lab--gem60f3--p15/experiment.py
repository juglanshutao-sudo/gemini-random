#!/usr/bin/env python3
"""
Flajolet-Martin (PCSA, m=64, 256B) vs HyperLogLog (m=64 with small-range correction, 48B)
vs Linear Counting (m=512 bits, 64B) vs Exact Set.
12-seed reproducible benchmark across 3 cardinality regimes: Low (N=30), Medium (N=1,000), High (N=20,000).
"""
import hashlib
import json
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [101 + 101 * i for i in range(12)]
T_CRIT_DF11 = 2.201
PHI = 0.77351  # Flajolet-Martin PCSA constant


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        return {"mean_diff": round(mean_d, 6), "t_stat": None, "significant": abs(mean_d) > 1e-12, "note": "deterministic"}
    se = math.sqrt(var_d / n)
    t_stat = mean_d / se
    return {"mean_diff": round(mean_d, 6), "t_stat": round(t_stat, 4), "significant": abs(t_stat) > T_CRIT_DF11}


def hash64(seed, algo, item):
    h = hashlib.blake2b(f"{seed}:{algo}:{item}".encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "big")


def trailing_zeros(x, max_bits=58):
    if x == 0:
        return max_bits
    tz = 0
    while (x & 1) == 0 and tz < max_bits:
        x >>= 1
        tz += 1
    return tz


def leading_zeros_1based(x, width=58):
    if x == 0:
        return width + 1
    return (width - x.bit_length()) + 1


def estimate_pcsa(items, seed, m=64):
    bitmaps = [0] * m
    for x in items:
        h = hash64(seed, "pcsa", x)
        bucket = h & (m - 1)
        rem = h >> 6
        tz = min(trailing_zeros(rem, 31), 31)
        bitmaps[bucket] |= (1 << tz)
    r_sum = 0
    for bm in bitmaps:
        r = 0
        while (bm >> r) & 1:
            r += 1
        r_sum += r
    return (m / PHI) * (2.0 ** (r_sum / m))


def estimate_hll(items, seed, p=6):
    m = 1 << p
    regs = [0] * m
    for x in items:
        h = hash64(seed, "hll", x)
        bucket = h >> (64 - p)
        rem = h & ((1 << (64 - p)) - 1)
        rho = leading_zeros_1based(rem, 64 - p)
        if rho > regs[bucket]:
            regs[bucket] = rho
    alpha_m = 0.709  # exact HLL constant for m=64
    raw = alpha_m * (m * m) / sum(2.0 ** (-r) for r in regs)
    zeros = regs.count(0)
    if raw <= 2.5 * m and zeros > 0:
        return m * math.log(m / zeros)
    return raw


def estimate_linear_counting(items, seed, m_bits=512):
    seen = [False] * m_bits
    for x in items:
        h = hash64(seed, "lc", x)
        seen[h % m_bits] = True
    zeros = seen.count(False)
    if zeros == 0:
        return m_bits * math.log(m_bits)
    return -m_bits * math.log(zeros / m_bits)


def main():
    regimes = [
        {"name": "Low (N=30)", "n": 30},
        {"name": "Medium (N=1,000)", "n": 1000},
        {"name": "High (N=20,000)", "n": 20000},
    ]
    methods = ["FM-PCSA (m=64, 256B)", "HyperLogLog (m=64, 48B)", "Linear Counting (512b, 64B)", "Exact Set"]
    results = {"seeds": SEEDS, "t_crit_df11": T_CRIT_DF11, "regimes": {}}

    for reg in regimes:
        n = reg["n"]
        rel_errs = {m: [] for m in methods}
        for seed in SEEDS:
            # Generate stream with 1.5x duplicates to verify distinctness invariance
            items = [f"k_{seed}_{i}" for i in range(n)]
            stream = items + items[: n // 2]
            e_pcsa = estimate_pcsa(stream, seed, m=64)
            e_hll = estimate_hll(stream, seed, p=6)
            e_lc = estimate_linear_counting(stream, seed, m_bits=512)
            rel_errs["FM-PCSA (m=64, 256B)"].append(abs(e_pcsa - n) / n)
            rel_errs["HyperLogLog (m=64, 48B)"].append(abs(e_hll - n) / n)
            rel_errs["Linear Counting (512b, 64B)"].append(abs(e_lc - n) / n)
            rel_errs["Exact Set"].append(0.0)

        summary = {}
        for m in methods:
            arr = rel_errs[m]
            mean_e = sum(arr) / len(arr)
            std_e = math.sqrt(sum((x - mean_e) ** 2 for x in arr) / (len(arr) - 1))
            summary[m] = {
                "mean_rel_err": round(mean_e, 5),
                "std_rel_err": round(std_e, 5),
                "per_seed": [round(x, 5) for x in arr],
            }

        tests = {
            "PCSA_vs_HLL": paired_t_df11(rel_errs["FM-PCSA (m=64, 256B)"], rel_errs["HyperLogLog (m=64, 48B)"]),
            "PCSA_vs_LC": paired_t_df11(rel_errs["FM-PCSA (m=64, 256B)"], rel_errs["Linear Counting (512b, 64B)"]),
            "HLL_vs_LC": paired_t_df11(rel_errs["HyperLogLog (m=64, 48B)"], rel_errs["Linear Counting (512b, 64B)"]),
        }
        results["regimes"][reg["name"]] = {"n": n, "summary": summary, "paired_tests": tests}

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=150)
    reg_names = [r["name"] for r in regimes]
    x = np.arange(len(reg_names))
    w = 0.24
    plot_methods = ["FM-PCSA (m=64, 256B)", "HyperLogLog (m=64, 48B)", "Linear Counting (512b, 64B)"]
    colors = ["#1b9e77", "#7570b3", "#d95f02"]

    ax = axes[0]
    for idx, m in enumerate(plot_methods):
        means = [results["regimes"][rn]["summary"][m]["mean_rel_err"] * 100 for rn in reg_names]
        stds = [results["regimes"][rn]["summary"][m]["std_rel_err"] * 100 for rn in reg_names]
        bars = ax.bar(x + (idx - 1) * w, means, w, yerr=stds, capsize=3, label=m, color=colors[idx], alpha=0.9)
        for bar, v, sd in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2, v + sd + 3.5, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_names, fontsize=8.5)
    ax.set_ylabel("Mean Relative Error (%) [12 seeds ± SD]")
    ax.set_title("Cardinality Relative Error Across 3 Scales")
    ax.set_ylim(0, 275)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(fontsize=7.6, loc="upper right")

    ax2 = axes[1]
    data_box = [
        [v * 100 for v in results["regimes"]["Medium (N=1,000)"]["summary"]["FM-PCSA (m=64, 256B)"]["per_seed"]],
        [v * 100 for v in results["regimes"]["Medium (N=1,000)"]["summary"]["HyperLogLog (m=64, 48B)"]["per_seed"]],
        [v * 100 for v in results["regimes"]["High (N=20,000)"]["summary"]["FM-PCSA (m=64, 256B)"]["per_seed"]],
        [v * 100 for v in results["regimes"]["High (N=20,000)"]["summary"]["HyperLogLog (m=64, 48B)"]["per_seed"]],
    ]
    bp = ax2.boxplot(data_box, tick_labels=["PCSA\n(1k)", "HLL\n(1k)", "PCSA\n(20k)", "HLL\n(20k)"], patch_artist=True)
    for patch, col in zip(bp["boxes"], ["#1b9e77", "#7570b3", "#1b9e77", "#7570b3"]):
        patch.set_facecolor(col)
        patch.set_alpha(0.65)
    ax2.set_ylabel("Per-Seed Relative Error (%)")
    ax2.set_title("PCSA (256B) vs HLL (48B) Spread at N=1k & 20k")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle("Flajolet-Martin (PCSA) vs HyperLogLog vs Linear Counting (12 Seeds)", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P15 DONE")
    for rn, data in results["regimes"].items():
        print(rn, {k: v["mean_rel_err"] for k, v in data["summary"].items()}, data["paired_tests"])


if __name__ == "__main__":
    main()
