#!/usr/bin/env python3
"""
P16: Tarjan Linear-Time O(V+E) Bridges, Articulation Points & Biconnected Components Engine
Batch: 20270102-gem-100x6 (gem100x6)
"""
import argparse
import json
import random
import sys
import time
from collections import deque


def tarjan_analyze(n: int, edges: list) -> dict:
    """Iterative-safe Tarjan DFS on an undirected simple graph (0..n-1)."""
    adj = [[] for _ in range(n)]
    seen = set()
    for u, v in edges:
        if u == v:
            continue
        e = (u, v) if u < v else (v, u)
        if e in seen:
            continue
        seen.add(e)
        adj[u].append(v)
        adj[v].append(u)

    disc = [-1] * n
    low = [0] * n
    parent = [-1] * n
    timer = 0
    bridges = []
    articulations = set()
    edge_stack = []
    bccs = []

    for start in range(n):
        if disc[start] != -1:
            continue
        disc[start] = low[start] = timer
        timer += 1
        root_children = 0
        # Iterative DFS stack: (u, neighbor_idx)
        stack = [(start, 0)]
        while stack:
            u, idx = stack[-1]
            if idx < len(adj[u]):
                v = adj[u][idx]
                stack[-1] = (u, idx + 1)
                if disc[v] == -1:
                    parent[v] = u
                    if u == start:
                        root_children += 1
                    disc[v] = low[v] = timer
                    timer += 1
                    edge_stack.append((min(u, v), max(u, v)))
                    stack.append((v, 0))
                elif v != parent[u] and disc[v] < disc[u]:
                    low[u] = min(low[u], disc[v])
                    edge_stack.append((min(u, v), max(u, v)))
            else:
                stack.pop()
                p = parent[u]
                if p != -1:
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        bridges.append((min(p, u), max(p, u)))
                    if (p != start and low[u] >= disc[p]) or (p == start and root_children > 1):
                        if p != start:
                            articulations.add(p)
                    if low[u] >= disc[p]:
                        comp = []
                        target = (min(p, u), max(p, u))
                        while edge_stack:
                            e = edge_stack.pop()
                            comp.append(e)
                            if e == target:
                                break
                        bccs.append(sorted(comp))
        if root_children > 1:
            articulations.add(start)

    return {
        "n": n,
        "m": len(seen),
        "bridges": sorted(bridges),
        "articulation_points": sorted(articulations),
        "biconnected_components": sorted(bccs),
    }


def _count_components(n: int, adj: list, skip_v: int = -1, skip_e=None) -> int:
    vis = [False] * n
    if 0 <= skip_v < n:
        vis[skip_v] = True
    comps = 0
    for s in range(n):
        if vis[s]:
            continue
        comps += 1
        q = deque([s])
        vis[s] = True
        while q:
            u = q.popleft()
            for v in adj[u]:
                if vis[v]:
                    continue
                if skip_e is not None and (min(u, v), max(u, v)) == skip_e:
                    continue
                vis[v] = True
                q.append(v)
    return comps


def naive_oracle(n: int, edges: list) -> tuple:
    adj = [[] for _ in range(n)]
    uniq = sorted({(min(u, v), max(u, v)) for u, v in edges if u != v})
    for u, v in uniq:
        adj[u].append(v); adj[v].append(u)
    base = _count_components(n, adj)
    bridges = [e for e in uniq if _count_components(n, adj, skip_e=e) > base]
    arts = [v for v in range(n) if _count_components(n, adj, skip_v=v) > base]
    return bridges, arts


def self_test() -> int:
    rng = random.Random(10016)
    for trial in range(200):
        n = rng.randint(4, 24)
        p = rng.uniform(0.08, 0.35)
        edges = [(u, v) for u in range(n) for v in range(u + 1, n) if rng.random() < p]
        res = tarjan_analyze(n, edges)
        ob, oa = naive_oracle(n, edges)
        assert res["bridges"] == ob, f"Bridge mismatch on trial {trial}"
        assert res["articulation_points"] == oa, f"Articulation mismatch on trial {trial}"
        # Every edge must appear in exactly one biconnected component
        flat = sorted(e for c in res["biconnected_components"] for e in c)
        assert flat == sorted(set(edges)), f"BCC edge partition mismatch on trial {trial}"

    # Performance benchmark on 5,000-node random sparse graph
    n_big = 5000
    big_edges = [(i, i + 1) for i in range(n_big - 1)] + [(rng.randrange(n_big), rng.randrange(n_big)) for _ in range(4000)]
    t0 = time.perf_counter()
    big_res = tarjan_analyze(n_big, big_edges)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"TARJAN SELF-TEST PASS: oracle_graphs=200, big_n={n_big}, big_bridges={len(big_res['bridges'])}, big_arts={len(big_res['articulation_points'])}, time_ms={dt_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Tarjan Bridges & Articulation Points Engine")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.json:
        res = tarjan_analyze(5, [(0, 1), (1, 2), (2, 0), (1, 3), (3, 4)])
        print(json.dumps(res, indent=2))
        sys.exit(0)
    sys.exit(self_test())


if __name__ == "__main__":
    main()
