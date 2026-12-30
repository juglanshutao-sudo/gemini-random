"""Minimum Spanning Tree: Kruskal (DSU), Binary-Heap Prim, Dense-Array Prim, Boruvka."""
from __future__ import annotations

import heapq
import math
import random


class _DSU:
    def __init__(self, n: int):
        self.p = list(range(n))
        self.r = [0] * n

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.r[ra] < self.r[rb]:
            ra, rb = rb, ra
        self.p[rb] = ra
        if self.r[ra] == self.r[rb]:
            self.r[ra] += 1
        return True


def kruskal_mst(n: int, edges: list[tuple[int, int, float]]) -> tuple[float, int]:
    dsu = _DSU(n)
    total = 0.0
    used = 0
    for u, v, w in sorted(edges, key=lambda e: (e[2], min(e[0], e[1]), max(e[0], e[1]))):
        if dsu.union(u, v):
            total += w
            used += 1
            if used == n - 1:
                break
    return total, used


def prim_heap_mst(n: int, adj: list[list[tuple[int, float]]]) -> tuple[float, int]:
    vis = [False] * n
    vis[0] = True
    pq = [(w, v) for v, w in adj[0]]
    heapq.heapify(pq)
    total = 0.0
    used = 0
    while pq and used < n - 1:
        w, u = heapq.heappop(pq)
        if vis[u]:
            continue
        vis[u] = True
        total += w
        used += 1
        for v, nw in adj[u]:
            if not vis[v]:
                heapq.heappush(pq, (nw, v))
    return total, used


def prim_dense_mst(n: int, mat: list[list[float]]) -> tuple[float, int]:
    """O(V^2) array-based Prim without heap overhead — optimal on dense complete graphs."""
    in_mst = [False] * n
    key = [math.inf] * n
    key[0] = 0.0
    total = 0.0
    used = 0
    for _ in range(n):
        u = -1
        best = math.inf
        for i in range(n):
            if not in_mst[i] and key[i] < best:
                best = key[i]
                u = i
        if u == -1:
            break
        in_mst[u] = True
        if best > 0.0 or u != 0:
            total += best
            used += 1
        row = mat[u]
        for v in range(n):
            if not in_mst[v] and row[v] < key[v]:
                key[v] = row[v]
    return total, used


def boruvka_mst(n: int, edges: list[tuple[int, int, float]]) -> tuple[float, int]:
    """Boruvka's parallel-phase MST with deterministic (w, min(u,v), max(u,v)) tie-breaking."""
    dsu = _DSU(n)
    total = 0.0
    used = 0
    comps = n
    while comps > 1:
        cheapest: dict[int, tuple[tuple[float, int, int], int, int, float]] = {}
        for u, v, w in edges:
            ru, rv = dsu.find(u), dsu.find(v)
            if ru == rv:
                continue
            ekey = (w, u, v) if u < v else (w, v, u)
            if ru not in cheapest or ekey < cheapest[ru][0]:
                cheapest[ru] = (ekey, u, v, w)
            if rv not in cheapest or ekey < cheapest[rv][0]:
                cheapest[rv] = (ekey, u, v, w)
        if not cheapest:
            break
        merged = False
        for _, u, v, w in cheapest.values():
            if dsu.union(u, v):
                total += w
                used += 1
                comps -= 1
                merged = True
        if not merged:
            break
    return total, used


def make_sparse_graph(n: int, avg_deg: int = 8, seed: int = 0):
    rng = random.Random(seed)
    edges = []
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    # Guarantee connectivity via random spanning tree
    for i in range(1, n):
        p = rng.randrange(0, i)
        w = rng.uniform(0.1, 10.0)
        edges.append((p, i, w))
        adj[p].append((i, w))
        adj[i].append((p, w))
    extra = max(0, (n * avg_deg) // 2 - (n - 1))
    for _ in range(extra):
        u = rng.randrange(0, n)
        v = rng.randrange(0, n)
        if u != v:
            w = rng.uniform(0.1, 10.0)
            edges.append((u, v, w))
            adj[u].append((v, w))
            adj[v].append((u, w))
    return edges, adj


def make_dense_graph(n: int, seed: int = 0):
    rng = random.Random(seed)
    mat = [[math.inf] * n for _ in range(n)]
    edges = []
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for i in range(n):
        mat[i][i] = 0.0
        for j in range(i + 1, n):
            w = rng.uniform(0.1, 10.0)
            mat[i][j] = mat[j][i] = w
            edges.append((i, j, w))
            adj[i].append((j, w))
            adj[j].append((i, w))
    return edges, adj, mat
