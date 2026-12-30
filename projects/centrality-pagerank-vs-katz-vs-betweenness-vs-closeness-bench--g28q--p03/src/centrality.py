from collections import deque
import numpy as np
from scipy.sparse import csr_matrix

def _to_simple_csr(adj):
    n = len(adj)
    rows, cols = [], []
    for u in range(n):
        seen = set()
        for v in adj[u]:
            if v != u and v not in seen:
                seen.add(v)
                rows.append(u)
                cols.append(v)
    data = np.ones(len(rows), dtype=float)
    return csr_matrix((data, (rows, cols)), shape=(n, n))

def pagerank(adj, d=0.85, max_iter=200, tol=1e-10):
    n = len(adj)
    if n == 0:
        return np.array([], dtype=float)
    A = _to_simple_csr(adj)
    deg = np.asarray(A.sum(axis=1)).ravel()
    inv_deg = np.where(deg > 0, 1.0 / np.maximum(deg, 1.0), 0.0)
    AT = A.T.tocsr()
    r = np.full(n, 1.0 / n, dtype=float)
    dangling_mask = (deg == 0)
    for _ in range(max_iter):
        dangling_sum = float(np.sum(r[dangling_mask])) if np.any(dangling_mask) else 0.0
        new_r = (1.0 - d) / n + d * (AT @ (r * inv_deg) + dangling_sum / n)
        if np.sum(np.abs(new_r - r)) < tol:
            r = new_r
            break
        r = new_r
    return r

def katz_centrality(adj, alpha=None, beta=1.0, max_iter=200, tol=1e-10, normalized=True):
    n = len(adj)
    if n == 0:
        return np.array([], dtype=float)
    A = _to_simple_csr(adj)
    if alpha is None:
        max_deg = int(np.max(A.sum(axis=1))) if n > 0 else 1
        alpha = 0.85 / max(1, max_deg)
    AT = A.T.tocsr()
    # Solve exact fixed point c = alpha * A^T c + beta * 1 WITHOUT per-step renormalization!
    c = np.full(n, beta, dtype=float)
    for _ in range(max_iter):
        new_c = alpha * (AT @ c) + beta
        if np.linalg.norm(new_c - c, ord=np.inf) < tol:
            c = new_c
            break
        c = new_c
    if normalized:
        norm = np.linalg.norm(c)
        if norm > 0:
            c = c / norm
    return c

def brandes_betweenness(adj, directed=False, normalized=True):
    n = len(adj)
    if n == 0:
        return np.array([], dtype=float)
    simple = [list(dict.fromkeys(v for v in adj[u] if v != u)) for u in range(n)]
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
            for w in simple[v]:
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
    if not directed:
        cb /= 2.0
    if normalized and n > 2:
        denom = (n - 1) * (n - 2) if directed else (n - 1) * (n - 2) / 2.0
        cb /= denom
    return cb

def harmonic_closeness(adj):
    n = len(adj)
    if n == 0:
        return np.array([], dtype=float)
    simple = [list(dict.fromkeys(v for v in adj[u] if v != u)) for u in range(n)]
    hc = np.zeros(n, dtype=float)
    for s in range(n):
        dist = [-1] * n
        dist[s] = 0
        Q = deque([s])
        total = 0.0
        while Q:
            v = Q.popleft()
            for w in simple[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    total += 1.0 / dist[w]
                    Q.append(w)
        hc[s] = total / max(1, n - 1)
    return hc
