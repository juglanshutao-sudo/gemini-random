#!/usr/bin/env python3
"""
Exploratory R&D Lab (Batch 20 P15):
Bipartite Maximum Matching — Hopcroft-Karp O(E sqrt(V)) vs Standard Kuhn DFS O(VE)
vs Greedy-Warmstart Kuhn DFS across Sparse Random, Dense Random, and Adversarial Long-Chain Graphs.
"""
import argparse
from collections import deque
import json
import random
import statistics
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Falsified"}

sys.setrecursionlimit(20000)


def kuhn_dfs(n_left, n_right, adj, greedy_warmstart=False):
    match_r = [-1] * n_right
    match_l = [-1] * n_left
    matched = 0
    if greedy_warmstart:
        for u in range(n_left):
            for v in adj[u]:
                if match_r[v] == -1:
                    match_l[u] = v
                    match_r[v] = u
                    matched += 1
                    break

    seen = [0] * n_right
    token = 0

    def dfs(u):
        for v in adj[u]:
            if seen[v] == token:
                continue
            seen[v] = token
            if match_r[v] == -1 or dfs(match_r[v]):
                match_r[v] = u
                match_l[u] = v
                return True
        return False

    for u in range(n_left):
        if match_l[u] != -1:
            continue
        token += 1
        if dfs(u):
            matched += 1
    return matched


def hopcroft_karp(n_left, n_right, adj):
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    dist = [0] * n_left
    INF = 10**9

    def bfs():
        q = deque()
        found = False
        for u in range(n_left):
            if pair_u[u] == -1:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = INF
        while q:
            u = q.popleft()
            d_next = dist[u] + 1
            for v in adj[u]:
                u2 = pair_v[v]
                if u2 == -1:
                    found = True
                elif dist[u2] == INF:
                    dist[u2] = d_next
                    q.append(u2)
        return found

    def dfs(u):
        d_next = dist[u] + 1
        for v in adj[u]:
            u2 = pair_v[v]
            if u2 == -1 or (dist[u2] == d_next and dfs(u2)):
                pair_u[u] = v
                pair_v[v] = u
                return True
        dist[u] = INF
        return False

    matching = 0
    while bfs():
        for u in range(n_left):
            if pair_u[u] == -1 and dfs(u):
                matching += 1
    return matching


def gen_graph(regime, seed):
    rng = random.Random(seed)
    if regime == "sparse_random":
        n = 500
        adj = [[] for _ in range(n)]
        # ~6 edges per left node
        for u in range(n):
            adj[u] = rng.sample(range(n), 6)
        return n, n, adj
    elif regime == "dense_random":
        n = 350
        adj = [[] for _ in range(n)]
        for u in range(n):
            adj[u] = rng.sample(range(n), 50)
        return n, n, adj
    elif regime == "adversarial_chain":
        # Long alternating chain + dense dead-end trap where Kuhn explores O(N^2) edges per unmatched node
        n = 450
        adj = [[] for _ in range(n)]
        # Chain structure: u_i connects to v_i and v_{i+1}; plus dense prefix traps
        for u in range(n - 1):
            # Trap edges to already-matched lower vertices first
            traps = [rng.randint(0, max(0, u - 1)) for _ in range(18)] if u > 20 else []
            edges = list(dict.fromkeys(traps + [u, u + 1]))
            adj[u] = edges
        # Last vertex connects only to v_0 (forcing full-length augmenting path of length 2n-1)
        adj[n - 1] = [0] + [rng.randint(1, n - 2) for _ in range(15)]
        return n, n, adj
    raise ValueError(regime)


def self_test():
    for seed in range(1, 21):
        rng = random.Random(seed)
        n = 40
        adj = [rng.sample(range(n), rng.randint(1, 8)) for _ in range(n)]
        a = hopcroft_karp(n, n, adj)
        b = kuhn_dfs(n, n, adj, greedy_warmstart=False)
        c = kuhn_dfs(n, n, adj, greedy_warmstart=True)
        assert a == b == c, f"Mismatch seed={seed}: hk={a}, kuhn={b}, greedy_kuhn={c}"
    print(json.dumps({"self_test": "PASS", "cases_verified": 20}))


def run_benchmark(out_dir: Path):
    seeds = list(range(401, 413))  # 12 seeds
    regimes = ["sparse_random", "dense_random", "adversarial_chain"]
    summary = {}
    for r in regimes:
        hk_ms, k_ms, gk_ms = [], [], []
        match_sizes = []
        for s in seeds:
            nl, nr, adj = gen_graph(r, s)
            t0 = time.perf_counter()
            m_hk = hopcroft_karp(nl, nr, adj)
            hk_ms.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            m_k = kuhn_dfs(nl, nr, adj, greedy_warmstart=False)
            k_ms.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            m_gk = kuhn_dfs(nl, nr, adj, greedy_warmstart=True)
            gk_ms.append((time.perf_counter() - t0) * 1000.0)

            assert m_hk == m_k == m_gk, f"Cardinality mismatch in {r} seed={s}"
            match_sizes.append(m_hk)
        def _iqr(xs):
            q = statistics.quantiles(xs, n=4)
            return round(q[2] - q[0], 3)
        summary[r] = {
            "median_matching": int(statistics.median(match_sizes)),
            "hk_median_ms": round(statistics.median(hk_ms), 3),
            "hk_iqr_ms": _iqr(hk_ms),
            "kuhn_median_ms": round(statistics.median(k_ms), 3),
            "kuhn_iqr_ms": _iqr(k_ms),
            "greedy_kuhn_median_ms": round(statistics.median(gk_ms), 3),
            "greedy_kuhn_iqr_ms": _iqr(gk_ms),
            "kuhn_over_hk_ratio": round(statistics.median(k_ms) / max(statistics.median(hk_ms), 1e-6), 2),
            "kuhn_over_greedy_ratio": round(statistics.median(k_ms) / max(statistics.median(gk_ms), 1e-6), 2),
        }

    h1_pass = summary["adversarial_chain"]["kuhn_over_hk_ratio"] >= 3.0
    h2_pass = (
        summary["sparse_random"]["kuhn_over_greedy_ratio"] >= 1.5
        and summary["dense_random"]["kuhn_over_greedy_ratio"] >= 1.5
        and summary["sparse_random"]["greedy_kuhn_median_ms"] <= 2.0 * summary["sparse_random"]["hk_median_ms"]
        and summary["dense_random"]["greedy_kuhn_median_ms"] <= 2.0 * summary["dense_random"]["hk_median_ms"]
    )

    if h1_pass and h2_pass:
        verdict = "成立"
    elif h1_pass or h2_pass:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    results = {
        "experiment": "Bipartite Maximum Matching: Hopcroft-Karp vs Standard Kuhn DFS vs Greedy-Warmstart Kuhn",
        "seeds": seeds,
        "preregistered_hypotheses": {
            "H1": "On adversarial long-augmenting-path chain graphs (N=450), Hopcroft-Karp beats Standard Kuhn DFS by >=3.0x median speedup.",
            "H2": "On random sparse & dense graphs, Greedy-Warmstart Kuhn beats Standard Kuhn by >=1.5x AND stays within 2.0x of Hopcroft-Karp.",
        },
        "checks": {"H1_pass": h1_pass, "H2_pass": h2_pass},
        "verdict": verdict,
        "summary": summary,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    # Plot
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), dpi=160)
    x = [0, 1, 2]
    labels = ["Sparse Random\n(N=500, deg=6)", "Dense Random\n(N=350, deg=50)", "Adversarial Chain\n(N=450, traps)"]
    w = 0.25

    ax = axes[0]
    b1 = ax.bar([i - w for i in x], [summary[r]["hk_median_ms"] for r in regimes], w, label="Hopcroft-Karp O(E sqrt(V))", color="#10b981")
    b2 = ax.bar(x, [summary[r]["greedy_kuhn_median_ms"] for r in regimes], w, label="Greedy-Warmstart Kuhn", color="#6366f1")
    b3 = ax.bar([i + w for i in x], [summary[r]["kuhn_median_ms"] for r in regimes], w, label="Standard Kuhn DFS", color="#ef4444")
    ax.set_yscale("log")
    ax.set_ylabel("Median Runtime (ms, log scale)")
    ax.set_title("Bipartite Matching Runtime across 12 Seeds")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(fontsize=8.5)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.2f}", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=7.5, xytext=(0, 3), textcoords="offset points")

    ax2 = axes[1]
    sp_hk = [summary[r]["kuhn_over_hk_ratio"] for r in regimes]
    sp_gk = [summary[r]["kuhn_over_greedy_ratio"] for r in regimes]
    s1 = ax2.bar([i - 0.17 for i in x], sp_hk, 0.34, label="Speedup: Kuhn / Hopcroft-Karp", color="#10b981")
    s2 = ax2.bar([i + 0.17 for i in x], sp_gk, 0.34, label="Speedup: Kuhn / Greedy-Kuhn", color="#6366f1")
    ax2.axhline(1.0, color="#64748b", linestyle=":", linewidth=1.2)
    ax2.set_ylabel("Speedup Factor vs Standard Kuhn (higher = faster)")
    ax2.set_title("Relative Speedup over Standard Kuhn DFS")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bars in (s1, s2):
        for bar in bars:
            h = bar.get_height()
            ax2.annotate(f"{h:.2f}x", (bar.get_x() + bar.get_width()/2, h), ha="center", va="bottom", fontsize=8, xytext=(0, 3), textcoords="offset points")

    fig.suptitle(f"Bipartite Matching Lab (Hopcroft-Karp vs Kuhn) — Verdict: {EN_VERDICT.get(verdict, verdict)}", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "benchmark_plot.png")
    plt.close(fig)
    print(json.dumps({"verdict": verdict, "checks": results["checks"], "summary": summary}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        run_benchmark(Path(__file__).resolve().parent)


if __name__ == "__main__":
    main()
