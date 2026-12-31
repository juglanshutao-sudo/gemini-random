#!/usr/bin/env python3
"""
P11 Exploratory R&D: Floyd vs Brent vs Nivasch Stack vs Hash-Set Cycle Detection
Batch: 20270101-gem-80c5 (gem80c5)

Falsifiable Hypothesis:
  H1 (Long-Tail Short-Cycle): On rho-shaped functional graphs with long tail mu~U[800,1400] and
      short cycle lambda~U[20,60], Brent's power-of-two algorithm performs statistically
      significantly fewer f(x) evaluations than Floyd's tortoise-and-hare
      (paired t-test, 12 seeds, df=11, alpha=0.05, |t| > 2.201), while recovering exact (mu, lambda).
  H2 (Short-Tail Long-Cycle): On short tail mu~U[10,50] and long cycle lambda~U[800,1400],
      Brent still beats Floyd significantly, while Nivasch's O(log(mu+lambda)) stack detector
      achieves even fewer evaluations than Brent.
  H3 (Random Mapping Birthday Graph): On random mappings f: [0..M-1]->[0..M-1] (M=200,000),
      Brent and Nivasch both outperform Floyd in evaluations, while Hash-Set achieves the
      information-theoretic minimum (mu + lambda) at O(mu + lambda) memory cost.
"""
import json
import math
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(8011, 8023))  # 12 reproducible seeds
TRIALS_PER_SEED = 25
T_CRIT_DF11 = 2.201


class RhoFunc:
    """Explicit rho-shaped graph with exact tail mu and cycle length lambda."""
    def __init__(self, mu: int, lam: int, perm_seed: int):
        self.mu = mu
        self.lam = lam
        rng = random.Random(perm_seed)
        n = mu + lam
        ids = list(range(n))
        rng.shuffle(ids)
        self.start = ids[0]
        self.nxt = {}
        for i in range(n - 1):
            self.nxt[ids[i]] = ids[i + 1]
        self.nxt[ids[n - 1]] = ids[mu]

    def __call__(self, x: int) -> int:
        return self.nxt[x]


class RandomMapFunc:
    """Random mapping f: [0..M-1] -> [0..M-1] using SplitMix64 avalanche hash (avoids permutation-polynomial full cycles)."""
    def __init__(self, m: int, seed: int):
        rng = random.Random(seed)
        self.m = m
        self.k1 = rng.getrandbits(64)
        self.start = rng.randrange(0, m)

    def __call__(self, x: int) -> int:
        z = ((x + self.k1) * 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        return (z ^ (z >> 31)) % self.m


def detect_floyd(f, x0: int):
    evals = 0
    tortoise = f(x0); evals += 1
    hare = f(tortoise); evals += 1
    while tortoise != hare:
        tortoise = f(tortoise); evals += 1
        hare = f(f(hare)); evals += 2
    # Find mu
    mu = 0
    tortoise = x0
    while tortoise != hare:
        tortoise = f(tortoise); evals += 1
        hare = f(hare); evals += 1
        mu += 1
    # Find lambda
    lam = 1
    hare = f(tortoise); evals += 1
    while tortoise != hare:
        hare = f(hare); evals += 1
        lam += 1
    return mu, lam, evals


def detect_brent(f, x0: int):
    evals = 0
    power = lam = 1
    tortoise = x0
    hare = f(x0); evals += 1
    while tortoise != hare:
        if power == lam:
            tortoise = hare
            power *= 2
            lam = 0
        hare = f(hare); evals += 1
        lam += 1
    # Find mu
    tortoise = hare = x0
    for _ in range(lam):
        hare = f(hare); evals += 1
    mu = 0
    while tortoise != hare:
        tortoise = f(tortoise); evals += 1
        hare = f(hare); evals += 1
        mu += 1
    return mu, lam, evals


def detect_nivasch(f, x0: int):
    """Nivasch (2004) single-stack cycle detection (O(log(mu+lambda)) expected space)."""
    evals = 0
    stack = []  # monotone increasing (val, step)
    x = x0
    step = 0
    while True:
        while stack and stack[-1][0] > x:
            stack.pop()
        if stack and stack[-1][0] == x:
            lam = step - stack[-1][1]
            break
        stack.append((x, step))
        x = f(x); evals += 1
        step += 1
    # Find mu using known lambda
    tortoise = hare = x0
    for _ in range(lam):
        hare = f(hare); evals += 1
    mu = 0
    while tortoise != hare:
        tortoise = f(tortoise); evals += 1
        hare = f(hare); evals += 1
        mu += 1
    return mu, lam, evals


def detect_hashset(f, x0: int):
    evals = 0
    seen = {x0: 0}
    x = x0
    step = 0
    while True:
        x = f(x); evals += 1
        step += 1
        if x in seen:
            mu = seen[x]
            lam = step - mu
            return mu, lam, evals
        seen[x] = step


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


def run_regime(name, gen_fn):
    evals = {m: [] for m in ["floyd", "brent", "nivasch", "hashset"]}
    for seed in SEEDS:
        rng = random.Random(seed)
        tot = {m: 0 for m in evals}
        for t in range(TRIALS_PER_SEED):
            f = gen_fn(rng, seed * 100 + t)
            m1, l1, e1 = detect_floyd(f, f.start)
            m2, l2, e2 = detect_brent(f, f.start)
            m3, l3, e3 = detect_nivasch(f, f.start)
            m4, l4, e4 = detect_hashset(f, f.start)
            assert (m1, l1) == (m2, l2) == (m3, l3) == (m4, l4), f"Mismatch in {name}: {(m1,l1)} vs {(m2,l2)} vs {(m3,l3)} vs {(m4,l4)}"
            tot["floyd"] += e1
            tot["brent"] += e2
            tot["nivasch"] += e3
            tot["hashset"] += e4
        for m in evals:
            evals[m].append(tot[m] / TRIALS_PER_SEED)
    summary = {
        m: {"mean_evals": round(float(np.mean(v)), 1), "std_evals": round(float(np.std(v, ddof=1)), 1)}
        for m, v in evals.items()
    }
    tests = {
        "brent_vs_floyd": paired_t_df11(evals["brent"], evals["floyd"]),
        "nivasch_vs_brent": paired_t_df11(evals["nivasch"], evals["brent"]),
        "nivasch_vs_floyd": paired_t_df11(evals["nivasch"], evals["floyd"]),
        "brent_vs_hashset": paired_t_df11(evals["brent"], evals["hashset"]),
    }
    return {"regime": name, "summary": summary, "paired_t_tests": tests}


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    r1 = run_regime("long_tail_short_cycle", lambda rng, s: RhoFunc(rng.randint(800, 1400), rng.randint(20, 60), s))
    r2 = run_regime("short_tail_long_cycle", lambda rng, s: RhoFunc(rng.randint(10, 50), rng.randint(800, 1400), s))
    r3 = run_regime("random_mapping_birthday", lambda rng, s: RandomMapFunc(200_000, s))

    h1 = r1["paired_t_tests"]["brent_vs_floyd"]["sig_005"] and r1["paired_t_tests"]["brent_vs_floyd"]["mean_diff"] < 0
    h2_bf = r2["paired_t_tests"]["brent_vs_floyd"]["sig_005"] and r2["paired_t_tests"]["brent_vs_floyd"]["mean_diff"] < 0
    h2_nb = r2["paired_t_tests"]["nivasch_vs_brent"]["sig_005"] and r2["paired_t_tests"]["nivasch_vs_brent"]["mean_diff"] < 0
    h3 = (
        r3["paired_t_tests"]["brent_vs_floyd"]["sig_005"] and r3["paired_t_tests"]["brent_vs_floyd"]["mean_diff"] < 0
        and r3["paired_t_tests"]["nivasch_vs_floyd"]["sig_005"] and r3["paired_t_tests"]["nivasch_vs_floyd"]["mean_diff"] < 0
    )
    verdict = "成立" if (h1 and h2_bf and h2_nb and h3) else ("部分成立" if (h1 or h2_bf) else "已否证")
    if h1 and h2_bf and h3 and not h2_nb:
        verdict = "有条件成立"

    results = {
        "project_id": "floyd-brent-nivasch-cycle-detect-lab--gem80c5--p11",
        "batch_id": "20270101-gem-80c5",
        "seeds": SEEDS,
        "trials_per_seed": TRIALS_PER_SEED,
        "verdict": verdict,
        "h1_long_tail_brent_beats_floyd": h1,
        "h2_long_cycle_brent_beats_floyd": h2_bf,
        "h2_long_cycle_nivasch_beats_brent": h2_nb,
        "h3_birthday_both_beat_floyd": h3,
        "regimes": [r1, r2, r3],
    }
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=140)
    methods = ["floyd", "brent", "nivasch", "hashset"]
    labels = ["Floyd\nO(1) Mem", "Brent\nO(1) Mem", "Nivasch\nO(log n)", "Hash-Set\nO(n) Mem"]
    colors = ["#ef4444", "#2563eb", "#059669", "#7c3aed"]
    titles = [
        "Regime 1: Long Tail, Short Cycle\n(μ∈[800,1400], λ∈[20,60])",
        "Regime 2: Short Tail, Long Cycle\n(μ∈[10,50], λ∈[800,1400])",
        "Regime 3: Random Mapping\n(M=200,000 Birthday Graph)",
    ]
    for ax, reg, title in zip(axes, [r1, r2, r3], titles):
        means = [reg["summary"][m]["mean_evals"] for m in methods]
        stds = [reg["summary"][m]["std_evals"] for m in methods]
        bars = ax.bar(labels, means, yerr=stds, capsize=4, color=colors, alpha=0.88, edgecolor="#1e293b")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Mean f(x) Evaluations (lower is better)", fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ymax = max(m + sd for m, sd in zip(means, stds)) * 1.24 + 50.0
        ax.set_ylim(0, ymax)
        for bar, m_val, sd_val in zip(bars, means, stds):
            ax.text(bar.get_x() + bar.get_width() / 2.0, m_val + sd_val + ymax * 0.025,
                    f"{m_val:.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    en_verdict = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}.get(verdict, verdict)
    fig.suptitle(f"P11 Cycle Detection Evaluations ({TRIALS_PER_SEED} Trials × 12 Seeds) — Verdict: {en_verdict}",
                 fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(os.path.join(out_dir, "benchmark_plot.png"), bbox_inches="tight")
    plt.close(fig)

    print(f"P11 DONE | verdict={verdict} | h1={h1} h2_bf={h2_bf} h2_nb={h2_nb} h3={h3}")
    for reg in [r1, r2, r3]:
        s = reg["summary"]
        print(f"  {reg['regime']}: Floyd={s['floyd']['mean_evals']} Brent={s['brent']['mean_evals']} "
              f"Nivasch={s['nivasch']['mean_evals']} Hash={s['hashset']['mean_evals']} | "
              f"t(B-F)={reg['paired_t_tests']['brent_vs_floyd']['t_stat']}")


if __name__ == "__main__":
    main()
