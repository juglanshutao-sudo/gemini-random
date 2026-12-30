"""Global Minimum Cut algorithms: Stoer-Wagner, Karger, Karger-Stein, Repeated s-t Max-Flow."""
from __future__ import annotations

import math
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow


def stoer_wagner(adj: np.ndarray) -> float:
    """Exact global minimum cut on undirected non-negative weighted graph (O(V^3))."""
    n = adj.shape[0]
    if n < 2:
        raise ValueError("Graph must have at least 2 vertices")
    W = adj.astype(np.float64).copy()
    active = list(range(n))
    best = float("inf")
    while len(active) > 1:
        k = len(active)
        in_a = [False] * k
        weights = np.zeros(k, dtype=np.float64)
        prev = -1
        last = -1
        for step in range(k):
            # Pick active vertex with max weight to A
            sel = -1
            max_w = -1.0
            for idx in range(k):
                if not in_a[idx] and weights[idx] > max_w:
                    max_w = weights[idx]
                    sel = idx
            in_a[sel] = True
            if step == k - 1:
                best = min(best, float(weights[sel]))
                # Merge active[last] and active[sel]
                u = active[last]
                v = active[sel]
                W[u, :] += W[v, :]
                W[:, u] += W[:, v]
                W[u, u] = 0.0
                active.pop(sel)
            else:
                prev = last
                last = sel
                v_node = active[sel]
                for idx in range(k):
                    if not in_a[idx]:
                        weights[idx] += W[v_node, active[idx]]
    return best


def _contract_to(W: np.ndarray, active: list[int], target_k: int, rng: np.random.Generator) -> tuple[np.ndarray, list[int]]:
    W = W.copy()
    active = list(active)
    while len(active) > target_k:
        sub = W[np.ix_(active, active)]
        # Sample upper-triangular edge proportional to weight
        tri_u, tri_v = np.triu_indices(len(active), k=1)
        ew = sub[tri_u, tri_v]
        total = float(ew.sum())
        if total <= 0.0:
            break
        r = rng.random() * total
        idx = int(np.searchsorted(np.cumsum(ew), r))
        idx = min(idx, len(ew) - 1)
        i_loc, j_loc = int(tri_u[idx]), int(tri_v[idx])
        u, v = active[i_loc], active[j_loc]
        W[u, :] += W[v, :]
        W[:, u] += W[:, v]
        W[u, u] = 0.0
        active.pop(j_loc)
    return W, active


def karger_mincut(adj: np.ndarray, trials: int, rng: np.random.Generator) -> float:
    n = adj.shape[0]
    best = float("inf")
    init_active = list(range(n))
    for _ in range(trials):
        W2, act = _contract_to(adj.astype(np.float64), init_active, 2, rng)
        if len(act) == 2:
            best = min(best, float(W2[act[0], act[1]]))
    return best


def _karger_stein_rec(W: np.ndarray, active: list[int], rng: np.random.Generator) -> float:
    k = len(active)
    if k <= 6:
        sub = W[np.ix_(active, active)]
        return stoer_wagner(sub)
    t = max(2, int(math.ceil(1.0 + k / math.sqrt(2.0))))
    W1, act1 = _contract_to(W, active, t, rng)
    W2, act2 = _contract_to(W, active, t, rng)
    return min(_karger_stein_rec(W1, act1, rng), _karger_stein_rec(W2, act2, rng))


def karger_stein_mincut(adj: np.ndarray, trials: int, rng: np.random.Generator) -> float:
    n = adj.shape[0]
    init_active = list(range(n))
    best = float("inf")
    for _ in range(trials):
        best = min(best, _karger_stein_rec(adj.astype(np.float64), init_active, rng))
    return best


def repeated_maxflow_mincut(adj: np.ndarray) -> float:
    """Exact global min-cut via n-1 calls to SciPy integer maximum_flow (source=0, sink=1..n-1)."""
    n = adj.shape[0]
    int_adj = np.rint(adj).astype(np.int64)
    graph = csr_matrix(int_adj)
    best = float("inf")
    for t in range(1, n):
        res = maximum_flow(graph, 0, t)
        best = min(best, float(res.flow_value))
    return best


def make_planted_bridge_graph(n: int, rng: np.random.Generator, dense: bool = False) -> tuple[np.ndarray, float]:
    """Two connected clusters linked by a planted light bridge of known weight."""
    half = n // 2
    W = np.zeros((n, n), dtype=np.float64)
    p = 0.75 if dense else min(0.8, 5.0 / max(half, 1))
    for cluster in [range(0, half), range(half, n)]:
        nodes = list(cluster)
        # Ensure cluster connectivity with heavy spanning path
        for i in range(len(nodes) - 1):
            w = float(rng.integers(8, 16))
            W[nodes[i], nodes[i + 1]] = W[nodes[i + 1], nodes[i]] = w
        for i in range(len(nodes)):
            for j in range(i + 2, len(nodes)):
                if rng.random() < p:
                    w = float(rng.integers(4, 12))
                    W[nodes[i], nodes[j]] = W[nodes[j], nodes[i]] = w
    # Plant 2 bridge edges with total weight 5.0
    W[0, half] = W[half, 0] = 2.0
    W[half - 1, n - 1] = W[n - 1, half - 1] = 3.0
    return W, 5.0
