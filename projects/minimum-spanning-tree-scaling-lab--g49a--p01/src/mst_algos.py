"""Minimum Spanning Tree (MST) 4-algorithm suite: Kruskal, Prim Heap, Prim Dense, Boruvka."""
from __future__ import annotations
import heapq
import math
from typing import Dict, List, Tuple

Edge = Tuple[int, int, float]


def _validate_graph(n: int, edges: List[Edge]) -> None:
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")
    for u, v, w in edges:
        if not (isinstance(u, int) and isinstance(v, int)) or isinstance(u, bool) or isinstance(v, bool):
            raise ValueError("Vertex indices must be integers")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Vertex out of range: ({u}, {v}) for n={n}")
        if not isinstance(w, (int, float)) or isinstance(w, bool) or not math.isfinite(w):
            raise ValueError(f"Edge weight must be finite, got {w!r}")


def kruskal_mst(n: int, edges: List[Edge]) -> Tuple[float, List[Edge]]:
    _validate_graph(n, edges)
    if n <= 1:
        return 0.0, []
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> bool:
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    sorted_edges = sorted((e for e in edges if e[0] != e[1]), key=lambda e: (e[2], e[0], e[1]))
    total = 0.0
    chosen: List[Edge] = []
    for u, v, w in sorted_edges:
        if union(u, v):
            total += w
            chosen.append((u, v, w))
            if len(chosen) == n - 1:
                break
    return total, chosen


def prim_heap_mst(n: int, edges: List[Edge]) -> Tuple[float, List[Edge]]:
    _validate_graph(n, edges)
    if n <= 1:
        return 0.0, []
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        if u != v:
            adj[u].append((v, w))
            adj[v].append((u, w))
    visited = [False] * n
    total = 0.0
    chosen: List[Edge] = []
    for start in range(n):
        if visited[start]:
            continue
        visited[start] = True
        heap: List[Tuple[float, int, int]] = []
        for v, w in adj[start]:
            heapq.heappush(heap, (w, start, v))
        while heap:
            w, u, v = heapq.heappop(heap)
            if visited[v]:
                continue
            visited[v] = True
            total += w
            chosen.append((u, v, w))
            for nxt, nw in adj[v]:
                if not visited[nxt]:
                    heapq.heappush(heap, (nw, v, nxt))
    return total, chosen


def prim_dense_mst(n: int, edges: List[Edge]) -> Tuple[float, List[Edge]]:
    _validate_graph(n, edges)
    if n <= 1:
        return 0.0, []
    INF = float("inf")
    mat = [[INF] * n for _ in range(n)]
    for u, v, w in edges:
        if u != v and w < mat[u][v]:
            mat[u][v] = w
            mat[v][u] = w
    visited = [False] * n
    key = [INF] * n
    par = [-1] * n
    total = 0.0
    chosen: List[Edge] = []
    for _ in range(n):
        u = -1
        best = INF
        for i in range(n):
            if not visited[i] and key[i] < best:
                best = key[i]
                u = i
        if u == -1:
            for i in range(n):
                if not visited[i]:
                    u = i
                    key[i] = 0.0
                    break
        visited[u] = True
        if par[u] != -1:
            total += key[u]
            chosen.append((par[u], u, key[u]))
        row = mat[u]
        for v in range(n):
            if not visited[v] and row[v] < key[v]:
                key[v] = row[v]
                par[v] = u
    return total, chosen


def boruvka_mst(n: int, edges: List[Edge]) -> Tuple[float, List[Edge]]:
    _validate_graph(n, edges)
    if n <= 1:
        return 0.0, []
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> bool:
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    valid_edges = [(u, v, w) for u, v, w in edges if u != v]
    total = 0.0
    chosen: List[Edge] = []
    while True:
        cheapest: Dict[int, Tuple[float, int, int, int]] = {}
        for idx, (u, v, w) in enumerate(valid_edges):
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            cand = (w, idx, u, v)
            if ru not in cheapest or cand < cheapest[ru]:
                cheapest[ru] = cand
            if rv not in cheapest or cand < cheapest[rv]:
                cheapest[rv] = cand
        if not cheapest:
            break
        merged = False
        for w, _idx, u, v in cheapest.values():
            if union(u, v):
                total += w
                chosen.append((u, v, w))
                merged = True
        if not merged:
            break
    return total, chosen
