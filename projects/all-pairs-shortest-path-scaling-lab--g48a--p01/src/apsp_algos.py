"""All-Pairs Shortest Path algorithms: Floyd-Warshall, Johnson, Repeated Dijkstra, Repeated Bellman-Ford."""
from __future__ import annotations
import heapq
import math
from typing import List, Tuple

INF = float("inf")
AdjList = List[List[Tuple[int, float]]]


def floyd_warshall(n: int, adj: AdjList) -> List[List[float]]:
    """O(V^3) dynamic programming APSP supporting negative edges (no negative cycles)."""
    if n < 0:
        raise ValueError("n must be non-negative")
    dist = [[INF] * n for _ in range(n)]
    for u in range(n):
        dist[u][u] = 0.0
        for v, w in adj[u]:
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
        if dist[i][i] < 0.0:
            raise ValueError("Negative-weight cycle detected")
    return dist


def _dijkstra_from(n: int, adj: AdjList, src: int) -> List[float]:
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


def repeated_dijkstra(n: int, adj: AdjList) -> List[List[float]]:
    """O(V * (V + E) log V) APSP for non-negative edge weights."""
    for u in range(n):
        for _, w in adj[u]:
            if w < 0:
                raise ValueError("Dijkstra requires non-negative edge weights")
    return [_dijkstra_from(n, adj, s) for s in range(n)]


def johnson_apsp(n: int, adj: AdjList) -> List[List[float]]:
    """O(V * E + V * (V + E) log V) APSP via Bellman-Ford potential reweighting + Dijkstra."""
    h = [0.0] * n
    edges: List[Tuple[int, int, float]] = []
    for u in range(n):
        for v, w in adj[u]:
            edges.append((u, v, float(w)))
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if h[u] + w < h[v]:
                h[v] = h[u] + w
                changed = True
        if not changed:
            break
    for u, v, w in edges:
        if h[u] + w < h[v]:
            raise ValueError("Negative-weight cycle detected")
    reweighted: AdjList = [[] for _ in range(n)]
    for u in range(n):
        hu = h[u]
        reweighted[u] = [(v, w + hu - h[v]) for v, w in adj[u]]
    res: List[List[float]] = []
    for s in range(n):
        d = _dijkstra_from(n, reweighted, s)
        hs = h[s]
        res.append([d[v] - hs + h[v] if d[v] < INF else INF for v in range(n)])
    return res


def repeated_bellman_ford(n: int, adj: AdjList) -> List[List[float]]:
    """O(V^2 * E) baseline APSP supporting negative weights."""
    edges: List[Tuple[int, int, float]] = []
    for u in range(n):
        for v, w in adj[u]:
            edges.append((u, v, float(w)))
    res: List[List[float]] = []
    for s in range(n):
        d = [INF] * n
        d[s] = 0.0
        for _ in range(n - 1):
            changed = False
            for u, v, w in edges:
                du = d[u]
                if du < INF and du + w < d[v]:
                    d[v] = du + w
                    changed = True
            if not changed:
                break
        for u, v, w in edges:
            if d[u] < INF and d[u] + w < d[v]:
                raise ValueError("Negative-weight cycle detected")
        res.append(d)
    return res
