from collections import deque
import numpy as np

def pagerank(adj, d=0.85, max_iter=100, tol=1e-9):
    n = len(adj)
    r = np.full(n, 1.0 / n)
    deg = np.array([len(adj[u]) for u in range(n)], dtype=float)
    for _ in range(max_iter):
        new_r = np.full(n, (1.0 - d) / n)
        dangling = d * np.sum(r[deg == 0]) / n
        new_r += dangling
        for u in range(n):
            if deg[u] > 0:
                share = d * r[u] / deg[u]
                for v in adj[u]:
                    new_r[v] += share
        if np.sum(np.abs(new_r - r)) < tol:
            r = new_r
            break
        r = new_r
    return r

def katz_centrality(adj, alpha=None, beta=1.0, max_iter=100, tol=1e-9):
    n = len(adj)
    if alpha is None:
        max_deg = max((len(a) for a in adj), default=1)
        alpha = 0.85 / max(1, max_deg)
    c = np.full(n, beta, dtype=float)
    for _ in range(max_iter):
        new_c = np.full(n, beta, dtype=float)
        for u in range(n):
            for v in adj[u]:
                new_c[v] += alpha * c[u]
        norm = np.linalg.norm(new_c)
        if norm > 0:
            new_c /= norm
        if np.linalg.norm(new_c - c) < tol:
            c = new_c
            break
        c = new_c
    return c

def brandes_betweenness(adj):
    n = len(adj)
    cb = np.zeros(n, dtype=float)
    for s in range(n):
        S = []
        P = [[] for _ in range(n)]
        sigma = np.zeros(n, dtype=float)
        sigma[s] = 1.0
        dist = [-1] * n
        dist[s] = 0
        Q = deque([s])
        while Q:
            v = Q.popleft()
            S.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    Q.append(w)
                    dist[w] = dist[v] + 1
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    P[w].append(v)
        delta = np.zeros(n, dtype=float)
        while S:
            w = S.pop()
            for v in P[w]:
                delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]
    cb /= 2.0  # undirected
    return cb

def harmonic_closeness(adj):
    n = len(adj)
    hc = np.zeros(n, dtype=float)
    for s in range(n):
        dist = [-1] * n
        dist[s] = 0
        Q = deque([s])
        total = 0.0
        while Q:
            v = Q.popleft()
            for w in adj[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    total += 1.0 / dist[w]
                    Q.append(w)
        hc[s] = total / max(1, n - 1)
    return hc
