#!/usr/bin/env python3
"""
Morris (1978) Probabilistic Counter vs Morris+ (k-way avg) vs Morris-Beta (b=sqrt(2)) vs Exact 32-bit Counter.
12-seed reproducible benchmark across 3 stream scales: N=100, N=10000, N=200000.
"""
import json
import math
import random
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = [101 + 101 * i for i in range(12)]
T_CRIT_DF11 = 2.201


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


def run_morris(n, rng):
    c = 0
    for _ in range(n):
        if rng.random() < (2.0 ** (-c)):
            c += 1
    est = (2 ** c) - 1
    bits = 8  # 1 byte register
    return est, bits


def run_morris_plus(n, rng, k=8):
    cs = [0] * k
    for _ in range(n):
        for j in range(k):
            if rng.random() < (2.0 ** (-cs[j])):
                cs[j] += 1
    est = sum((2 ** c) - 1 for c in cs) / k
    bits = 8 * k
    return est, bits


def run_morris_beta(n, rng, b=math.sqrt(2.0)):
    # Generalized Morris with base b = sqrt(2): increment with prob b^(-c); unbiased est = (b^c - 1)/(b - 1)
    c = 0
    for _ in range(n):
        if rng.random() < (b ** (-c)):
            c += 1
    est = (b ** c - 1.0) / (b - 1.0)
    bits = 8  # 8-bit register suffices up to b^255 ~ 2^127
    return est, bits


def run_exact(n, rng):
    return float(n), 32


def main():
    regimes = [
        {"name": "Small (N=100)", "n": 100},
        {"name": "Medium (N=10,000)", "n": 10000},
        {"name": "Large (N=200,000)", "n": 200000},
    ]
    methods = ["Morris", "Morris+ (k=8)", "Morris-Beta (b=sqrt2)", "Exact (32-bit)"]
    results = {"seeds": SEEDS, "t_crit_df11": T_CRIT_DF11, "regimes": {}}

    for reg in regimes:
        n = reg["n"]
        rel_errs = {m: [] for m in methods}
        bits_map = {m: 0 for m in methods}
        for seed in SEEDS:
            r1 = random.Random(seed * 17 + 1)
            r2 = random.Random(seed * 17 + 2)
            r3 = random.Random(seed * 17 + 3)
            r4 = random.Random(seed * 17 + 4)
            for name, fn, rng in [
                ("Morris", run_morris, r1),
                ("Morris+ (k=8)", run_morris_plus, r2),
                ("Morris-Beta (b=sqrt2)", run_morris_beta, r3),
                ("Exact (32-bit)", run_exact, r4),
            ]:
                est, b = fn(n, rng)
                rel_errs[name].append(abs(est - n) / n)
                bits_map[name] = b

        summary = {}
        for m in methods:
            arr = rel_errs[m]
            mean_e = sum(arr) / len(arr)
            std_e = math.sqrt(sum((x - mean_e) ** 2 for x in arr) / (len(arr) - 1))
            summary[m] = {
                "mean_rel_err": round(mean_e, 5),
                "std_rel_err": round(std_e, 5),
                "bits": bits_map[m],
                "per_seed": [round(x, 5) for x in arr],
            }

        tests = {
            "MorrisPlus_vs_Morris": paired_t_df11(rel_errs["Morris+ (k=8)"], rel_errs["Morris"]),
            "MorrisBeta_vs_Morris": paired_t_df11(rel_errs["Morris-Beta (b=sqrt2)"], rel_errs["Morris"]),
            "MorrisPlus_vs_MorrisBeta": paired_t_df11(rel_errs["Morris+ (k=8)"], rel_errs["Morris-Beta (b=sqrt2)"]),
        }
        results["regimes"][reg["name"]] = {"n": n, "summary": summary, "paired_tests": tests}

    out_dir = Path(__file__).parent
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=150)
    reg_names = [r["name"] for r in regimes]
    x = np.arange(len(reg_names))
    width = 0.2
    colors = ["#d95f02", "#1b9e77", "#7570b3", "#4d4d4d"]

    ax = axes[0]
    for idx, m in enumerate(methods):
        means = [results["regimes"][rn]["summary"][m]["mean_rel_err"] * 100 for rn in reg_names]
        stds = [results["regimes"][rn]["summary"][m]["std_rel_err"] * 100 for rn in reg_names]
        bars = ax.bar(x + (idx - 1.5) * width, means, width, yerr=stds, capsize=3, label=m, color=colors[idx], alpha=0.9)
        for bar, val, sd in zip(bars, means, stds):
            if val > 0.5:
                ax.text(bar.get_x() + bar.get_width() / 2, val + sd + 2.2, f"{val:.1f}%", ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels(reg_names, fontsize=9)
    ax.set_ylabel("Mean Relative Error (%) [12 seeds ± SD]")
    ax.set_title("Relative Error Across Stream Scales")
    ax.set_ylim(0, 125)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    ax2 = axes[1]
    bits_vals = [8, 64, 8, 32]
    mean_large = [results["regimes"]["Large (N=200,000)"]["summary"][m]["mean_rel_err"] * 100 for m in methods]
    for idx, m in enumerate(methods):
        ax2.scatter(bits_vals[idx], mean_large[idx], s=140, color=colors[idx], label=m, zorder=4)
        offset_y = 3.0 if idx != 3 else 4.0
        offset_x = 1.5 if bits_vals[idx] < 50 else -14
        ax2.annotate(f"{m.split()[0]}\n({bits_vals[idx]}b, {mean_large[idx]:.1f}%)",
                     (bits_vals[idx], mean_large[idx]),
                     xytext=(bits_vals[idx] + offset_x, mean_large[idx] + offset_y),
                     fontsize=8)
    ax2.set_xlabel("Register Memory Footprint (bits)")
    ax2.set_ylabel("Relative Error at N=200,000 (%)")
    ax2.set_title("Accuracy-Memory Pareto Trade-off (N=200k)")
    ax2.set_xlim(0, 76)
    ax2.set_ylim(-5, max(75, max(mean_large) + 18))
    ax2.grid(True, linestyle="--", alpha=0.35)

    fig.suptitle("Morris Counter vs Morris+ (k=8) vs Morris-Beta (b=sqrt(2)) vs Exact (12 Seeds)", fontsize=11, fontweight="bold")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    plt.savefig(out_dir / "benchmark_plot.png", dpi=150)
    plt.close(fig)
    print("P11 DONE")
    for rn, data in results["regimes"].items():
        print(rn, {k: v["mean_rel_err"] for k, v in data["summary"].items()}, data["paired_tests"])


if __name__ == "__main__":
    main()
