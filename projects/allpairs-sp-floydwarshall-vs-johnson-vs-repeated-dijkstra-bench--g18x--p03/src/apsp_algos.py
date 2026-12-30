"""All-Pairs Shortest Paths (V2 Hardened): Floyd-Warshall, Johnson, Repeated Dijkstra."""
from __future__ import annotations

import heapq
import math
from typing import List, Tuple

INF = math.inf


def _validate_graph(n: int, edges: List[Tuple[int, int, float]]) -> float:
    if n < 0:
        raise ValueError("n must be >= 0")
    max_w = 1.0
    for u, v, w in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Vertex index out of range: ({u}, {v}) for n={n}")
        if not math.isfinite(w):
            raise ValueError(f"Edge weight must be finite, got {w}")
        if abs(w) > max_w:
            max_w = abs(w)
    return max_w


def floyd_warshall(n: int, edges: List[Tuple[int, int, float]]) -> List[List[float]]:
    max_w = _validate_graph(n, edges)
    dist = [[INF] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, w in edges:
        fw = float(w)
        if fw < dist[u][v]:
            dist[u][v] = fw
    for k in range(n):
        dk = dist[k]
        for i in range(n):
            dik = dist[i][k]
            if dik == INF:
                continue
            di = dist[i]
            for j in range(n):
                dkj = dk[j]
                if dkj == INF:
                    continue
                nd = dik + dkj
                if nd < di[j]:
                    di[j] = nd
    tol = 1e-12 * max_w if max_w > 1e3 else 0.0
    for i in range(n):
        if dist[i][i] < -tol:
            raise ValueError("Negative-weight cycle detected")
    return dist


def _dijkstra_from(n: int, adj: List[List[Tuple[int, float]]], src: int) -> List[float]:
    dist = [INF] * n
    dist[src] = 0.0
    pq: List[Tuple[float, int]] = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def repeated_dijkstra(n: int, edges: List[Tuple[int, int, float]]) -> List[List[float]]:
    _validate_graph(n, edges)
    min_e = {}
    for u, v, w in edges:
        if w < 0:
            raise ValueError("Dijkstra requires non-negative weights")
        fw = float(w)
        if (u, v) not in min_e or fw < min_e[(u, v)]:
            min_e[(u, v)] = fw
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for (u, v), w in min_e.items():
        adj[u].append((v, w))
    return [_dijkstra_from(n, adj, s) for s in range(n)]


def johnson_apsp(n: int, edges: List[Tuple[int, int, float]]) -> List[List[float]]:
    max_w = _validate_graph(n, edges)
    min_e = {}
    for u, v, w in edges:
        fw = float(w)
        if (u, v) not in min_e or fw < min_e[(u, v)]:
            min_e[(u, v)] = fw
    dedup = [(u, v, w) for (u, v), w in min_e.items()]

    h = [0.0] * n
    for _ in range(n - 1):
        updated = False
        for u, v, w in dedup:
            if h[u] + w < h[v]:
                h[v] = h[u] + w
                updated = True
        if not updated:
            break
    tol = 1e-12 * max_w if max_w > 1e3 else 0.0
    for u, v, w in dedup:
        if h[u] + w < h[v] - tol:
            raise ValueError("Negative-weight cycle detected")

    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in dedup:
        adj[u].append((v, max(0.0, w + h[u] - h[v])))

    out: List[List[float]] = []
    for s in range(n):
        d = _dijkstra_from(n, adj, s)
        hs = h[s]
        out.append([d[t] - hs + h[t] if d[t] < INF else INF for t in range(n)])
    return out
