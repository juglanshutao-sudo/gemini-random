#!/usr/bin/env python3
"""Exploratory R&D Lab (P15): Minimum Spanning Tree Algorithms —
Kruskal (Union-Find) vs Prim (Binary Heap) vs Prim (Dense O(V²) Array) vs Borůvka (Parallel Rounds).

Preregistered Hypotheses:
- H1 (Sparse Connected Graph V=400, E≈1,200, 12 seeds):
  Prim_Heap and Kruskal both execute <= 25% of Prim_Dense's edge/key operations,
  and Borůvka converges in <= 9 parallel rounds (<= ceil(log2(400))).
- H2 (Dense Graph V=400, 50% density E≈40,000, 12 seeds):
  Prim_Dense beats Kruskal on wall-clock runtime by >= 2.0× because Kruskal must sort all O(V²) edges.
"""
from __future__ import annotations

import argparse
import heapq
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def kruskal_exact_sort_cmps(edges: list[tuple[int, int, int]]) -> int:
    cnt = [0]
    class _W:
        __slots__ = ("w",)
        def __init__(self, w): self.w = w
        def __lt__(self, other):
            cnt[0] += 1
            return self.w < other.w
    sorted(edges, key=lambda x: _W(x[2]))
    return cnt[0]


def kruskal_mst(n: int, edges: list[tuple[int, int, int]]) -> tuple[int, int]:
    se = sorted(edges, key=lambda x: x[2])
    ops = 0
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        nonlocal ops
        while parent[x] != x:
            ops += 1
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0
    picked = 0
    for u, v, w in se:
        ops += 1
        ru, rv = find(u), find(v)
        if ru != rv:
            if rank[ru] < rank[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            if rank[ru] == rank[rv]:
                rank[ru] += 1
            total += w
            picked += 1
            if picked == n - 1:
                break
    return total, ops


def prim_heap_mst(n: int, adj: list[list[tuple[int, int]]]) -> tuple[int, int]:
    in_mst = [False] * n
    pq: list[tuple[int, int]] = [(0, 0)]
    total = 0
    ops = 0
    while pq:
        w, u = heapq.heappop(pq)
        ops += 1
        if in_mst[u]:
            continue
        in_mst[u] = True
        total += w
        for v, ew in adj[u]:
            ops += 1
            if not in_mst[v]:
                heapq.heappush(pq, (ew, v))
    return total, ops


def prim_dense_mst(n: int, mat: np.ndarray) -> tuple[int, int]:
    INF = 10**9
    key = [INF] * n
    in_mst = [False] * n
    key[0] = 0
    total = 0
    ops = 0
    for _ in range(n):
        u = -1
        best = INF + 1
        for i in range(n):
            ops += 1
            if not in_mst[i] and key[i] < best:
                best = key[i]
                u = i
        in_mst[u] = True
        total += best
        row = mat[u]
        for v in range(n):
            ops += 1
            w = int(row[v])
            if not in_mst[v] and w < key[v]:
                key[v] = w
    return total, ops


def boruvka_mst(n: int, edges: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    total = 0
    ops = 0
    rounds = 0
    while comps > 1:
        rounds += 1
        cheapest: list[tuple[int, int, int] | None] = [None] * n
        for u, v, w in edges:
            ops += 1
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            c1 = cheapest[ru]
            if c1 is None or w < c1[2]:
                cheapest[ru] = (u, v, w)
            c2 = cheapest[rv]
            if c2 is None or w < c2[2]:
                cheapest[rv] = (u, v, w)
        for edge in cheapest:
            if edge is None:
                continue
            u, v, w = edge
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[rv] = ru
                total += w
                comps -= 1
    return total, ops, rounds


def build_graph(n: int, extra_edges: int, rng: np.random.Generator) -> tuple[list[tuple[int, int, int]], list[list[tuple[int, int]]], np.ndarray]:
    INF = 10**9
    mat = np.full((n, n), INF, dtype=np.int32)
    edges_map: dict[tuple[int, int], int] = {}
    # Spanning tree backbone to guarantee connectivity
    for i in range(1, n):
        p = int(rng.integers(0, i))
        w = int(rng.integers(1, 10000))
        u, v = (p, i) if p < i else (i, p)
        edges_map[(u, v)] = w
        mat[u, v] = mat[v, u] = w
    # Extra random edges
    us = rng.integers(0, n, size=extra_edges * 2)
    vs = rng.integers(0, n, size=extra_edges * 2)
    ws = rng.integers(1, 10000, size=extra_edges * 2)
    for u, v, w in zip(us.tolist(), vs.tolist(), ws.tolist()):
        if u == v:
            continue
        a, b = (u, v) if u < v else (v, u)
        if (a, b) not in edges_map:
            edges_map[(a, b)] = w
            mat[a, b] = mat[b, a] = w
            if len(edges_map) >= (n - 1) + extra_edges:
                break
    edges = [(u, v, w) for (u, v), w in edges_map.items()]
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    return edges, adj, mat


def run_experiment(n_seeds: int = 12) -> dict:
    n = 400
    methods = ["Kruskal", "Prim_Heap", "Prim_Dense", "Boruvka"]
    regimes = [("sparse_random", 800), ("dense_50pct", 39500)]
    ops_rec = {r: {m: [] for m in methods} for r, _ in regimes}
    ms_rec = {r: {m: [] for m in methods} for r, _ in regimes}
    boruvka_rounds = {r: [] for r, _ in regimes}

    for seed in range(n_seeds):
        rng = np.random.default_rng(171500 + seed)
        for rname, extra in regimes:
            edges, adj, mat = build_graph(n, extra, rng)

            t0 = time.perf_counter()
            w_k, o_k = kruskal_mst(n, edges)
            ms_rec[rname]["Kruskal"].append((time.perf_counter() - t0) * 1000.0)
            ops_rec[rname]["Kruskal"].append(o_k)

            t0 = time.perf_counter()
            w_ph, o_ph = prim_heap_mst(n, adj)
            ms_rec[rname]["Prim_Heap"].append((time.perf_counter() - t0) * 1000.0)
            ops_rec[rname]["Prim_Heap"].append(o_ph)

            t0 = time.perf_counter()
            w_pd, o_pd = prim_dense_mst(n, mat)
            ms_rec[rname]["Prim_Dense"].append((time.perf_counter() - t0) * 1000.0)
            ops_rec[rname]["Prim_Dense"].append(o_pd)

            t0 = time.perf_counter()
            w_b, o_b, rds = boruvka_mst(n, edges)
            ms_rec[rname]["Boruvka"].append((time.perf_counter() - t0) * 1000.0)
            ops_rec[rname]["Boruvka"].append(o_b)
            boruvka_rounds[rname].append(rds)

            assert w_k == w_ph == w_pd == w_b, f"MST weight mismatch in {rname}: {w_k}, {w_ph}, {w_pd}, {w_b}"

    summary: dict = {"config": {"n_seeds": n_seeds, "V": n}, "regimes": {}}
    for rname, _ in regimes:
        summary["regimes"][rname] = {
            "boruvka_mean_rounds": round(float(np.mean(boruvka_rounds[rname])), 2),
            "algorithms": {
                m: {
                    "mean_ops": round(float(np.mean(ops_rec[rname][m])), 1),
                    "mean_ms": round(float(np.mean(ms_rec[rname][m])), 3),
                }
                for m in methods
            },
        }
    sp = summary["regimes"]["sparse_random"]["algorithms"]
    dn = summary["regimes"]["dense_50pct"]["algorithms"]
    summary["derived"] = {
        "h1_sparse_prim_heap_vs_dense_ops_pct": round((sp["Prim_Heap"]["mean_ops"] / sp["Prim_Dense"]["mean_ops"]) * 100.0, 2),
        "h1_sparse_kruskal_vs_dense_ops_pct": round((sp["Kruskal"]["mean_ops"] / sp["Prim_Dense"]["mean_ops"]) * 100.0, 2),
        "h1_sparse_boruvka_mean_rounds": summary["regimes"]["sparse_random"]["boruvka_mean_rounds"],
        "h2_dense_kruskal_vs_prim_dense_ms_x": round(dn["Kruskal"]["mean_ms"] / max(1e-6, dn["Prim_Dense"]["mean_ms"]), 2),
    }
    return summary


def save_plot(summary: dict, out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=140)
    methods = [("Prim_Heap", "#16a34a", "Prim\n(Heap)"), ("Kruskal", "#2563eb", "Kruskal\n(DSU)"), ("Boruvka", "#f59e0b", "Borůvka\n(Rounds)"), ("Prim_Dense", "#dc2626", "Prim\n(Dense V²)")]
    y1 = [summary["regimes"]["sparse_random"]["algorithms"][m]["mean_ms"] for m, _, _ in methods]
    b1 = ax1.bar([l for _, _, l in methods], y1, color=[c for _, c, _ in methods])
    for b, v in zip(b1, y1):
        ax1.text(b.get_x() + b.get_width() / 2, v + max(y1) * 0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax1.set_ylim(0, max(y1) * 1.2)
    ax1.set_ylabel("Mean Runtime (ms)")
    ax1.set_title("Sparse Graph (V = 400, E ≈ 1,200)", fontsize=10.2, fontweight="bold")
    ax1.grid(True, axis="y", alpha=0.25)

    y2 = [summary["regimes"]["dense_50pct"]["algorithms"][m]["mean_ms"] for m, _, _ in methods]
    b2 = ax2.bar([l for _, _, l in methods], y2, color=[c for _, c, _ in methods])
    for b, v in zip(b2, y2):
        ax2.text(b.get_x() + b.get_width() / 2, v + max(y2) * 0.02, f"{v:.2f} ms", ha="center", va="bottom", fontsize=8.2, fontweight="bold")
    ax2.set_ylim(0, max(y2) * 1.2)
    ax2.set_ylabel("Mean Runtime (ms)")
    ax2.set_title("Dense Graph (V = 400, E ≈ 40,000)", fontsize=10.2, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.25)

    fig.suptitle("Minimum Spanning Tree Benchmark: Kruskal vs Prim (Heap/Dense) vs Borůvka (12 Seeds)", fontsize=10.3, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)


def self_test() -> int:
    rng = np.random.default_rng(17)
    edges, adj, mat = build_graph(60, 200, rng)
    w1, _ = kruskal_mst(60, edges)
    w2, _ = prim_heap_mst(60, adj)
    w3, _ = prim_dense_mst(60, mat)
    w4, _, rds = boruvka_mst(60, edges)
    assert w1 == w2 == w3 == w4
    print(f"mst_lab self-test: PASS (all 4 MST algorithms yield identical total weight {w1}, Boruvka rounds={rds})")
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
