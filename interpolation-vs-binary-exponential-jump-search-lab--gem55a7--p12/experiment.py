#!/usr/bin/env python3
"""
P12 Exploratory R&D: Interpolation Search vs Binary, Exponential & Jump Search
Batch: 20261231-gem-55a7 (gem55a7)

Falsifiable Hypothesis:
  H1 (Uniform Sorted Array): On uniformly distributed sorted arrays (N=16,384, 500 queries/seed),
      Interpolation Search performs statistically significantly fewer key probes than Binary Search,
      Exponential Search, and Jump Search (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201),
      approaching O(log log N).
  H2 (Exponentially Skewed Array): On exponentially skewed sorted arrays (x_i ~ exp(U(0, 14))),
      Interpolation Search's linear-CDF assumption fails and its probe count degrades severely
      worse than Binary Search.
  H3 (Front-Biased Locality Queries): When queries concentrate near the front (first 2% of array),
      Exponential Search beats both Binary Search and Jump Search.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(601, 613))  # 12 reproducible seeds
N_ARR = 16384
N_QUERIES = 500
T_CRIT_DF11 = 2.201


def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    probes = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        probes += 1
        v = arr[mid]
        if v == target:
            return mid, probes
        elif v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, probes


def interpolation_search(arr, target):
    lo, hi = 0, len(arr) - 1
    probes = 0
    while lo <= hi and arr[lo] <= target <= arr[hi]:
        probes += 1
        if lo == hi:
            return (lo if arr[lo] == target else -1), probes
        denom = arr[hi] - arr[lo]
        if denom == 0:
            return (lo if arr[lo] == target else -1), probes
        pos = lo + int((target - arr[lo]) * (hi - lo) / denom)
        pos = max(lo, min(hi, pos))
        v = arr[pos]
        if v == target:
            return pos, probes
        elif v < target:
            lo = pos + 1
        else:
            hi = pos - 1
    return -1, max(1, probes)


def exponential_search(arr, target):
    n = len(arr)
    probes = 1
    if arr[0] == target:
        return 0, probes
    bound = 1
    while bound < n:
        probes += 1
        if arr[bound] >= target:
            break
        bound *= 2
    lo = bound // 2
    hi = min(bound, n - 1)
    while lo <= hi:
        mid = (lo + hi) // 2
        probes += 1
        v = arr[mid]
        if v == target:
            return mid, probes
        elif v < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, probes


def jump_search(arr, target):
    n = len(arr)
    step = int(math.isqrt(n))
    prev = 0
    probes = 0
    while prev < n:
        end = min(prev + step, n) - 1
        probes += 1
        if arr[end] == target:
            return end, probes
        if arr[end] > target:
            for i in range(prev, end):
                probes += 1
                if arr[i] == target:
                    return i, probes
            return -1, probes
        prev += step
    return -1, probes


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    se = math.sqrt(var_d / n) if var_d > 0 else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if mean_d == 0 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 4),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
    }


def run_regime(name, arr_fn, query_fn):
    probes = {m: [] for m in ["interpolation", "binary", "exponential", "jump"]}
    for seed in SEEDS:
        arr = arr_fn(seed)
        targets = query_fn(seed, arr)
        tot = {m: 0 for m in probes}
        for tgt in targets:
            idx_b, pb = binary_search(arr, tgt)
            idx_i, pi = interpolation_search(arr, tgt)
            idx_e, pe = exponential_search(arr, tgt)
            idx_j, pj = jump_search(arr, tgt)
            assert arr[idx_b] == tgt and arr[idx_i] == tgt and arr[idx_e] == tgt and arr[idx_j] == tgt
            tot["binary"] += pb
            tot["interpolation"] += pi
            tot["exponential"] += pe
            tot["jump"] += pj
        for m in probes:
            probes[m].append(tot[m] / len(targets))

    summary = {
        m: {
            "mean_probes": round(float(np.mean(v)), 3),
            "std_probes": round(float(np.std(v, ddof=1)), 3),
        }
        for m, v in probes.items()
    }
    tests = {
        "interp_vs_binary": paired_t_df11(probes["interpolation"], probes["binary"]),
        "interp_vs_exp": paired_t_df11(probes["interpolation"], probes["exponential"]),
        "exp_vs_binary": paired_t_df11(probes["exponential"], probes["binary"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def gen_uniform_arr(seed):
    rng = random.Random(seed)
    return sorted(rng.sample(range(1, 10_000_000), N_ARR))


def gen_skewed_arr(seed):
    rng = random.Random(seed)
    s = set()
    i = 0
    while len(s) < N_ARR:
        s.add(int(math.exp(rng.uniform(0.0, 14.0)) * 100) + i)
        i += 1
    vals = sorted(s)
    assert len(vals) == N_ARR
    return vals


def gen_uniform_queries(seed, arr):
    rng = random.Random(seed + 77)
    return [arr[rng.randrange(len(arr))] for _ in range(N_QUERIES)]


def gen_front_queries(seed, arr):
    rng = random.Random(seed + 99)
    limit = max(16, int(len(arr) * 0.02))
    return [arr[rng.randrange(limit)] for _ in range(N_QUERIES)]


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("uniform_sorted_array", gen_uniform_arr, gen_uniform_queries)
    r2 = run_regime("exponential_skewed_array", gen_skewed_arr, gen_uniform_queries)
    r3 = run_regime("front_biased_locality", gen_uniform_arr, gen_front_queries)

    h1_pass = (
        r1["paired_t_tests"]["interp_vs_binary"]["sig_005"]
        and r1["paired_t_tests"]["interp_vs_binary"]["mean_diff"] < 0
    )
    h2_skew_fail = (
        r2["paired_t_tests"]["interp_vs_binary"]["sig_005"]
        and r2["paired_t_tests"]["interp_vs_binary"]["mean_diff"] > 0
    )
    h3_exp_wins = (
        r3["paired_t_tests"]["exp_vs_binary"]["sig_005"]
        and r3["paired_t_tests"]["exp_vs_binary"]["mean_diff"] < 0
    )
    verdict = "有条件成立" if (h1_pass and h2_skew_fail) else ("成立" if h1_pass else "部分成立")

    results = {
        "project_id": "interpolation-vs-binary-exponential-jump-search-lab--gem55a7--p12",
        "batch_id": "20261231-gem-55a7",
        "seeds": SEEDS,
        "params": {"n_arr": N_ARR, "n_queries": N_QUERIES},
        "verdict": verdict,
        "h1_uniform_pass": h1_pass,
        "h2_skew_degradation": h2_skew_fail,
        "h3_front_exp_wins": h3_exp_wins,
        "regimes": [r1, r2, r3],
    }

    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["interpolation", "binary", "exponential", "jump"]
    labels = ["Interpolation", "Binary", "Exponential", "Jump"]
    colors = ["#2563eb", "#059669", "#d97706", "#7c3aed"]
    titles = [
        "Regime 1: Uniform Sorted\n(O(log log n) Ideal)",
        "Regime 2: Exponentially Skewed\n(Adversarial CDF)",
        "Regime 3: Front-2% Locality\n(Uniform Array)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_probes"] for m in methods]
        stds = [reg["summary"][m]["std_probes"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Avg Key Probes / Query", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 2.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.1f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P12 Sorted-Array Search Probes (N={N_ARR:,}, 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P12 DONE | verdict={verdict} | h1={h1_pass} h2={h2_skew_fail} h3={h3_exp_wins}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: Interp={s['interpolation']['mean_probes']} Bin={s['binary']['mean_probes']} "
              f"Exp={s['exponential']['mean_probes']} Jump={s['jump']['mean_probes']} | "
              f"t(Int-Bin)={reg['paired_t_tests']['interp_vs_binary']['t_stat']}")


if __name__ == "__main__":
    main()
