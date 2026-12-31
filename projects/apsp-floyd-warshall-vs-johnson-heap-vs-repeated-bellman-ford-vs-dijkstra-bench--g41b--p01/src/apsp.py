import heapq
import math
import numpy as np


def make_directed_graph(n, density=0.15, seed=0, allow_negative=False):
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0")
    if n == 0:
        return [], []
    rng = np.random.default_rng(seed)
    adj = [[] for _ in range(n)]
    edges = []
    # Directed cycle backbone for strong connectivity
    perm = rng.permutation(n)
    seen = set()
    for i in range(n):
        u = int(perm[i])
        v = int(perm[(i + 1) % n])
        w = float(rng.uniform(2.0, 15.0))
        seen.add((u, v))
        edges.append((u, v, w))
        adj[u].append((v, w))
    max_e = n * (n - 1)
    target_e = min(max_e, max(n, int(density * max_e)))
    rem = target_e - len(edges)
    if rem > 0:
        avail = [(u, v) for u in range(n) for v in range(n) if u != v and (u, v) not in seen]
        if rem < len(avail):
            idxs = rng.choice(len(avail), size=rem, replace=False)
            chosen = [avail[int(i)] for i in idxs]
        else:
            chosen = avail
        # Potentials ensure no negative cycles even when allow_negative=True
        pot = rng.uniform(0.0, 10.0, size=n) if allow_negative else np.zeros(n)
        for u, v in chosen:
            base = float(rng.uniform(1.0, 20.0))
            w = base + float(pot[u] - pot[v]) if allow_negative else base
            edges.append((u, v, w))
            adj[u].append((v, w))
    return edges, adj


def floyd_warshall(n, edges):
    if n < 0:
        raise ValueError("n must be >= 0")
    dist = np.full((n, n), math.inf, dtype=np.float64)
    np.fill_diagonal(dist, 0.0)
    for u, v, w in edges:
        if w < dist[u, v]:
            dist[u, v] = w
    for k in range(n):
        # Vectorized min-plus outer update
        cand = dist[:, k:k + 1] + dist[k:k + 1, :]
        np.minimum(dist, cand, out=dist)
    if n > 0 and np.any(np.diag(dist) < -1e-9):
        raise ValueError("Negative-weight cycle detected")
    return dist


def _dijkstra_from(n, adj, src):
    dist = [math.inf] * n
    dist[src] = 0.0
    pq = [(0.0, src)]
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


def repeated_dijkstra(n, adj):
    if n < 0:
        raise ValueError("n must be >= 0")
    for u in range(n):
        for _, w in adj[u]:
            if w < 0.0:
                raise ValueError("Dijkstra requires non-negative edge weights")
    out = np.empty((n, n), dtype=np.float64)
    for s in range(n):
        out[s] = _dijkstra_from(n, adj, s)
    return out


def johnson_apsp(n, edges, adj):
    if n < 0:
        raise ValueError("n must be >= 0")
    if n == 0:
        return np.empty((0, 0), dtype=np.float64)
    # Bellman-Ford from virtual super-source (all h[v] initialized to 0)
    h = [0.0] * n
    for _ in range(n - 1):
        changed = False
        for u, v, w in edges:
            if h[u] + w < h[v] - 1e-12:
                h[v] = h[u] + w
                changed = True
        if not changed:
            break
    for u, v, w in edges:
        if h[u] + w < h[v] - 1e-9:
            raise ValueError("Negative-weight cycle detected")
    reweighted = [[] for _ in range(n)]
    for u in range(n):
        hu = h[u]
        for v, w in adj[u]:
            rw = w + hu - h[v]
            reweighted[u].append((v, 0.0 if rw < 0.0 and rw > -1e-12 else rw))
    out = np.empty((n, n), dtype=np.float64)
    for s in range(n):
        d = _dijkstra_from(n, reweighted, s)
        hs = h[s]
        out[s] = [dv - hs + h[v] if math.isfinite(dv) else math.inf for v, dv in enumerate(d)]
    return out


def repeated_bellman_ford(n, edges):
    if n < 0:
        raise ValueError("n must be >= 0")
    out = np.full((n, n), math.inf, dtype=np.float64)
    for s in range(n):
        d = [math.inf] * n
        d[s] = 0.0
        for _ in range(n - 1):
            changed = False
            for u, v, w in edges:
                du = d[u]
                if du < math.inf and du + w < d[v] - 1e-12:
                    d[v] = du + w
                    changed = True
            if not changed:
                break
        for u, v, w in edges:
            if d[u] < math.inf and d[u] + w < d[v] - 1e-9:
                raise ValueError("Negative-weight cycle detected")
        out[s] = d
    return out
