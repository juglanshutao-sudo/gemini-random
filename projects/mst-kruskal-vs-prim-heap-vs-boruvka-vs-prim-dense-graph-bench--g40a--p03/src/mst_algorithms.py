"""Minimum Spanning Tree Engines: Kruskal DSU, Prim Binary Heap, Boruvka, Prim Dense O(V^2)."""
from __future__ import annotations
import heapq
from typing import List, Tuple
import numpy as np

Edge = Tuple[float, int, int]


def make_connected_graph(n: int, density: float = 0.05, seed: int = 0) -> tuple[int, List[Edge], List[List[Tuple[int, float]]]]:
    rng = np.random.default_rng(int(seed))
    edges: List[Edge] = []
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    seen = set()
    # Random spanning tree backbone for guaranteed connectivity
    perm = rng.permutation(n)
    for i in range(1, n):
        u = int(perm[i])
        v = int(perm[int(rng.integers(0, i))])
        w = float(rng.uniform(0.01, 10.0))
        a, b = (u, v) if u < v else (v, u)
        seen.add((a, b))
        edges.append((w, a, b))
        adj[a].append((b, w)); adj[b].append((a, w))
    max_e = n * (n - 1) // 2
    target_e = min(max_e, max(n - 1, int(round(density * max_e))))
    if density >= 0.75:
        for u in range(n):
            for v in range(u + 1, n):
                if (u, v) not in seen and rng.random() <= density:
                    w = float(rng.uniform(0.01, 10.0))
                    edges.append((w, u, v))
                    adj[u].append((v, w)); adj[v].append((u, w))
    else:
        while len(edges) < target_e:
            u = int(rng.integers(0, n))
            v = int(rng.integers(0, n))
            if u == v:
                continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b) in seen:
                continue
            seen.add((a, b))
            w = float(rng.uniform(0.01, 10.0))
            edges.append((w, a, b))
            adj[a].append((b, w)); adj[b].append((a, w))
    return n, edges, adj


def mst_kruskal(n: int, edges: List[Edge]) -> float:
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0.0
    taken = 0
    for w, u, v in sorted(edges, key=lambda e: e[0]):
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


def mst_prim_heap(n: int, adj: List[List[Tuple[int, float]]]) -> float:
    vis = [False] * n
    pq: List[Tuple[float, int]] = [(0.0, 0)]
    total = 0.0
    taken = 0
    while pq and taken < n:
        w, u = heapq.heappop(pq)
        if vis[u]:
            continue
        vis[u] = True
        total += w
        taken += 1
        for v, ew in adj[u]:
            if not vis[v]:
                heapq.heappush(pq, (ew, v))
    return total


def mst_boruvka(n: int, edges: List[Edge]) -> float:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    total = 0.0
    while comps > 1:
        cheapest: List[Edge | None] = [None] * n
        for e in edges:
            w, u, v = e
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            if cheapest[ru] is None or w < cheapest[ru][0]:
                cheapest[ru] = e
            if cheapest[rv] is None or w < cheapest[rv][0]:
                cheapest[rv] = e
        merged = False
        for i in range(n):
            e = cheapest[i]
            if e is not None:
                w, u, v = e
                ru, rv = find(u), find(v)
                if ru != rv:
                    parent[rv] = ru
                    total += w
                    comps -= 1
                    merged = True
        if not merged:
            break
    return total


def mst_prim_dense(n: int, adj: List[List[Tuple[int, float]]]) -> float:
    inf = 1e18
    key = [inf] * n
    in_mst = [False] * n
    key[0] = 0.0
    total = 0.0
    for _ in range(n):
        u = -1
        best = inf
        for i in range(n):
            if not in_mst[i] and key[i] < best:
                best = key[i]
                u = i
        if u == -1:
            break
        in_mst[u] = True
        total += best
        for v, w in adj[u]:
            if not in_mst[v] and w < key[v]:
                key[v] = w
    return total
