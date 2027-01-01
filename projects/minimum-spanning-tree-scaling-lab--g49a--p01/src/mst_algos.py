"""Minimum Spanning Tree (MST) 4-algorithm suite (V2 hardened)."""
from __future__ import annotations
import heapq
import math
from typing import Dict, Iterable, List, Tuple, Union

Weight = Union[int, float]
Edge = Tuple[int, int, Weight]


def _validate_graph(n: int, edges: Iterable[Edge]) -> Tuple[List[Edge], bool]:
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")
    edge_list = list(edges)
    all_int = True
    for u, v, w in edge_list:
        if not (isinstance(u, int) and isinstance(v, int)) or isinstance(u, bool) or isinstance(v, bool):
            raise ValueError("Vertex indices must be integers")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Vertex out of range: ({u}, {v}) for n={n}")
        if not isinstance(w, (int, float)) or isinstance(w, bool):
            raise ValueError(f"Edge weight must be int or float, got {w!r}")
        if isinstance(w, float):
            if not math.isfinite(w):
                raise ValueError(f"Edge weight must be finite, got {w!r}")
            all_int = False
    return edge_list, all_int


def _sum_weights(chosen: List[Edge], all_int: bool) -> Weight:
    if all_int:
        return sum(e[2] for e in chosen)
    return math.fsum(e[2] for e in chosen)


def kruskal_mst(n: int, edges: Iterable[Edge]) -> Tuple[Weight, List[Edge]]:
    edge_list, all_int = _validate_graph(n, edges)
    if n <= 1:
        return (0 if all_int else 0.0), []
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

    sorted_edges = sorted((e for e in edge_list if e[0] != e[1]), key=lambda e: (e[2], e[0], e[1]))
    chosen: List[Edge] = []
    for u, v, w in sorted_edges:
        if union(u, v):
            chosen.append((u, v, w))
            if len(chosen) == n - 1:
                break
    return _sum_weights(chosen, all_int), chosen


def prim_heap_mst(n: int, edges: Iterable[Edge]) -> Tuple[Weight, List[Edge]]:
    edge_list, all_int = _validate_graph(n, edges)
    if n <= 1:
        return (0 if all_int else 0.0), []
    adj: List[List[Tuple[int, Weight]]] = [[] for _ in range(n)]
    for u, v, w in edge_list:
        if u != v:
            adj[u].append((v, w))
            adj[v].append((u, w))
    visited = [False] * n
    chosen: List[Edge] = []
    for start in range(n):
        if visited[start]:
            continue
        visited[start] = True
        heap: List[Tuple[Weight, int, int]] = []
        for v, w in adj[start]:
            heapq.heappush(heap, (w, start, v))
        while heap:
            w, u, v = heapq.heappop(heap)
            if visited[v]:
                continue
            visited[v] = True
            chosen.append((u, v, w))
            for nxt, nw in adj[v]:
                if not visited[nxt]:
                    heapq.heappush(heap, (nw, v, nxt))
    return _sum_weights(chosen, all_int), chosen


def prim_dense_mst(n: int, edges: Iterable[Edge]) -> Tuple[Weight, List[Edge]]:
    edge_list, all_int = _validate_graph(n, edges)
    if n <= 1:
        return (0 if all_int else 0.0), []
    mat: List[List[Union[Weight, None]]] = [[None] * n for _ in range(n)]
    for u, v, w in edge_list:
        if u != v and (mat[u][v] is None or w < mat[u][v]):  # type: ignore
            mat[u][v] = w
            mat[v][u] = w
    visited = [False] * n
    key: List[Union[Weight, None]] = [None] * n
    par = [-1] * n
    chosen: List[Edge] = []
    for _ in range(n):
        u = -1
        best: Union[Weight, None] = None
        for i in range(n):
            if not visited[i] and key[i] is not None:
                if best is None or key[i] < best:  # type: ignore
                    best = key[i]
                    u = i
        if u == -1:
            for i in range(n):
                if not visited[i]:
                    u = i
                    key[i] = 0 if all_int else 0.0
                    break
        visited[u] = True
        if par[u] != -1:
            chosen.append((par[u], u, key[u]))  # type: ignore
        row = mat[u]
        for v in range(n):
            if not visited[v] and row[v] is not None:
                if key[v] is None or row[v] < key[v]:  # type: ignore
                    key[v] = row[v]
                    par[v] = u
    return _sum_weights(chosen, all_int), chosen


def boruvka_mst(n: int, edges: Iterable[Edge]) -> Tuple[Weight, List[Edge]]:
    edge_list, all_int = _validate_graph(n, edges)
    if n <= 1:
        return (0 if all_int else 0.0), []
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

    valid_edges = [(u, v, w) for u, v, w in edge_list if u != v]
    chosen: List[Edge] = []
    while True:
        cheapest: Dict[int, Tuple[Weight, int, int, int]] = {}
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
                chosen.append((u, v, w))
                merged = True
        if not merged:
            break
    return _sum_weights(chosen, all_int), chosen
