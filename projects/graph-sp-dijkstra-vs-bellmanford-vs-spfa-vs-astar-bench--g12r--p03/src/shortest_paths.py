"""Single-Source Shortest Paths: Dijkstra, A* (Manhattan/Euclidean), Bellman-Ford, SPFA."""
from __future__ import annotations

import heapq
import math
from collections import deque
import random


def _validate_graph(n: int, adj: list[list[tuple[int, float]]], src: int, dst: int | None = None) -> None:
    if n < 1 or len(adj) < n:
        raise ValueError("Invalid graph size n or adjacency list")
    if not (0 <= src < n):
        raise ValueError("src out of range")
    if dst is not None and not (0 <= dst < n):
        raise ValueError("dst out of range")


def dijkstra(n: int, adj: list[list[tuple[int, float]]], src: int, dst: int | None = None) -> tuple[list[float], int]:
    """Binary-heap Dijkstra for non-negative edge weights."""
    _validate_graph(n, adj, src, dst)
    dist = [math.inf] * n
    dist[src] = 0.0
    pq = [(0.0, src)]
    relaxations = 0
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        if dst is not None and u == dst:
            break
        for v, w in adj[u]:
            if math.isnan(w) or w < 0:
                raise ValueError("Dijkstra requires finite non-negative edge weights")
            relaxations += 1
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist, relaxations


def astar(
    n: int,
    adj: list[list[tuple[int, float]]],
    coords: list[tuple[float, float]],
    src: int,
    dst: int,
    metric: str = "manhattan",
    heuristic_scale: float = 1.0,
) -> tuple[float, int]:
    """A* search with admissible heuristic (precondition: w(u,v) >= heuristic_scale * d(u,v))."""
    _validate_graph(n, adj, src, dst)
    if len(coords) < n:
        raise ValueError("coords length must be >= n")
    tx, ty = coords[dst]
    if metric == "manhattan":
        def h_fn(u: int) -> float:
            ux, uy = coords[u]
            return heuristic_scale * (abs(ux - tx) + abs(uy - ty))
    elif metric == "euclidean":
        def h_fn(u: int) -> float:
            ux, uy = coords[u]
            return heuristic_scale * math.hypot(ux - tx, uy - ty)
    else:
        raise ValueError(f"Unknown metric: {metric!r}")

    dist = [math.inf] * n
    dist[src] = 0.0
    pq = [(h_fn(src), 0.0, src)]
    relaxations = 0
    while pq:
        _, g, u = heapq.heappop(pq)
        if g > dist[u]:
            continue
        if u == dst:
            return g, relaxations
        for v, w in adj[u]:
            if math.isnan(w) or w < 0:
                raise ValueError("A* requires finite non-negative weights")
            relaxations += 1
            ng = g + w
            if ng < dist[v]:
                dist[v] = ng
                heapq.heappush(pq, (ng + h_fn(v), ng, v))
    return math.inf, relaxations


def bellman_ford(n: int, adj: list[list[tuple[int, float]]], src: int) -> tuple[list[float], int]:
    """Bellman-Ford SSSP with early-exit and negative-cycle detection."""
    _validate_graph(n, adj, src)
    edges = []
    for u in range(n):
        for v, w in adj[u]:
            if math.isnan(w):
                raise ValueError("NaN edge weight")
            edges.append((u, v, w))
    dist = [math.inf] * n
    dist[src] = 0.0
    relaxations = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if dist[u] < math.inf:
                relaxations += 1
                nd = dist[u] + w
                if nd < dist[v] - 1e-12:
                    dist[v] = nd
                    changed = True
        if not changed:
            break
    for u, v, w in edges:
        if dist[u] < math.inf:
            relaxations += 1
            if dist[u] + w < dist[v] - 1e-12:
                raise ValueError("Negative-weight cycle detected")
    return dist, relaxations


def spfa(n: int, adj: list[list[tuple[int, float]]], src: int) -> tuple[list[float], int]:
    """Shortest Path Faster Algorithm (FIFO queue Bellman-Ford) with float tolerance."""
    _validate_graph(n, adj, src)
    dist = [math.inf] * n
    dist[src] = 0.0
    in_q = [False] * n
    cnt = [0] * n
    q = deque([src])
    in_q[src] = True
    relaxations = 0
    while q:
        u = q.popleft()
        in_q[u] = False
        du = dist[u]
        for v, w in adj[u]:
            if math.isnan(w):
                raise ValueError("NaN edge weight")
            relaxations += 1
            nd = du + w
            if nd < dist[v] - 1e-12:
                dist[v] = nd
                if not in_q[v]:
                    cnt[v] += 1
                    if cnt[v] > n:
                        raise ValueError("Negative-weight cycle detected")
                    q.append(v)
                    in_q[v] = True
    return dist, relaxations


def make_grid_graph(side: int, seed: int = 0) -> tuple[int, list[list[tuple[int, float]]], list[tuple[float, float]]]:
    """4-connected 2D grid with weights in [1.0, 1.35] so Manhattan heuristic (scale=1.0) is tight & admissible."""
    rng = random.Random(seed)
    n = side * side
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    coords = [(float(i % side), float(i // side)) for i in range(n)]
    for y in range(side):
        for x in range(side):
            u = y * side + x
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < side and 0 <= ny < side:
                    v = ny * side + nx
                    w = 1.0 + rng.random() * 0.35
                    adj[u].append((v, w))
    return n, adj, coords


def make_spfa_trap_graph(k: int) -> tuple[int, list[list[tuple[int, float]]]]:
    """Adversarial FIFO SPFA killer graph with N=2k vertices triggering Omega(k^2) relaxations.

    Gadget chain 0 -> 1 -> ... -> k-1 (weight 1) plus tail chain k -> k+1 -> ... -> 2k-1 (weight 1).
    Each gadget node i has edge (i -> k) BEFORE (i -> i+1) with strictly decreasing arrival distance
    i + (10*k - 5*i) = 10*k - 4*i, forcing FIFO SPFA to push a full wave down the k-node tail
    on every single gadget step -> Theta(k^2) relaxations vs O(k log k) for Dijkstra.
    """
    if k < 4:
        raise ValueError("k must be >= 4")
    n = 2 * k
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    base_w = float(10 * k)
    for i in range(k):
        # Put shortcut to tail head k FIRST so k is popped before i+1!
        adj[i].append((k, base_w - 5.0 * i))
        if i + 1 < k:
            adj[i].append((i + 1, 1.0))
    for j in range(k, 2 * k - 1):
        adj[j].append((j + 1, 1.0))
    return n, adj


def make_negative_weight_dag(n: int = 80, seed: int = 0) -> tuple[int, list[list[tuple[int, float]]]]:
    """Acyclic graph with negative edge weights (no negative cycles) for Bellman-Ford vs SPFA."""
    rng = random.Random(seed)
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for u in range(n - 1):
        adj[u].append((u + 1, rng.uniform(-2.0, 5.0)))
        for _ in range(2):
            v = rng.randint(u + 1, n - 1)
            adj[u].append((v, rng.uniform(-3.0, 6.0)))
    return n, adj
