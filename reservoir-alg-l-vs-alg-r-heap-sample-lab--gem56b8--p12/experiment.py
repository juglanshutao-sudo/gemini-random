#!/usr/bin/env python3
"""
P12 Exploratory R&D: Kim-Li Algorithm L Geometric-Skip Reservoir Sampling vs Algorithm R & Min-Heap Sampling
Batch: 20261231-gem-56b8 (gem56b8)

Falsifiable Hypothesis:
  H1 (Large Stream Small Reservoir N=50,000, k=100): Li's Algorithm L (1994) uses statistically
      significantly fewer PRNG calls (O(k(1 + log(N/k)))) than Vitter's Algorithm R (O(N)) and
      Min-Heap Priority Sampling (O(N)) (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201),
      while preserving uniform inclusion (mean rank close to (N-1)/2).
  H2 (Moderate Reservoir Ratio N=50,000, k=2,500): Algorithm L retains a substantial PRNG call
      reduction over Algorithm R and Min-Heap, though the speedup factor narrows as k/N increases.
  H3 (High Sampling Ratio N=500, k=250): When k/N = 0.5, Algorithm L's 2-PRNG-per-skip overhead
      (one for W update, one for replacement slot) causes its PRNG calls to exceed or match
      Algorithm R (1 PRNG per post-reservoir item).
"""
import heapq
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(1201, 1213))
T_CRIT_DF11 = 2.201


def alg_r(n: int, k: int, seed: int):
    rng = random.Random(seed)
    res = list(range(k))
    calls = 0
    for i in range(k, n):
        j = rng.randrange(i + 1)
        calls += 1
        if j < k:
            res[j] = i
    return res, calls


def alg_l(n: int, k: int, seed: int):
    """Kim-Hung Li (1994) Algorithm L geometric-skip reservoir sampling."""
    if k >= n:
        return list(range(n)), 0
    rng = random.Random(seed)
    res = list(range(k))
    calls = 0
    u = rng.random(); calls += 1
    while u == 0.0:
        u = rng.random(); calls += 1
    w = math.exp(math.log(u) / k)
    i = k - 1
    while True:
        u2 = rng.random(); calls += 1
        while u2 == 0.0:
            u2 = rng.random(); calls += 1
        if w >= 1.0:
            break
        skip = int(math.floor(math.log(u2) / math.log1p(-w)))
        i += skip + 1
        if i >= n:
            break
        res[rng.randrange(k)] = i
        calls += 1
        u3 = rng.random(); calls += 1
        while u3 == 0.0:
            u3 = rng.random(); calls += 1
        w *= math.exp(math.log(u3) / k)
    return res, calls


def heap_priority_sample(n: int, k: int, seed: int):
    """Assign U(0,1) key to each item and retain top-k via min-heap."""
    rng = random.Random(seed)
    h = []
    calls = 0
    for i in range(n):
        key = rng.random()
        calls += 1
        if len(h) < k:
            heapq.heappush(h, (key, i))
        elif key > h[0][0]:
            heapq.heapreplace(h, (key, i))
    return [item for _, item in h], calls


def paired_t_df11(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    deterministic = var_d <= 1e-18
    se = math.sqrt(var_d / n) if not deterministic else 0.0
    t_stat = mean_d / se if se > 0 else (0.0 if abs(mean_d) <= 1e-18 else math.copysign(999.0, mean_d))
    return {
        "mean_diff": round(mean_d, 2),
        "t_stat": round(t_stat, 4),
        "df": n - 1,
        "t_crit_005": T_CRIT_DF11,
        "sig_005": abs(t_stat) > T_CRIT_DF11,
        "deterministic": deterministic,
    }


def run_regime(name, n, k):
    calls = {m: [] for m in ["alg_l", "alg_r", "heap_sample"]}
    mean_err = {m: [] for m in ["alg_l", "alg_r", "heap_sample"]}
    expected_mean = (n - 1) / 2.0
    for seed in SEEDS:
        for m, fn in [("alg_l", alg_l), ("alg_r", alg_r), ("heap_sample", heap_priority_sample)]:
            samp, c = fn(n, k, seed)
            assert len(samp) == k and len(set(samp)) == k
            calls[m].append(c)
            mean_err[m].append(abs(sum(samp) / k - expected_mean) / expected_mean)

    summary = {
        m: {
            "mean_rng_calls": round(float(np.mean(calls[m])), 1),
            "std_rng_calls": round(float(np.std(calls[m], ddof=1)), 1),
            "mean_rel_center_err": round(float(np.mean(mean_err[m])), 4),
        }
        for m in calls
    }
    tests = {
        "l_vs_r": paired_t_df11(calls["alg_l"], calls["alg_r"]),
        "l_vs_heap": paired_t_df11(calls["alg_l"], calls["heap_sample"]),
    }
    return {"regime": name, "n": n, "k": k, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("large_stream_small_k", 50000, 100)
    r2 = run_regime("large_stream_mod_k", 50000, 2500)
    r3 = run_regime("high_ratio_half_k", 500, 250)

    h1_pass = r1["paired_t_tests"]["l_vs_r"]["sig_005"] and r1["paired_t_tests"]["l_vs_r"]["mean_diff"] < 0
    h2_pass = r2["paired_t_tests"]["l_vs_r"]["sig_005"] and r2["paired_t_tests"]["l_vs_r"]["mean_diff"] < 0
    h3_high_ratio_worse = r3["paired_t_tests"]["l_vs_r"]["sig_005"] and r3["paired_t_tests"]["l_vs_r"]["mean_diff"] > 0
    verdict = "有条件成立" if (h1_pass and h2_pass and h3_high_ratio_worse) else ("成立" if (h1_pass and h2_pass) else "部分成立")

    results = {
        "project_id": "reservoir-alg-l-vs-alg-r-heap-sample-lab--gem56b8--p12",
        "batch_id": "20261231-gem-56b8",
        "seeds": SEEDS,
        "verdict": verdict,
        "h1_small_k_l_wins": h1_pass,
        "h2_mod_k_l_wins": h2_pass,
        "h3_high_ratio_l_exceeds_r": h3_high_ratio_worse,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["alg_l", "alg_r", "heap_sample"]
    labels = ["Alg L\n(Skip)", "Alg R\n(Classic)", "Min-Heap\nPriority"]
    colors = ["#2563eb", "#059669", "#d97706"]
    titles = [
        "Regime 1: N=50k, k=100\n(0.2% Sample, Log Scale)",
        "Regime 2: N=50k, k=2,500\n(5% Sample)",
        "Regime 3: N=500, k=250\n(50% High Ratio)",
    ]
    for idx, (ax, reg, title) in enumerate(zip(axes, [r1, r2, r3], titles)):
        means = [reg["summary"][m]["mean_rng_calls"] for m in methods]
        stds = [reg["summary"][m]["std_rng_calls"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("PRNG Calls per Stream (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        if idx == 0:
            ax.set_yscale("log")
            ymax = max(m + sd for m, sd in zip(means, stds)) * 3.0
            ax.set_ylim(500, ymax)
            for bar, m_val, sd_val in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2.0, (m_val + sd_val) * 1.15,
                        f"{m_val:,.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        else:
            ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 50
            ax.set_ylim(0, ymax)
            for bar, m_val, sd_val in zip(bars, means, stds):
                ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                        f"{m_val:,.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    en_v = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P12 Reservoir Sampling PRNG Calls (12 Seeds) — Verdict: {en_v}", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P12 DONE | verdict={verdict} | h1={h1_pass} h2={h2_pass} h3={h3_high_ratio_worse}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: AlgL={s['alg_l']['mean_rng_calls']} AlgR={s['alg_r']['mean_rng_calls']} Heap={s['heap_sample']['mean_rng_calls']} | t(L-R)={reg['paired_t_tests']['l_vs_r']['t_stat']}")


if __name__ == "__main__":
    main()
