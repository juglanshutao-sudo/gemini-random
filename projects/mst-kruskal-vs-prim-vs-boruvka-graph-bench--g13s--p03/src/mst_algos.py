"""Minimum Spanning Tree / Forest Algorithms: Kruskal, Binary-Heap Prim, Dense-Array Prim O(V^2), Boruvka.

V2 remediations:
- Empty graph (n==0) handled uniformly across all 4 algorithms
- Disconnected graphs: all 4 algorithms compute exact Minimum Spanning Forest (MSF)
- Flat-array cheapest tracking in Boruvka (no Python dict overhead)
- Edge deduplication in make_sparse_graph (simple graphs, no multi-edges)
"""
from __future__ import annotations

import heapq
import math
import numpy as np


class DSU:
    __slots__ = ("parent", "rank")

    def __init__(self, n: int):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        p = self.parent
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def kruskal_mst(n: int, edges: list[tuple[int, int, float]]) -> tuple[float, int]:
    if n <= 1:
        return 0.0, 0
    dsu = DSU(n)
    total, used = 0.0, 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if dsu.union(u, v):
            total += w
            used += 1
            if used == n - 1:
                break
    return total, used


def prim_heap_mst(n: int, adj: list[list[tuple[int, float]]]) -> tuple[float, int]:
    if n <= 1:
        return 0.0, 0
    vis = [False] * n
    total, used = 0.0, 0
    for start in range(n):
        if vis[start]:
            continue
        vis[start] = True
        heap: list[tuple[float, int]] = [(w, v) for v, w in adj[start]]
        heapq.heapify(heap)
        while heap:
            w, u = heapq.heappop(heap)
            if vis[u]:
                continue
            vis[u] = True
            total += w
            used += 1
            if used == n - 1:
                return total, used
            for nxt, nw in adj[u]:
                if not vis[nxt]:
                    heapq.heappush(heap, (nw, nxt))
    return total, used


def prim_dense_mst(n: int, weight_matrix: np.ndarray) -> tuple[float, int]:
    """O(V^2) Dense-Array Prim (MSF across all components)."""
    if n <= 1:
        return 0.0, 0
    vis = [False] * n
    key = [math.inf] * n
    total, used = 0.0, 0
    for start in range(n):
        if vis[start]:
            continue
        key[start] = 0.0
        while True:
            u = -1
            best = math.inf
            for i in range(n):
                if not vis[i] and key[i] < best:
                    best = key[i]
                    u = i
            if u == -1:
                break
            vis[u] = True
            if u != start:
                total += best
                used += 1
                if used == n - 1:
                    return total, used
            row = weight_matrix[u]
            for v in range(n):
                if not vis[v]:
                    w = float(row[v])
                    if w < key[v]:
                        key[v] = w
    return total, used


def boruvka_mst(n: int, edges: list[tuple[int, int, float]]) -> tuple[float, int]:
    """Boruvka MSF with deterministic edge tie-breaking and flat component arrays."""
    if n <= 1:
        return 0.0, 0
    dsu = DSU(n)
    total, used = 0.0, 0
    while used < n - 1:
        best_key: list[tuple[float, int, int] | None] = [None] * n
        best_edge: list[tuple[int, int, float] | None] = [None] * n
        for u, v, w in edges:
            ru, rv = dsu.find(u), dsu.find(v)
            if ru == rv:
                continue
            ekey = (w, u, v) if u < v else (w, v, u)
            cur_u = best_key[ru]
            if cur_u is None or ekey < cur_u:
                best_key[ru] = ekey
                best_edge[ru] = (u, v, w)
            cur_v = best_key[rv]
            if cur_v is None or ekey < cur_v:
                best_key[rv] = ekey
                best_edge[rv] = (u, v, w)
        merged = False
        for i in range(n):
            e = best_edge[i]
            if e is not None:
                u, v, w = e
                if dsu.union(u, v):
                    total += w
                    used += 1
                    merged = True
        if not merged:
            break
    return total, used


def edges_to_adj(n: int, edges: list[tuple[int, int, float]]) -> list[list[tuple[int, float]]]:
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    return adj


def edges_to_matrix(n: int, edges: list[tuple[int, int, float]]) -> np.ndarray:
    mat = np.full((n, n), math.inf, dtype=np.float64)
    for u, v, w in edges:
        if w < mat[u, v]:
            mat[u, v] = w
            mat[v, u] = w
    return mat


def make_sparse_graph(n: int, avg_deg: int = 8, seed: int = 0):
    rng = np.random.default_rng(seed)
    edges = []
    seen = set()
    # Random spanning tree guarantees connectivity
    for v in range(1, n):
        u = int(rng.integers(0, v))
        w = float(rng.uniform(0.1, 100.0))
        edges.append((u, v, w))
        seen.add((min(u, v), max(u, v)))
    extra = max(0, (n * avg_deg) // 2 - (n - 1))
    attempts = 0
    while len(edges) < (n - 1) + extra and attempts < extra * 5 + 100:
        attempts += 1
        u = int(rng.integers(0, n))
        v = int(rng.integers(0, n))
        if u == v:
            continue
        key = (u, v) if u < v else (v, u)
        if key in seen:
            continue
        seen.add(key)
        edges.append((u, v, float(rng.uniform(0.1, 100.0))))
    return edges, edges_to_adj(n, edges)


def make_dense_graph(n: int, seed: int = 0):
    rng = np.random.default_rng(seed)
    mat = rng.uniform(0.1, 100.0, size=(n, n))
    mat = 0.5 * (mat + mat.T)
    np.fill_diagonal(mat, math.inf)
    edges = []
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for u in range(n):
        row = mat[u]
        for v in range(u + 1, n):
            w = float(row[v])
            edges.append((u, v, w))
            adj[u].append((v, w))
            adj[v].append((u, w))
    return edges, adj, mat
