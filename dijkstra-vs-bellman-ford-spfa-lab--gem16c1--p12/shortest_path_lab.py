#!/usr/bin/env python3
"""Exploratory R&D Lab (P12): Single-Source Shortest Path (SSSP) Edge-Relaxation Scaling —
Binary-Heap Dijkstra vs SPFA (Queue Bellman-Ford) vs Standard Bellman-Ford vs Dial's Bucket Queue.

Preregistered Hypotheses:
- H1 (Sparse Non-Negative Random Graphs, V=800, E≈3,200, integer weights [1..20], 12 seeds):
  Binary-Heap Dijkstra and Dial's Bucket Queue perform <= 1.1× E edge relaxations, whereas SPFA
  performs <= 2.5× E and Standard Bellman-Ford performs >= 10× more relaxations than Dijkstra.
- H2 (Adversarial Long-Chain / Grid-Shortcut Graph, V=800, non-negative weights):
  SPFA suffers severe re-queueing degradation (>= 3.0× more edge relaxations than Dijkstra),
  whereas Binary-Heap Dijkstra remains immune (<= 1.05× E relaxations).
"""
from __future__ import annotations

import argparse
import heapq
import json
from collections import deque
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def dijkstra_heap(n: int, adj: list[list[tuple[int, int]]], src: int = 0) -> tuple[list[int], int]:
    INF = 10**15
    dist = [INF] * n
    dist[src] = 0
    pq = [(0, src)]
    relax_checks = 0
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            relax_checks += 1
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist, relax_checks


def dial_bucket(n: int, adj: list[list[tuple[int, int]]], max_w: int, src: int = 0) -> tuple[list[int], int]:
    INF = 10**15
    dist = [INF] * n
    dist[src] = 0
    B = max_w + 1
    buckets: list[deque[int]] = [deque() for _ in range(B)]
    buckets[0].append(src)
    in_cnt = 1
    cur = 0
    relax_checks = 0
    while in_cnt > 0:
        while not buckets[cur % B]:
            cur += 1
        u = buckets[cur % B].popleft()
        in_cnt -= 1
        if cur > dist[u]:
            continue
        for v, w in adj[u]:
            relax_checks += 1
            nd = cur + w
            if nd < dist[v]:
                dist[v] = nd
                buckets[nd % B].append(v)
                in_cnt += 1
    return dist, relax_checks


def spfa(n: int, adj: list[list[tuple[int, int]]], src: int = 0) -> tuple[list[int], int]:
    INF = 10**15
    dist = [INF] * n
    dist[src] = 0
    inq = [False] * n
    q = deque([src])
    inq[src] = True
    relax_checks = 0
    while q:
        u = q.popleft()
        inq[u] = False
        du = dist[u]
        for v, w in adj[u]:
            relax_checks += 1
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                if not inq[v]:
                    q.append(v)
                    inq[v] = True
    return dist, relax_checks


def bellman_ford(n: int, edges: list[tuple[int, int, int]], src: int = 0) -> tuple[list[int], int]:
    INF = 10**15
    dist = [INF] * n
    dist[src] = 0
    relax_checks = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            relax_checks += 1
            du = dist[u]
            if du < INF and du + w < dist[v]:
                dist[v] = du + w
                changed = True
        if not changed:
            break
    return dist, relax_checks


def build_sparse_random(n: int, m_extra: int, max_w: int, rng: np.random.Generator) -> tuple[list[list[tuple[int, int]]], list[tuple[int, int, int]]]:
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    edges: list[tuple[int, int, int]] = []
    # Spanning chain for reachability
    for i in range(n - 1):
        w = int(rng.integers(1, max_w + 1))
        adj[i].append((i + 1, w))
        edges.append((i, i + 1, w))
    us = rng.integers(0, n, size=m_extra)
    vs = rng.integers(0, n, size=m_extra)
    ws = rng.integers(1, max_w + 1, size=m_extra)
    for u, v, w in zip(us.tolist(), vs.tolist(), ws.tolist()):
        if u != v:
            adj[u].append((v, w))
            edges.append((u, v, w))
    return adj, edges


def build_spfa_adversarial(n: int, rng: np.random.Generator) -> tuple[list[list[tuple[int, int]]], list[tuple[int, int, int]], int]:
    """Classic SPFA killer: heavy shortcuts from 0 to later nodes + light sequential spine forcing repeated re-relaxation."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    edges: list[tuple[int, int, int]] = []
    max_w = 200
    # Light spine 0 -> 1 -> 2 -> ... -> n-1 (weight 1)
    for i in range(n - 1):
        adj[i].append((i + 1, 1))
        edges.append((i, i + 1, 1))
    # Heavy deceptive chords u -> v (v > u + 5) with decreasing weights so SPFA pushes suboptimal paths first
    for i in range(0, n - 40, 2):
        for jump in (10, 25, 40):
            v = min(n - 1, i + jump)
            w = int(jump * 2 + rng.integers(1, 20))
            max_w = max(max_w, w)
            adj[i].append((v, w))
            edges.append((i, v, w))
    return adj, edges, max_w


def run_experiment(n_seeds: int = 12) -> dict:
    V = 800
    algos = ["Dijkstra_Heap", "Dial_Bucket", "SPFA", "Bellman_Ford"]
    regimes = ["sparse_random", "spfa_adversarial"]
    ratios = {r: {a: [] for a in algos} for r in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(161200 + seed)
        # 1. Sparse random
        adj1, ed1 = build_sparse_random(V, 2400, 20, rng)
        # 2. SPFA adversarial
        adj2, ed2, mw2 = build_spfa_adversarial(V, rng)

        for rname, adj, edges, mw in [("sparse_random", adj1, ed1, 20), ("spfa_adversarial", adj2, ed2, mw2)]:
            E = len(edges)
            d_dij, c_dij = dijkstra_heap(V, adj, 0)
            d_dia, c_dia = dial_bucket(V, adj, mw, 0)
            d_spf, c_spf = spfa(V, adj, 0)
            d_bf, c_bf = bellman_ford(V, edges, 0)
            assert d_dij == d_dia == d_spf == d_bf, f"SSSP distance mismatch in {rname}!"
            ratios[rname]["Dijkstra_Heap"].append(c_dij / E)
            ratios[rname]["Dial_Bucket"].append(c_dia / E)
            ratios[rname]["SPFA"].append(c_spf / E)
            ratios[rname]["Bellman_Ford"].append(c_bf / E)

    summary: dict = {"config": {"n_seeds": n_seeds, "V": V}, "regimes": {}}
    for rname in regimes:
        summary["regimes"][rname] = {
            a: {
                "mean_relax_per_E": round(float(np.mean(ratios[rname][a])), 3),
                "std_relax_per_E": round(float(np.std(ratios[rname][a], ddof=1)), 3),
            }
            for a in algos
        }

    s1 = summary["regimes"]["sparse_random"]
    s2 = summary["regimes"]["spfa_adversarial"]
    summary["derived"] = {
        "h1_sparse_dijkstra_per_E": s1["Dijkstra_Heap"]["mean_relax_per_E"],
        "h1_sparse_dial_per_E": s1["Dial_Bucket"]["mean_relax_per_E"],
        "h1_sparse_spfa_per_E": s1["SPFA"]["mean_relax_per_E"],
        "h1_sparse_bf_vs_dijkstra_x": round(s1["Bellman_Ford"]["mean_relax_per_E"] / s1["Dijkstra_Heap"]["mean_relax_per_E"], 2),
        "h2_adv_spfa_vs_dijkstra_x": round(s2["SPFA"]["mean_relax_per_E"] / s2["Dijkstra_Heap"]["mean_relax_per_E"], 2),
        "h2_adv_dijkstra_per_E": s2["Dijkstra_Heap"]["mean_relax_per_E"],
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    algos = [
        ("Dijkstra_Heap", "#2563eb", "Dijkstra\n(Heap)"),
        ("Dial_Bucket", "#16a34a", "Dial's\nBucket"),
        ("SPFA", "#f59e0b", "SPFA"),
        ("Bellman_Ford", "#dc2626", "Bellman-\nFord"),
    ]
    for ax, rname, title in [
        (ax1, "sparse_random", "Sparse Random Graph (V=800, E≈3,200)"),
        (ax2, "spfa_adversarial", "SPFA Adversarial Chords + Light Spine (V=800)"),
    ]:
        ys = [summary["regimes"][rname][a]["mean_relax_per_E"] for a, _, _ in algos]
        es = [summary["regimes"][rname][a]["std_relax_per_E"] for a, _, _ in algos]
        bars = ax.bar([l for _, _, l in algos], ys, yerr=es, capsize=3, color=[c for _, c, _ in algos])
        mx = max(y + e for y, e in zip(ys, es))
        for b, y, e in zip(bars, ys, es):
            ax.text(b.get_x() + b.get_width() / 2, y + e + mx * 0.03, f"{y:.2f}×E", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
        ax.set_ylim(0, mx * 1.25)
        ax.set_ylabel("Edge Relaxation Checks (× |E|)")
        ax.set_title(title, fontsize=10.2, fontweight="bold")
        ax.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Single-Source Shortest Path Edge Relaxations: Dijkstra vs Dial vs SPFA vs Bellman-Ford (12 Seeds)", fontsize=10.3, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(1)
    adj, edges = build_sparse_random(40, 120, 10, rng)
    d1, _ = dijkstra_heap(40, adj, 0)
    d2, _ = dial_bucket(40, adj, 10, 0)
    d3, _ = spfa(40, adj, 0)
    d4, _ = bellman_ford(40, edges, 0)
    assert d1 == d2 == d3 == d4
    adj_a, edges_a, _ = build_spfa_adversarial(120, rng)
    a1, _ = dijkstra_heap(120, adj_a)
    a2, _ = dial_bucket(120, adj_a, 2000)
    a3, _ = spfa(120, adj_a)
    a4, _ = bellman_ford(120, edges_a)
    assert a1 == a2 == a3 == a4, "Shortest-path distance mismatch on adversarial graph!"
    print("shortest_path_lab self-test: PASS (all 4 SSSP algorithms match on sparse & adversarial graphs)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=12)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    here = Path(__file__).resolve().parent
    res = run_experiment(args.seeds)
    (here / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    save_plot(res, here / "benchmark_plot.png")
    print(json.dumps(res["derived"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
