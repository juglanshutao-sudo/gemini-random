import heapq
import math
import numpy as np


def make_connected_graph(n, density=0.05, seed=0):
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError("n must be an integer >= 0")
    if n == 0:
        return [], []
    rng = np.random.default_rng(seed)
    adj = [[] for _ in range(n)]
    edges = []
    seen = set()
    # Random spanning tree backbone to guarantee connectivity
    perm = rng.permutation(n)
    for i in range(1, n):
        u = int(perm[i])
        v = int(perm[rng.integers(0, i)])
        w = float(rng.uniform(1.0, 100.0))
        a, b = (u, v) if u < v else (v, u)
        seen.add((a, b))
        edges.append((w, a, b))
        adj[a].append((b, w))
        adj[b].append((a, w))
    max_e = n * (n - 1) // 2
    target_e = min(max_e, max(n - 1, int(density * max_e)))
    remaining = target_e - len(edges)
    if remaining > 0:
        if density >= 0.5:
            # Uniformly sample remaining edges without replacement (exact target_e)
            avail = [(u, v) for u in range(n) for v in range(u + 1, n) if (u, v) not in seen]
            if remaining < len(avail):
                idxs = rng.choice(len(avail), size=remaining, replace=False)
                chosen = [avail[int(i)] for i in idxs]
            else:
                chosen = avail
            for a, b in chosen:
                w = float(rng.uniform(1.0, 100.0))
                edges.append((w, a, b))
                adj[a].append((b, w))
                adj[b].append((a, w))
        else:
            while len(edges) < target_e:
                u = int(rng.integers(0, n))
                v = int(rng.integers(0, n))
                if u == v:
                    continue
                a, b = (u, v) if u < v else (v, u)
                if (a, b) in seen:
                    continue
                seen.add((a, b))
                w = float(rng.uniform(1.0, 100.0))
                edges.append((w, a, b))
                adj[a].append((b, w))
                adj[b].append((a, w))
    return edges, adj


def mst_kruskal(n, edges):
    if n < 0:
        raise ValueError("n must be >= 0")
    if n <= 1:
        return 0.0
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = 0.0
    taken = 0
    for w, u, v in sorted(edges, key=lambda e: e[0]):
        ru, rv = find(u), find(v)
        if ru != rv:
            if rank[ru] < rank[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            if rank[ru] == rank[rv]:
                rank[ru] += 1
            total += w
            taken += 1
            if taken == n - 1:
                break
    if taken < n - 1:
        raise ValueError("Graph is disconnected")
    return total


def mst_prim_heap(n, adj):
    if n < 0:
        raise ValueError("n must be >= 0")
    if n <= 1:
        return 0.0
    visited = [False] * n
    pq = [(0.0, 0)]
    total = 0.0
    taken = 0
    while pq and taken < n:
        w, u = heapq.heappop(pq)
        if visited[u]:
            continue
        visited[u] = True
        total += w
        taken += 1
        for v, ew in adj[u]:
            if not visited[v]:
                heapq.heappush(pq, (ew, v))
    if taken < n:
        raise ValueError("Graph is disconnected")
    return total


def mst_boruvka(n, edges):
    if n < 0:
        raise ValueError("n must be >= 0")
    if n <= 1:
        return 0.0
    parent = list(range(n))
    rank = [0] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    comps = n
    total = 0.0
    active_edges = list(edges)
    while comps > 1:
        cheapest = [None] * n
        next_edges = []
        for e in active_edges:
            w, u, v = e
            ru, rv = find(u), find(v)
            if ru == rv:
                continue
            next_edges.append((w, ru, rv))
            if cheapest[ru] is None or w < cheapest[ru][0]:
                cheapest[ru] = (w, ru, rv)
            if cheapest[rv] is None or w < cheapest[rv][0]:
                cheapest[rv] = (w, ru, rv)
        active_edges = next_edges
        merged = False
        for c in cheapest:
            if c is None:
                continue
            w, u, v = c
            ru, rv = find(u), find(v)
            if ru != rv:
                if rank[ru] < rank[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                if rank[ru] == rank[rv]:
                    rank[ru] += 1
                total += w
                comps -= 1
                merged = True
        if not merged:
            break
    if comps > 1:
        raise ValueError("Graph is disconnected")
    return total


def mst_prim_dense(n, adj):
    if n < 0:
        raise ValueError("n must be >= 0")
    if n <= 1:
        return 0.0
    in_mst = [False] * n
    key = [math.inf] * n
    key[0] = 0.0
    total = 0.0
    for _ in range(n):
        u = -1
        best = math.inf
        for i in range(n):
            if not in_mst[i] and key[i] < best:
                best = key[i]
                u = i
        if u == -1:
            raise ValueError("Graph is disconnected")
        in_mst[u] = True
        total += best
        for v, ew in adj[u]:
            if not in_mst[v] and ew < key[v]:
                key[v] = ew
    return total
