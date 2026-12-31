"""Sparse SPD matrix ordering algorithms: Natural, RCM, Minimum Degree (AMD-style), Spectral Fiedler.

Evaluates exact symbolic Cholesky fill-in nnz(L), bandwidth, and envelope/profile.
"""
from __future__ import annotations
from collections import deque
import time
from typing import Dict, List, Set, Tuple
import numpy as np


def adj_from_edges(n: int, edges: List[Tuple[int, int]]) -> List[Set[int]]:
    adj: List[Set[int]] = [set() for _ in range(n)]
    for u, v in edges:
        if u != v:
            adj[u].add(v)
            adj[v].add(u)
    return adj


def order_natural(adj: List[Set[int]]) -> List[int]:
    return list(range(len(adj)))


def _pseudo_peripheral_start(adj: List[Set[int]], comp: List[int]) -> int:
    start = min(comp, key=lambda u: (len(adj[u]), u))
    for _ in range(4):
        dist = {start: 0}
        q = deque([start])
        farthest = start
        while q:
            u = q.popleft()
            farthest = u
            for v in adj[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    q.append(v)
        max_d = dist[farthest]
        candidates = [u for u, d in dist.items() if d == max_d]
        nxt = min(candidates, key=lambda u: (len(adj[u]), u))
        if nxt == start:
            break
        start = nxt
    return start


def order_rcm(adj: List[Set[int]]) -> List[int]:
    n = len(adj)
    visited = [False] * n
    perm: List[int] = []
    for i in range(n):
        if visited[i]:
            continue
        # Discover connected component
        comp = []
        q = deque([i])
        seen_c = {i}
        while q:
            u = q.popleft()
            comp.append(u)
            for v in adj[u]:
                if v not in seen_c:
                    seen_c.add(v)
                    q.append(v)
        root = _pseudo_peripheral_start(adj, comp)
        cm = []
        visited[root] = True
        q = deque([root])
        while q:
            u = q.popleft()
            cm.append(u)
            nbrs = sorted([v for v in adj[u] if not visited[v]], key=lambda v: (len(adj[v]), v))
            for v in nbrs:
                visited[v] = True
                q.append(v)
        cm.reverse()
        perm.extend(cm)
    return perm


def order_min_degree(adj: List[Set[int]]) -> List[int]:
    """Minimum Degree (AMD-style elimination graph) ordering."""
    n = len(adj)
    g = [set(nbrs) for nbrs in adj]
    alive = set(range(n))
    perm: List[int] = []
    for _ in range(n):
        u = min(alive, key=lambda v: (len(g[v]), v))
        perm.append(u)
        alive.remove(u)
        nbrs = list(g[u])
        for v in nbrs:
            g[v].discard(u)
        for idx_a in range(len(nbrs)):
            va = nbrs[idx_a]
            for idx_b in range(idx_a + 1, len(nbrs)):
                vb = nbrs[idx_b]
                g[va].add(vb)
                g[vb].add(va)
        g[u].clear()
    return perm


def order_fiedler(adj: List[Set[int]]) -> List[int]:
    """Spectral Fiedler ordering via second-smallest Laplacian eigenvector per component."""
    n = len(adj)
    visited = [False] * n
    perm: List[int] = []
    for i in range(n):
        if visited[i]:
            continue
        comp = []
        q = deque([i])
        visited[i] = True
        while q:
            u = q.popleft()
            comp.append(u)
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    q.append(v)
        k = len(comp)
        if k <= 2:
            perm.extend(sorted(comp))
            continue
        loc = {u: idx for idx, u in enumerate(comp)}
        L = np.zeros((k, k), dtype=np.float64)
        for u in comp:
            iu = loc[u]
            L[iu, iu] = float(len(adj[u]))
            for v in adj[u]:
                L[iu, loc[v]] = -1.0
        _, vecs = np.linalg.eigh(L)
        fiedler = vecs[:, 1]
        order = np.argsort(fiedler, kind="mergesort")
        perm.extend(comp[idx] for idx in order)
    return perm


def evaluate_ordering(adj: List[Set[int]], perm: List[int]) -> Dict[str, float]:
    """Compute bandwidth, envelope/profile, and exact symbolic Cholesky nnz(L)."""
    n = len(adj)
    assert len(perm) == n and len(set(perm)) == n
    inv = [0] * n
    for new_i, old_i in enumerate(perm):
        inv[old_i] = new_i

    # Build permuted adjacency
    p_adj: List[Set[int]] = [set() for _ in range(n)]
    orig_tril_nnz = n
    bandwidth = 0
    envelope = 0
    for old_u in range(n):
        u = inv[old_u]
        min_nbr = u
        for old_v in adj[old_u]:
            v = inv[old_v]
            p_adj[u].add(v)
            if v < u:
                orig_tril_nnz += 1
                if u - v > bandwidth:
                    bandwidth = u - v
                if v < min_nbr:
                    min_nbr = v
        envelope += (u - min_nbr)

    # Exact symbolic Cholesky elimination
    elim = [set(s) for s in p_adj]
    chol_nnz = n
    for k in range(n):
        hi = sorted(v for v in elim[k] if v > k)
        chol_nnz += len(hi)
        for i_idx in range(len(hi)):
            u = hi[i_idx]
            for j_idx in range(i_idx + 1, len(hi)):
                v = hi[j_idx]
                elim[u].add(v)
                elim[v].add(u)

    fill_ratio = chol_nnz / float(orig_tril_nnz)
    return {
        "bandwidth": int(bandwidth),
        "envelope": int(envelope),
        "orig_tril_nnz": int(orig_tril_nnz),
        "chol_nnz": int(chol_nnz),
        "fill_ratio": round(fill_ratio, 4),
    }


def graph_grid_chords(m: int, chords: int, seed: int) -> List[Set[int]]:
    rng = np.random.default_rng(seed)
    n = m * m
    edges = []
    for r in range(m):
        for c in range(m):
            u = r * m + c
            if c + 1 < m:
                edges.append((u, u + 1))
            if r + 1 < m:
                edges.append((u, u + m))
    for _ in range(chords):
        u, v = int(rng.integers(0, n)), int(rng.integers(0, n))
        if u != v:
            edges.append((u, v))
    # Randomly permute input labels so Natural ordering is non-trivial
    p = rng.permutation(n)
    edges = [(int(p[u]), int(p[v])) for u, v in edges]
    return adj_from_edges(n, edges)


def graph_3d_lattice(a: int, b: int, c: int, seed: int) -> List[Set[int]]:
    rng = np.random.default_rng(seed)
    n = a * b * c
    edges = []
    for x in range(a):
        for y in range(b):
            for z in range(c):
                u = (x * b + y) * c + z
                if x + 1 < a:
                    edges.append((u, ((x + 1) * b + y) * c + z))
                if y + 1 < b:
                    edges.append((u, (x * b + (y + 1)) * c + z))
                if z + 1 < c:
                    edges.append((u, (x * b + y) * c + (z + 1)))
    p = rng.permutation(n)
    edges = [(int(p[u]), int(p[v])) for u, v in edges]
    return adj_from_edges(n, edges)


def graph_scale_free_ba(n: int, m_attach: int, seed: int) -> List[Set[int]]:
    rng = np.random.default_rng(seed)
    edges = []
    deg = np.zeros(n, dtype=np.float64)
    for u in range(m_attach + 1):
        for v in range(u + 1, m_attach + 1):
            edges.append((u, v))
            deg[u] += 1
            deg[v] += 1
    for u in range(m_attach + 1, n):
        probs = deg[:u] / deg[:u].sum()
        targets = rng.choice(u, size=m_attach, replace=False, p=probs)
        for v in targets:
            edges.append((u, int(v)))
            deg[u] += 1
            deg[int(v)] += 1
    p = rng.permutation(n)
    edges = [(int(p[u]), int(p[v])) for u, v in edges]
    return adj_from_edges(n, edges)


def graph_random_geometric(n: int, radius: float, seed: int) -> List[Set[int]]:
    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2))
    edges = []
    r2 = radius * radius
    for i in range(n):
        d2 = np.sum((pts[i + 1:] - pts[i]) ** 2, axis=1)
        js = np.where(d2 <= r2)[0] + i + 1
        for j in js:
            edges.append((i, int(j)))
    return adj_from_edges(n, edges)
