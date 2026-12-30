"""Single-Source Shortest Path Benchmark: Binary-Heap Dijkstra vs Bellman-Ford vs SPFA vs A*."""
from collections import deque
import heapq
import math
import random


def dijkstra(n, adj, src, dst=None):
    if not (0 <= src < n):
        raise ValueError("src out of bounds")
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
            if w < 0:
                raise ValueError("Dijkstra requires non-negative edge weights")
            relaxations += 1
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist, relaxations


def astar(n, adj, coords, src, dst):
    if not (0 <= src < n and 0 <= dst < n):
        raise ValueError("src or dst out of bounds")
    tx, ty = coords[dst]
    dist = [math.inf] * n
    dist[src] = 0.0
    h0 = math.hypot(coords[src][0] - tx, coords[src][1] - ty)
    pq = [(h0, 0.0, src)]
    relaxations = 0
    while pq:
        _, g, u = heapq.heappop(pq)
        if g > dist[u]:
            continue
        if u == dst:
            break
        for v, w in adj[u]:
            if w < 0:
                raise ValueError("A* requires non-negative edge weights")
            relaxations += 1
            ng = g + w
            if ng < dist[v]:
                dist[v] = ng
                h = math.hypot(coords[v][0] - tx, coords[v][1] - ty)
                heapq.heappush(pq, (ng + h, ng, v))
    return dist, relaxations


def bellman_ford(n, adj, src):
    if not (0 <= src < n):
        raise ValueError("src out of bounds")
    dist = [math.inf] * n
    dist[src] = 0.0
    edges = [(u, v, w) for u in range(n) for v, w in adj[u]]
    relaxations = 0
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            du = dist[u]
            if du == math.inf:
                continue
            relaxations += 1
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                changed = True
        if not changed:
            break
    # Negative cycle check
    for u, v, w in edges:
        if dist[u] != math.inf and dist[u] + w < dist[v] - 1e-12:
            raise ValueError("Negative-weight cycle detected")
    return dist, relaxations


def spfa(n, adj, src):
    if not (0 <= src < n):
        raise ValueError("src out of bounds")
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
            relaxations += 1
            nd = du + w
            if nd < dist[v]:
                dist[v] = nd
                if not in_q[v]:
                    cnt[v] += 1
                    if cnt[v] > n:
                        raise ValueError("Negative-weight cycle detected")
                    q.append(v)
                    in_q[v] = True
    return dist, relaxations


def make_grid_graph(side, seed=0):
    """2D geometric road-like grid (side x side) with Euclidean-admissible weights >= 1."""
    rng = random.Random(seed)
    n = side * side
    adj = [[] for _ in range(n)]
    coords = [(i % side, i // side) for i in range(n)]
    for y in range(side):
        for x in range(side):
            u = y * side + x
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < side and 0 <= ny < side:
                    v = ny * side + nx
                    w = 1.0 + rng.random() * 2.5
                    adj[u].append((v, w))
    return n, adj, coords, 0, n - 1


def make_spfa_trap_graph(k, seed=0):
    """Classic 2 x k chain + shortcut graph that triggers O(k^2) SPFA re-enqueues while Dijkstra stays O(k log k)."""
    n = 2 * k
    adj = [[] for _ in range(n)]
    for i in range(k - 1):
        # Upper spine with heavy edges, lower spine with tiny edges, cross links
        adj[i].append((i + 1, 1.0))
        adj[i].append((k + i, 2.0 * (k - i)))
        adj[k + i].append((k + i + 1, 1.0))
    adj[k - 1].append((2 * k - 1, 1.0))
    # Back-shortcuts along lower spine from upper spine
    for i in range(k - 1):
        adj[i].append((k + i + 1, 1.5 * (k - i)))
    return n, adj, 0, 2 * k - 1
