#!/usr/bin/env python3
"""P11: Prim Binary-Heap vs Kruskal DSU vs Boruvka MST Empirical Lab (Batch 77)."""
import heapq
import json
import math
import random
import time
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SEEDS = list(range(7701, 7713))
T_CRIT = 2.201  # df=11, two-tailed alpha=0.05
EN_VERDICT = {"成立": "Supported", "有条件成立": "Conditionally Supported", "部分成立": "Partially Supported", "已否证": "Refuted"}

def gen_graph(n, regime, seed):
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    edges = []
    seen = set()
    # Spanning backbone to guarantee connectivity
    perm = list(range(n))
    rng.shuffle(perm)
    for i in range(1, n):
        u = perm[i]
        v = perm[rng.randrange(0, i)]
        w = rng.uniform(1.0, 100.0)
        a, b = (u, v) if u < v else (v, u)
        seen.add((a, b))
        edges.append((w, a, b))
        adj[a].append((w, b))
        adj[b].append((w, a))
    if regime == "Sparse (E~3V)":
        target = 3 * n
        while len(edges) < target:
            u = rng.randrange(n)
            v = rng.randrange(n)
            if u == v: continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b) in seen: continue
            seen.add((a, b))
            w = rng.uniform(1.0, 100.0)
            edges.append((w, a, b))
            adj[a].append((w, b))
            adj[b].append((w, a))
    else:
        p = 0.15 if regime == "Medium (p=0.15)" else 0.50
        for u in range(n):
            for v in range(u + 1, n):
                if (u, v) not in seen and rng.random() < p:
                    w = rng.uniform(1.0, 100.0)
                    edges.append((w, u, v))
                    adj[u].append((w, v))
                    adj[v].append((w, u))
    return n, adj, edges

def prim_mst(n, adj):
    visited = [False] * n
    visited[0] = True
    pq = list(adj[0])
    heapq.heapify(pq)
    total = 0.0
    taken = 0
    while pq and taken < n - 1:
        w, v = heapq.heappop(pq)
        if visited[v]:
            continue
        visited[v] = True
        total += w
        taken += 1
        for nw, nv in adj[v]:
            if not visited[nv]:
                heapq.heappush(pq, (nw, nv))
    return total

def kruskal_mst(n, edges):
    parent = list(range(n))
    rank = [0] * n
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    total = 0.0
    taken = 0
    for w, u, v in sorted(edges):
        ru, rv = find(u), find(v)
        if ru != rv:
            if rank[ru] < rank[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            if rank[ru] == rank[rv]:
                rank[ru] += 1
            total += w
            taken += 1
            if taken == n - 1:
                break
    return total

def boruvka_mst(n, edges):
    parent = list(range(n))
    rank = [0] * n
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    comps = n
    total = 0.0
    while comps > 1:
        cheapest = [None] * n
        for w, u, v in edges:
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            if cheapest[ru] is None or w < cheapest[ru][0]:
                cheapest[ru] = (w, ru, rv)
            if cheapest[rv] is None or w < cheapest[rv][0]:
                cheapest[rv] = (w, ru, rv)
        for c in cheapest:
            if c is None:
                continue
            w, u, v = c
            ru, rv = find(u), find(v)
            if ru != rv:
                if rank[ru] < rank[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                if rank[ru] == rank[rv]:
                    rank[ru] += 1
                total += w
                comps -= 1
    return total

def paired_t(a, b):
    d = [x - y for x, y in zip(a, b)]
    m = sum(d) / len(d)
    var = sum((x - m) ** 2 for x in d) / (len(d) - 1)
    if var <= 1e-18:
        t = 0.0 if abs(m) <= 1e-18 else (1e9 if m > 0 else -1e9)
    else:
        t = m / math.sqrt(var / len(d))
    return m, t, abs(t) > T_CRIT

def main():
    regimes = ["Sparse (E~3V)", "Medium (p=0.15)", "Dense (p=0.50)"]
    n = 220
    summary = {}
    for reg in regimes:
        t_prim, t_krus, t_boru, edge_counts = [], [], [], []
        for s in SEEDS:
            _, adj, edges = gen_graph(n, reg, s)
            edge_counts.append(len(edges))
            t0 = time.perf_counter(); wp = prim_mst(n, adj); t1 = time.perf_counter()
            t2 = time.perf_counter(); wk = kruskal_mst(n, edges); t3 = time.perf_counter()
            t4 = time.perf_counter(); wb = boruvka_mst(n, edges); t5 = time.perf_counter()
            assert abs(wp - wk) < 1e-6 and abs(wp - wb) < 1e-6, (wp, wk, wb)
            t_prim.append((t1 - t0) * 1000.0)
            t_krus.append((t3 - t2) * 1000.0)
            t_boru.append((t5 - t4) * 1000.0)
        mp, mk, mb = np.mean(t_prim), np.mean(t_krus), np.mean(t_boru)
        d_pk, t_pk, sig_pk = paired_t(t_prim, t_krus)
        d_pb, t_pb, sig_pb = paired_t(t_prim, t_boru)
        summary[reg] = {
            "avg_edges": float(np.mean(edge_counts)),
            "prim_ms": float(mp), "prim_std": float(np.std(t_prim, ddof=1)),
            "kruskal_ms": float(mk), "kruskal_std": float(np.std(t_krus, ddof=1)),
            "boruvka_ms": float(mb), "boruvka_std": float(np.std(t_boru, ddof=1)),
            "prim_minus_kruskal_ms": float(d_pk), "t_prim_vs_kruskal": float(t_pk), "sig_pk": bool(sig_pk),
            "prim_minus_boruvka_ms": float(d_pb), "t_prim_vs_boruvka": float(t_pb), "sig_pb": bool(sig_pb),
        }

    # Determine honest verdict
    dense_win = summary["Dense (p=0.50)"]["prim_ms"] < summary["Dense (p=0.50)"]["kruskal_ms"] and summary["Dense (p=0.50)"]["sig_pk"]
    sparse_win = summary["Sparse (E~3V)"]["prim_ms"] < summary["Sparse (E~3V)"]["kruskal_ms"] and summary["Sparse (E~3V)"]["sig_pk"]
    if dense_win and not sparse_win:
        verdict = "有条件成立"
    elif dense_win and sparse_win:
        verdict = "成立"
    elif not dense_win and summary["Dense (p=0.50)"]["prim_ms"] < summary["Dense (p=0.50)"]["boruvka_ms"]:
        verdict = "部分成立"
    else:
        verdict = "已否证"

    out = {"project": "P11-prim-vs-kruskal-boruvka-mst", "vertices": n, "seeds": len(SEEDS), "verdict": verdict, "regimes": summary}
    Path("prim-vs-kruskal-boruvka-mst-lab--gem77z2--p11/results.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=150)
    x = np.arange(len(regimes))
    w = 0.26
    axes[0].bar(x - w, [summary[r]["prim_ms"] for r in regimes], w, yerr=[summary[r]["prim_std"] for r in regimes], label="Prim (Heap)", color="#2563eb", capsize=3)
    axes[0].bar(x,     [summary[r]["kruskal_ms"] for r in regimes], w, yerr=[summary[r]["kruskal_std"] for r in regimes], label="Kruskal (DSU)", color="#16a34a", capsize=3)
    axes[0].bar(x + w, [summary[r]["boruvka_ms"] for r in regimes], w, yerr=[summary[r]["boruvka_std"] for r in regimes], label="Boruvka", color="#ea580c", capsize=3)
    axes[0].set_xticks(x); axes[0].set_xticklabels(["Sparse\n(E~3V)", "Medium\n(p=0.15)", "Dense\n(p=0.50)"], fontsize=9)
    axes[0].set_ylabel("Runtime (ms)"); axes[0].set_title("MST Wall-Clock Runtime (V=220)")
    axes[0].legend(fontsize=8); axes[0].grid(axis="y", alpha=0.3)

    ratios_k = [summary[r]["kruskal_ms"] / summary[r]["prim_ms"] for r in regimes]
    ratios_b = [summary[r]["boruvka_ms"] / summary[r]["prim_ms"] for r in regimes]
    axes[1].plot(x, ratios_k, "o-", color="#16a34a", lw=2, label="Kruskal / Prim")
    axes[1].plot(x, ratios_b, "s-", color="#ea580c", lw=2, label="Boruvka / Prim")
    axes[1].axhline(1.0, color="#64748b", ls="--", lw=1)
    axes[1].set_xticks(x); axes[1].set_xticklabels(["Sparse", "Medium", "Dense"], fontsize=9)
    axes[1].set_ylabel("Runtime Ratio (>1 means Prim faster)")
    axes[1].set_title("Runtime Ratio (Other / Prim)")
    axes[1].legend(fontsize=8); axes[1].grid(alpha=0.3)

    tvals = [summary[r]["t_prim_vs_kruskal"] for r in regimes]
    colors = ["#2563eb" if t < -T_CRIT else ("#dc2626" if t > T_CRIT else "#64748b") for t in tvals]
    axes[2].bar(x, tvals, 0.5, color=colors)
    axes[2].axhline(-T_CRIT, color="#2563eb", ls="--", lw=1, label="-t_crit (-2.201)")
    axes[2].axhline(T_CRIT, color="#dc2626", ls="--", lw=1, label="+t_crit (+2.201)")
    axes[2].axhline(0, color="#334155", lw=0.8)
    axes[2].set_xticks(x); axes[2].set_xticklabels(["Sparse", "Medium", "Dense"], fontsize=9)
    axes[2].set_ylabel("Paired t-stat (Prim - Kruskal)")
    axes[2].set_title("Paired t-Test (df=11, alpha=0.05)")
    axes[2].legend(fontsize=7.5); axes[2].grid(axis="y", alpha=0.3)

    fig.suptitle(f"P11 MST Benchmark: Prim vs Kruskal vs Boruvka | Verdict: {EN_VERDICT[verdict]}", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig("prim-vs-kruskal-boruvka-mst-lab--gem77z2--p11/benchmark_plot.png")
    print(f"P11 DONE | verdict={verdict} | dense: P={summary['Dense (p=0.50)']['prim_ms']:.2f}ms K={summary['Dense (p=0.50)']['kruskal_ms']:.2f}ms B={summary['Dense (p=0.50)']['boruvka_ms']:.2f}ms")

if __name__ == "__main__":
    main()
