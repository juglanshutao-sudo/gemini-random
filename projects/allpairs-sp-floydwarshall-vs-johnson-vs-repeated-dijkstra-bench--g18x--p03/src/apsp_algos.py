"""All-Pairs Shortest Paths: Floyd-Warshall, Johnson's Algorithm, Repeated Binary-Heap Dijkstra."""
from __future__ import annotations

import heapq
import math
from typing import List, Tuple

INF = math.inf


def floyd_warshall(n: int, edges: List[Tuple[int, int, float]]) -> List[List[float]]:
    """O(V^3) dynamic programming APSP (handles negative edges, detects negative cycles)."""
    dist = [[INF] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0.0
    for u, v, w in edges:
        if w < dist[u][v]:
            dist[u][v] = float(w)
    for k in range(n):
        dk = dist[k]
        for i in range(n):
            dik = dist[i][k]
            if dik == INF:
                continue
            di = dist[i]
            for j in range(n):
                nd = dik + dk[j]
                if nd < di[j]:
                    di[j] = nd
    for i in range(n):
        if dist[i][i] < -1e-12:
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
    """O(V (V + E) log V) repeated Dijkstra (requires non-negative edge weights)."""
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        if w < 0:
            raise ValueError("Dijkstra requires non-negative weights")
        adj[u].append((v, float(w)))
    return [_dijkstra_from(n, adj, s) for s in range(n)]


def johnson_apsp(n: int, edges: List[Tuple[int, int, float]]) -> List[List[float]]:
    """Johnson's O(VE + V(V+E)log V) APSP with Bellman-Ford potentials + V*Dijkstra."""
    # Virtual super-source connected to every vertex with weight 0 -> h initialized to 0
    h = [0.0] * n
    for _ in range(n - 1):
        updated = False
        for u, v, w in edges:
            if h[u] + w < h[v]:
                h[v] = h[u] + w
                updated = True
        if not updated:
            break
    for u, v, w in edges:
        if h[u] + w < h[v] - 1e-12:
            raise ValueError("Negative-weight cycle detected")

    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        rw = float(w) + h[u] - h[v]
        adj[u].append((v, max(0.0, rw)))

    out: List[List[float]] = []
    for s in range(n):
        d = _dijkstra_from(n, adj, s)
        hs = h[s]
        out.append([d[t] - hs + h[t] if d[t] < INF else INF for t in range(n)])
    return out
