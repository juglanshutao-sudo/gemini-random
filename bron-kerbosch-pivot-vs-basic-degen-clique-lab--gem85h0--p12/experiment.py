#!/usr/bin/env python3
"""Exploratory R&D (P12): Bron-Kerbosch (Tomita Pivot + Degeneracy) vs Basic BK & Naive."""
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(12))
T_CRIT_11 = 2.201
VERDICT_EN = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

def paired_ttest(a, b):
    diffs = [x - y for x, y in zip(a, b)]
    n = len(diffs)
    mean_d = sum(diffs) / n
    sd = math.sqrt(sum((d - mean_d) ** 2 for d in diffs) / (n - 1)) if n > 1 else 0.0
    if sd < 1e-12:
        return {"mean_diff": mean_d, "sd": 0.0, "t": None, "sig": abs(mean_d) > 1e-12, "note": "deterministic"}
    t_val = mean_d / (sd / math.sqrt(n))
    return {"mean_diff": mean_d, "sd": sd, "t": t_val, "sig": abs(t_val) > T_CRIT_11, "note": "paired_t_df11"}

def gen_er_graph(n, p, rng):
    adj = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                adj[i].add(j)
                adj[j].add(i)
    return adj

def gen_ba_graph(n, m, rng):
    adj = [set() for _ in range(n)]
    for i in range(m + 1):
        for j in range(i + 1, m + 1):
            adj[i].add(j); adj[j].add(i)
    deg_list = []
    for i in range(m + 1):
        deg_list.extend([i] * len(adj[i]))
    for u in range(m + 1, n):
        targets = set()
        while len(targets) < m:
            targets.add(rng.choice(deg_list))
        for v in targets:
            adj[u].add(v); adj[v].add(u)
            deg_list.append(u); deg_list.append(v)
    return adj

def bk_basic(adj):
    cliques = set()
    calls = 0
    def rec(R, P, X):
        nonlocal calls
        calls += 1
        if not P and not X:
            cliques.add(frozenset(R))
            return
        for v in list(P):
            rec(R | {v}, P & adj[v], X & adj[v])
            P.remove(v)
            X.add(v)
    t0 = time.perf_counter()
    rec(set(), set(range(len(adj))), set())
    return cliques, calls, (time.perf_counter() - t0) * 1000.0

def bk_pivot(adj):
    cliques = set()
    calls = 0
    def rec(R, P, X):
        nonlocal calls
        calls += 1
        if not P and not X:
            cliques.add(frozenset(R))
            return
        union = P | X
        u = max(union, key=lambda w: len(P & adj[w]))
        for v in list(P - adj[u]):
            rec(R | {v}, P & adj[v], X & adj[v])
            P.remove(v)
            X.add(v)
    t0 = time.perf_counter()
    rec(set(), set(range(len(adj))), set())
    return cliques, calls, (time.perf_counter() - t0) * 1000.0

def degeneracy_order(adj):
    n = len(adj)
    deg = [len(adj[i]) for i in range(n)]
    rem = set(range(n))
    order = []
    while rem:
        v = min(rem, key=lambda x: deg[x])
        rem.remove(v)
        order.append(v)
        for nb in adj[v]:
            if nb in rem:
                deg[nb] -= 1
    return order

def bk_pivot_degen(adj):
    cliques = set()
    calls = 0
    def rec(R, P, X):
        nonlocal calls
        calls += 1
        if not P and not X:
            cliques.add(frozenset(R))
            return
        union = P | X
        u = max(union, key=lambda w: len(P & adj[w]))
        for v in list(P - adj[u]):
            rec(R | {v}, P & adj[v], X & adj[v])
            P.remove(v)
            X.add(v)
    t0 = time.perf_counter()
    order = degeneracy_order(adj)
    pos = {v: i for i, v in enumerate(order)}
    for v in order:
        p_set = {w for w in adj[v] if pos[w] > pos[v]}
        x_set = {w for w in adj[v] if pos[w] < pos[v]}
        rec({v}, p_set, x_set)
    return cliques, calls, (time.perf_counter() - t0) * 1000.0

def naive_backtrack(adj):
    cliques = set()
    calls = 0
    n = len(adj)
    def rec(idx, cur):
        nonlocal calls
        calls += 1
        extended = False
        for v in range(idx, n):
            if all(u in adj[v] for u in cur):
                extended = True
                rec(v + 1, cur + [v])
        if not extended and cur:
            # Verify maximality against earlier vertices
            s = set(cur)
            if not any(all(u in adj[w] for u in s) for w in range(n) if w not in s):
                cliques.add(frozenset(s))
    t0 = time.perf_counter()
    rec(0, [])
    return cliques, calls, (time.perf_counter() - t0) * 1000.0

def main():
    regimes = {
        "ER_n55_p0.22": lambda rng: gen_er_graph(55, 0.22, rng),
        "BA_n65_m4": lambda rng: gen_ba_graph(65, 4, rng),
    }
    summary = {}
    for rname, gen in regimes.items():
        calls = {m: [] for m in ("BK-Pivot-Degen", "BK-Pivot", "BK-Basic", "Naive-Backtrack")}
        times = {m: [] for m in calls}
        for seed in SEEDS:
            adj = gen(random.Random(5000 + seed))
            c1, k1, t1 = bk_pivot_degen(adj)
            c2, k2, t2 = bk_pivot(adj)
            c3, k3, t3 = bk_basic(adj)
            c4, k4, t4 = naive_backtrack(adj)
            assert c1 == c2 == c3 == c4, f"Clique parity mismatch in {rname} seed {seed}"
            for name, k, t in [("BK-Pivot-Degen", k1, t1), ("BK-Pivot", k2, t2), ("BK-Basic", k3, t3), ("Naive-Backtrack", k4, t4)]:
                calls[name].append(k)
                times[name].append(t)
        summary[rname] = {
            "calls_mean": {m: statistics.mean(v) for m, v in calls.items()},
            "calls_sd": {m: statistics.stdev(v) for m, v in calls.items()},
            "time_ms_mean": {m: statistics.mean(v) for m, v in times.items()},
            "time_ms_sd": {m: statistics.stdev(v) for m, v in times.items()},
            "call_reduction_vs_basic_pct": (1.0 - statistics.mean(calls["BK-Pivot-Degen"]) / statistics.mean(calls["BK-Basic"])) * 100.0,
            "ttest_calls_degen_vs_basic": paired_ttest(calls["BK-Pivot-Degen"], calls["BK-Basic"]),
            "ttest_time_degen_vs_basic": paired_ttest(times["BK-Pivot-Degen"], times["BK-Basic"]),
            "ttest_time_degen_vs_pivot": paired_ttest(times["BK-Pivot-Degen"], times["BK-Pivot"]),
        }

    cond_calls = all(summary[r]["call_reduction_vs_basic_pct"] >= 50.0 and summary[r]["ttest_calls_degen_vs_basic"]["sig"] for r in regimes)
    cond_time = all(summary[r]["time_ms_mean"]["BK-Pivot-Degen"] < summary[r]["time_ms_mean"]["BK-Basic"] and summary[r]["ttest_time_degen_vs_basic"]["sig"] for r in regimes)
    verdict = "成立" if (cond_calls and cond_time) else ("部分成立" if cond_calls else "已否证")

    out = {"project": "P12", "seeds": len(SEEDS), "verdict": verdict, "parity": "100% exact match across all 4 algorithms", "regimes": summary}
    Path("results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    methods = ["BK-Pivot-Degen", "BK-Pivot", "BK-Basic", "Naive-Backtrack"]
    colors = ["#2563eb", "#0891b2", "#d97706", "#dc2626"]
    x = range(len(methods))
    for ax, rname, title in zip(axes, list(regimes.keys()), ["Erdos-Renyi G(55, 0.22)", "Barabasi-Albert BA(65, m=4)"]):
        means = [summary[rname]["calls_mean"][m] for m in methods]
        sds = [summary[rname]["calls_sd"][m] for m in methods]
        bars = ax.bar(x, means, yerr=sds, capsize=4, color=colors, alpha=0.88, width=0.58)
        ax.set_xticks(list(x))
        ax.set_xticklabels(["BK-Pivot\n+Degen", "BK-Pivot", "BK-Basic", "Naive\nBacktrack"], fontsize=8.8)
        ax.set_ylabel("Recursive Calls (Lower is Better)")
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ymax = max(m + s for m, s in zip(means, sds)) * 1.24 + 10
        ax.set_ylim(0, ymax)
        for b, m, s in zip(bars, means, sds):
            ax.text(b.get_x() + b.get_width() / 2, m + s + ymax * 0.02, f"{m:.0f}", ha="center", va="bottom", fontsize=8.5)
    fig.suptitle(f"P12: Maximal Clique Enumeration Recursive Calls (12 Seeds, 100% Parity) | Verdict: {VERDICT_EN[verdict]}", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    fig.savefig("benchmark_plot.png")
    plt.close(fig)
    print(f"P12 DONE verdict={verdict} ER_red={summary['ER_n55_p0.22']['call_reduction_vs_basic_pct']:.1f}% BA_red={summary['BA_n65_m4']['call_reduction_vs_basic_pct']:.1f}%")

if __name__ == "__main__":
    main()
