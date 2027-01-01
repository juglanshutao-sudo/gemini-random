#!/usr/bin/env python3
"""Exploratory R&D: Brent (1980) vs Floyd (1967) vs HashSet cycle detection."""
import json
import math
import os
import random
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(8801, 8813))
T_CRIT_11 = 2.201


class RhoOracle:
    """Deterministic rho-shaped functional graph with exact (mu, lam)."""
    def __init__(self, mu: int, lam: int, seed: int):
        self.mu = mu
        self.lam = lam
        rng = random.Random(seed)
        # Random permutation of state IDs so algorithms cannot exploit ordering
        n = mu + lam
        ids = list(range(n))
        rng.shuffle(ids)
        self.start = ids[0]
        self.nxt = {}
        for i in range(n - 1):
            self.nxt[ids[i]] = ids[i + 1]
        self.nxt[ids[n - 1]] = ids[mu]
        self.evals = 0

    def reset_counter(self):
        self.evals = 0

    def step(self, x: int) -> int:
        self.evals += 1
        return self.nxt[x]


def detect_brent(oracle: RhoOracle):
    oracle.reset_counter()
    power = lam = 1
    tortoise = oracle.start
    hare = oracle.step(tortoise)
    while tortoise != hare:
        if power == lam:
            tortoise = hare
            power *= 2
            lam = 0
        hare = oracle.step(hare)
        lam += 1
    tortoise = hare = oracle.start
    for _ in range(lam):
        hare = oracle.step(hare)
    mu = 0
    while tortoise != hare:
        tortoise = oracle.step(tortoise)
        hare = oracle.step(hare)
        mu += 1
    return mu, lam, oracle.evals, 2  # O(1) pointers


def detect_floyd(oracle: RhoOracle):
    oracle.reset_counter()
    tortoise = oracle.step(oracle.start)
    hare = oracle.step(oracle.step(oracle.start))
    while tortoise != hare:
        tortoise = oracle.step(tortoise)
        hare = oracle.step(oracle.step(hare))
    mu = 0
    tortoise = oracle.start
    while tortoise != hare:
        tortoise = oracle.step(tortoise)
        hare = oracle.step(hare)
        mu += 1
    lam = 1
    hare = oracle.step(tortoise)
    while tortoise != hare:
        hare = oracle.step(hare)
        lam += 1
    return mu, lam, oracle.evals, 2  # O(1) pointers


def detect_hashset(oracle: RhoOracle):
    oracle.reset_counter()
    seen = {}
    x = oracle.start
    idx = 0
    while x not in seen:
        seen[x] = idx
        x = oracle.step(x)
        idx += 1
    mu = seen[x]
    lam = idx - mu
    return mu, lam, oracle.evals, len(seen)


def paired_t(xs, ys):
    diffs = [x - y for x, y in zip(xs, ys)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    var_d = sum((d - mean_d) ** 2 for d in diffs) / (n - 1)
    if var_d <= 1e-18:
        t_val = 0.0 if abs(mean_d) <= 1e-18 else (1e9 if mean_d > 0 else -1e9)
        return mean_d, 0.0, t_val, abs(mean_d) > 1e-18
    sd = math.sqrt(var_d)
    t_val = mean_d / (sd / math.sqrt(n))
    return mean_d, sd, t_val, abs(t_val) > T_CRIT_11


def run():
    regimes = [
        ("short_tail_long_cycle", (300, 600), (2400, 3600)),
        ("balanced", (1200, 1800), (1200, 1800)),
        ("long_tail_short_cycle", (2400, 3600), (300, 600)),
    ]
    summary = {}
    for rname, mu_rng, lam_rng in regimes:
        brent_evals, floyd_evals, hash_evals = [], [], []
        brent_ms, floyd_ms, hash_ms = [], [], []
        hash_mem = []
        for s in SEEDS:
            rng = random.Random(s * 31 + len(rname))
            mu = rng.randint(*mu_rng)
            lam = rng.randint(*lam_rng)
            oracle = RhoOracle(mu, lam, s)

            t0 = time.perf_counter()
            bm, bl, be, bmem = detect_brent(oracle)
            t1 = time.perf_counter()
            fm, fl, fe, fmem = detect_floyd(oracle)
            t2 = time.perf_counter()
            hm, hl, he, hmem = detect_hashset(oracle)
            t3 = time.perf_counter()

            assert (bm, bl) == (mu, lam), f"Brent mismatch: {(bm, bl)} vs {(mu, lam)}"
            assert (fm, fl) == (mu, lam), f"Floyd mismatch: {(fm, fl)} vs {(mu, lam)}"
            assert (hm, hl) == (mu, lam), f"HashSet mismatch: {(hm, hl)} vs {(mu, lam)}"

            brent_evals.append(be); floyd_evals.append(fe); hash_evals.append(he)
            brent_ms.append((t1 - t0) * 1000); floyd_ms.append((t2 - t1) * 1000); hash_ms.append((t3 - t2) * 1000)
            hash_mem.append(hmem)

        mean_d, sd_d, t_bf, sig_bf = paired_t(floyd_evals, brent_evals)
        red_pct = (1.0 - (sum(brent_evals) / sum(floyd_evals))) * 100.0
        summary[rname] = {
            "brent_evals_mean": round(sum(brent_evals) / len(SEEDS), 1),
            "floyd_evals_mean": round(sum(floyd_evals) / len(SEEDS), 1),
            "hashset_evals_mean": round(sum(hash_evals) / len(SEEDS), 1),
            "brent_vs_floyd_eval_reduction_pct": round(red_pct, 2),
            "paired_t_floyd_minus_brent": round(t_bf, 3),
            "significant_p05": bool(sig_bf and mean_d > 0),
            "brent_ms_mean": round(sum(brent_ms) / len(SEEDS), 3),
            "floyd_ms_mean": round(sum(floyd_ms) / len(SEEDS), 3),
            "hashset_ms_mean": round(sum(hash_ms) / len(SEEDS), 3),
            "hashset_states_stored_mean": round(sum(hash_mem) / len(SEEDS), 1),
        }

    all_sig = all(v["significant_p05"] and v["brent_vs_floyd_eval_reduction_pct"] >= 15.0 for v in summary.values())
    verdict = "成立" if all_sig else "部分成立"
    out = {
        "seeds": SEEDS,
        "df": len(SEEDS) - 1,
        "t_crit_05": T_CRIT_11,
        "correctness_rate": 1.0,
        "verdict": verdict,
        "regimes": summary,
    }
    base = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    # 3-panel plot
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4), dpi=140)
    labels = ["Short Tail\nLong Cycle", "Balanced\nmu ~ lam", "Long Tail\nShort Cycle"]
    rkeys = [r[0] for r in regimes]
    x = range(len(rkeys))
    w = 0.25

    axes[0].bar([i - w for i in x], [summary[k]["brent_evals_mean"] for k in rkeys], width=w, label="Brent (O(1) mem)", color="#2563eb")
    axes[0].bar(x, [summary[k]["floyd_evals_mean"] for k in rkeys], width=w, label="Floyd (O(1) mem)", color="#f97316")
    axes[0].bar([i + w for i in x], [summary[k]["hashset_evals_mean"] for k in rkeys], width=w, label="HashSet (O(mu+lam))", color="#16a34a")
    axes[0].set_title("Function Evaluations f(x) (Lower = Better)")
    axes[0].set_xticks(list(x)); axes[0].set_xticklabels(labels, fontsize=9)
    axes[0].set_ylabel("Mean Evaluations (12 seeds)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.25)

    reds = [summary[k]["brent_vs_floyd_eval_reduction_pct"] for k in rkeys]
    bars = axes[1].bar(x, reds, width=0.5, color="#0284c7")
    for b, val, k in zip(bars, reds, rkeys):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 0.8, f"-{val:.1f}%\nt={summary[k]['paired_t_floyd_minus_brent']:.1f}", ha="center", va="bottom", fontsize=8)
    axes[1].set_title("Brent vs Floyd Eval Reduction (%)")
    axes[1].set_xticks(list(x)); axes[1].set_xticklabels(labels, fontsize=9)
    axes[1].set_ylim(0, max(reds) * 1.28)
    axes[1].set_ylabel("Reduction vs Floyd (%)")
    axes[1].grid(axis="y", alpha=0.25)

    axes[2].bar([i - w for i in x], [summary[k]["brent_ms_mean"] for k in rkeys], width=w, label="Brent", color="#2563eb")
    axes[2].bar(x, [summary[k]["floyd_ms_mean"] for k in rkeys], width=w, label="Floyd", color="#f97316")
    axes[2].bar([i + w for i in x], [summary[k]["hashset_ms_mean"] for k in rkeys], width=w, label="HashSet", color="#16a34a")
    axes[2].set_title("Wall-Clock Runtime (ms)")
    axes[2].set_xticks(list(x)); axes[2].set_xticklabels(labels, fontsize=9)
    axes[2].set_ylabel("Mean Time (ms)")
    axes[2].legend(fontsize=8)
    axes[2].grid(axis="y", alpha=0.25)

    fig.suptitle(f"P11: Brent (1980) vs Floyd vs HashSet Cycle Detection (12 Seeds, Verdict: {'Confirmed' if verdict=='成立' else ('Conditionally Confirmed' if verdict=='有条件成立' else ('Partially Confirmed' if verdict=='部分成立' else 'Refuted'))})", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(base, "benchmark_plot.png"))
    plt.close(fig)
    print(f"P11 DONE | Verdict={verdict} | " + " | ".join(
        f"{k}: red={v['brent_vs_floyd_eval_reduction_pct']}% t={v['paired_t_floyd_minus_brent']}"
        for k, v in summary.items()
    ))


if __name__ == "__main__":
    run()
