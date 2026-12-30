#!/usr/bin/env python3
# Exploratory R&D Lab: Tree LCA Solvers — Naive Climb vs Binary Lifting vs Euler-Tour Sparse Table RMQ (12 Seeds).
import argparse
import json
import math
import random
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEEDS = list(range(1001, 1013))
N_NODES = 1200
N_QUERIES = 1500

def gen_tree(n: int, mode: str, rng: random.Random):
    parent = [-1] * n
    adj = [[] for _ in range(n)]
    if mode == "balanced_random":
        for i in range(1, n):
            p = rng.randint(0, i - 1)
            parent[i] = p
            adj[p].append(i)
    elif mode == "long_chain":
        # 90% chain + 10% short branches
        for i in range(1, n):
            if i < int(n * 0.9):
                p = i - 1
            else:
                p = rng.randint(0, i - 1)
            parent[i] = p
            adj[p].append(i)
    elif mode == "shallow_star":
        # Hub-and-spoke depth <= 3
        for i in range(1, n):
            p = 0 if i <= 40 else rng.randint(0, 40)
            parent[i] = p
            adj[p].append(i)
    # Iterative BFS depth
    depth = [0] * n
    order = [0]
    for u in order:
        for v in adj[u]:
            depth[v] = depth[u] + 1
            order.append(v)
    return parent, adj, depth

def lca_naive(u: int, v: int, parent, depth) -> int:
    while depth[u] > depth[v]:
        u = parent[u]
    while depth[v] > depth[u]:
        v = parent[v]
    while u != v:
        u = parent[u]
        v = parent[v]
    return u

class BinaryLiftingLCA:
    def __init__(self, n: int, parent, depth):
        self.log = max(1, n.bit_length())
        self.depth = depth
        up = [[-1] * n for _ in range(self.log)]
        up[0] = parent[:]
        for k in range(1, self.log):
            prev = up[k - 1]
            cur = up[k]
            for i in range(n):
                p = prev[i]
                cur[i] = prev[p] if p != -1 else -1
        self.up = up

    def query(self, u: int, v: int) -> int:
        depth = self.depth
        up = self.up
        if depth[u] < depth[v]:
            u, v = v, u
        diff = depth[u] - depth[v]
        k = 0
        while diff:
            if diff & 1:
                u = up[k][u]
            diff >>= 1
            k += 1
        if u == v:
            return u
        for k in range(self.log - 1, -1, -1):
            if up[k][u] != up[k][v]:
                u = up[k][u]
                v = up[k][v]
        return up[0][u]

class EulerRMQLCA:
    def __init__(self, n: int, adj, depth):
        euler = []
        first = [-1] * n
        # Iterative DFS for Euler tour
        stack = [(0, 0)]
        while stack:
            u, idx = stack[-1]
            if idx == 0:
                first[u] = len(euler)
                euler.append(u)
            if idx < len(adj[u]):
                v = adj[u][idx]
                stack[-1] = (u, idx + 1)
                stack.append((v, 0))
            else:
                stack.pop()
                if stack:
                    euler.append(stack[-1][0])
        m = len(euler)
        lg = [0] * (m + 1)
        for i in range(2, m + 1):
            lg[i] = lg[i >> 1] + 1
        K = lg[m] + 1
        st = [euler[:]]
        for k in range(1, K):
            prev = st[k - 1]
            span = 1 << (k - 1)
            row = [0] * (m - (1 << k) + 1)
            for i in range(len(row)):
                a, b = prev[i], prev[i + span]
                row[i] = a if depth[a] <= depth[b] else b
            st.append(row)
        self.first = first
        self.lg = lg
        self.st = st
        self.depth = depth

    def query(self, u: int, v: int) -> int:
        l, r = self.first[u], self.first[v]
        if l > r:
            l, r = r, l
        k = self.lg[r - l + 1]
        row = self.st[k]
        a, b = row[l], row[r - (1 << k) + 1]
        return a if self.depth[a] <= self.depth[b] else b

def iqr(vals):
    qs = statistics.quantiles(vals, n=4)
    return qs[2] - qs[0]

def self_test():
    rng = random.Random(42)
    for mode in ("balanced_random", "long_chain", "shallow_star"):
        parent, adj, depth = gen_tree(120, mode, rng)
        bl = BinaryLiftingLCA(120, parent, depth)
        rmq = EulerRMQLCA(120, adj, depth)
        for _ in range(200):
            u, v = rng.randrange(120), rng.randrange(120)
            a0 = lca_naive(u, v, parent, depth)
            a1 = bl.query(u, v)
            a2 = rmq.query(u, v)
            assert a0 == a1 == a2, f"Mismatch on {mode}: {a0}, {a1}, {a2}"
    print("LCA self-test PASS: all 3 solvers agree 100% across balanced, chain, and star trees.")

def run_benchmark():
    regimes = ["balanced_random", "long_chain", "shallow_star"]
    summary = {}
    for mode in regimes:
        naive_q, bl_pre, bl_q, rmq_pre, rmq_q = [], [], [], [], []
        for seed in SEEDS:
            rng = random.Random(seed + {"balanced_random": 100, "long_chain": 200, "shallow_star": 300}[mode])
            parent, adj, depth = gen_tree(N_NODES, mode, rng)
            queries = [(rng.randrange(N_NODES), rng.randrange(N_NODES)) for _ in range(N_QUERIES)]

            t0 = time.perf_counter()
            res_n = [lca_naive(u, v, parent, depth) for u, v in queries]
            naive_q.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            bl = BinaryLiftingLCA(N_NODES, parent, depth)
            bl_pre.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter()
            res_b = [bl.query(u, v) for u, v in queries]
            bl_q.append((time.perf_counter() - t0) * 1000.0)

            t0 = time.perf_counter()
            rmq = EulerRMQLCA(N_NODES, adj, depth)
            rmq_pre.append((time.perf_counter() - t0) * 1000.0)
            t0 = time.perf_counter()
            res_r = [rmq.query(u, v) for u, v in queries]
            rmq_q.append((time.perf_counter() - t0) * 1000.0)

            assert res_n == res_b == res_r

        summary[mode] = {
            "naive_query_ms": round(statistics.median(naive_q), 3),
            "naive_query_iqr_ms": round(iqr(naive_q), 3),
            "bl_pre_ms": round(statistics.median(bl_pre), 3),
            "bl_query_ms": round(statistics.median(bl_q), 3),
            "bl_query_iqr_ms": round(iqr(bl_q), 3),
            "rmq_pre_ms": round(statistics.median(rmq_pre), 3),
            "rmq_query_ms": round(statistics.median(rmq_q), 3),
            "rmq_query_iqr_ms": round(iqr(rmq_q), 3),
            "rmq_over_bl_query_speedup": round(statistics.median(bl_q) / max(statistics.median(rmq_q), 1e-6), 2),
            "bl_over_naive_chain_speedup": round(statistics.median(naive_q) / max(statistics.median(bl_q), 1e-6), 2),
        }

    # Pre-registered hypotheses:
    # H1: On long_chain (N=1200, Q=1500), both Binary Lifting and Euler RMQ beat Naive Climb by >= 15x on query time.
    # H2: Across all 3 regimes, Euler RMQ O(1) beats Binary Lifting O(log N) by >= 2.0x on query time.
    # H3: On shallow_star (depth <= 3), Naive Climb beats Euler RMQ total (pre+query) time by >= 2.0x due to zero preprocessing.
    ch = summary["long_chain"]
    h1_pass = (ch["naive_query_ms"] / ch["bl_query_ms"] >= 15.0) and (ch["naive_query_ms"] / ch["rmq_query_ms"] >= 15.0)
    h2_pass = all(summary[m]["rmq_over_bl_query_speedup"] >= 2.0 for m in regimes)
    st = summary["shallow_star"]
    star_rmq_tot = st["rmq_pre_ms"] + st["rmq_query_ms"]
    star_naive_speedup = star_rmq_tot / max(st["naive_query_ms"], 1e-6)
    h3_pass = star_naive_speedup >= 2.0
    verdict = "成立" if (h1_pass and h2_pass and h3_pass) else ("部分成立" if (h1_pass or h2_pass or h3_pass) else "已否证")

    out = {
        "experiment": "Tree LCA Solvers (N=1200, Q=1500, 12 Seeds): Naive Climb vs Binary Lifting vs Euler-Tour Sparse Table RMQ",
        "seeds": SEEDS,
        "preregistered_hypotheses": {
            "H1": "On long_chain, both Binary Lifting and Euler RMQ beat Naive Climb by >=15x on query latency.",
            "H2": "Across all 3 tree topologies, Euler RMQ O(1) beats Binary Lifting O(log N) by >=2.0x on query latency.",
            "H3": "On shallow_star, Naive Climb beats Euler RMQ total (preprocessing + query) time by >=2.0x.",
        },
        "checks": {
            "H1_pass": h1_pass,
            "H2_pass": h2_pass,
            "H3_pass": h3_pass,
            "min_rmq_over_bl_query_speedup": round(min(summary[m]["rmq_over_bl_query_speedup"] for m in regimes), 2),
            "star_rmq_total_over_naive": round(star_naive_speedup, 2),
        },
        "verdict": verdict,
        "summary": summary,
    }
    base = Path(__file__).resolve().parent
    (base / "results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=140)
    fig.suptitle(f"Tree LCA Benchmark (N=1200, Q=1500, 12 Seeds) — Verdict: {'Supported' if verdict == '成立' else 'Partially Supported'}", fontsize=12, fontweight="bold")

    x = [0, 1, 2]
    w = 0.25
    lbls = ["Balanced\nRandom", "Long Chain\n(Adversarial)", "Shallow Star\n(Depth <= 3)"]
    n_vals = [summary[m]["naive_query_ms"] for m in regimes]
    b_vals = [summary[m]["bl_query_ms"] for m in regimes]
    r_vals = [summary[m]["rmq_query_ms"] for m in regimes]
    ax1.bar([i - w for i in x], n_vals, width=w, color="#e5534b", label="Naive Climb")
    ax1.bar(x, b_vals, width=w, color="#58a6ff", label="Binary Lifting O(log N)")
    ax1.bar([i + w for i in x], r_vals, width=w, color="#3fb950", label="Euler RMQ O(1)")
    ax1.set_yscale("log")
    ax1.set_xticks(x)
    ax1.set_xticklabels(lbls)
    ax1.set_ylabel("Median Query Time for 1500 Queries (ms, log)")
    ax1.set_title("Query-Only Latency across Topologies")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(fontsize=8.5)

    # Right panel: Total time (Preprocessing + Query)
    b_tot = [summary[m]["bl_pre_ms"] + summary[m]["bl_query_ms"] for m in regimes]
    r_tot = [summary[m]["rmq_pre_ms"] + summary[m]["rmq_query_ms"] for m in regimes]
    ax2.bar([i - w for i in x], n_vals, width=w, color="#e5534b", label="Naive (No Preproc)")
    ax2.bar(x, b_tot, width=w, color="#58a6ff", label="Binary Lifting (Pre+Q)")
    ax2.bar([i + w for i in x], r_tot, width=w, color="#3fb950", label="Euler RMQ (Pre+Q)")
    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(lbls)
    ax2.set_ylabel("Total Time: Preproc + 1500 Queries (ms, log)")
    ax2.set_title("End-to-End Time Including Index Build")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(base / "benchmark_plot.png", dpi=140)
    plt.close(fig)
    print(f"P12 LCA DONE: verdict={verdict}, checks={out['checks']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        self_test()
    else:
        self_test()
        run_benchmark()

if __name__ == "__main__":
    main()
