"""Global Minimum Cut algorithms (V2): Stoer-Wagner, Karger, Pure Karger-Stein, Repeated MaxFlow."""
from __future__ import annotations

import math
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_flow


def stoer_wagner(adj: np.ndarray) -> float:
    """Exact global minimum cut on undirected non-negative weighted graph."""
    n = adj.shape[0]
    if n < 2:
        raise ValueError("Graph must have at least 2 vertices")
    if np.any(adj < 0.0):
        raise ValueError("Edge weights must be non-negative")
    W = adj.astype(np.float64).copy()
    active = list(range(n))
    best = float("inf")
    while len(active) > 1:
        k = len(active)
        in_a = [False] * k
        weights = np.zeros(k, dtype=np.float64)
        last = -1
        for step in range(k):
            sel = -1
            max_w = -1.0
            for idx in range(k):
                if not in_a[idx] and weights[idx] > max_w:
                    max_w = weights[idx]
                    sel = idx
            in_a[sel] = True
            if step == k - 1:
                best = min(best, float(weights[sel]))
                u = active[last]
                v = active[sel]
                W[u, :] += W[v, :]
                W[:, u] += W[:, v]
                W[u, u] = 0.0
                active.pop(sel)
            else:
                last = sel
                v_node = active[sel]
                for idx in range(k):
                    if not in_a[idx]:
                        weights[idx] += W[v_node, active[idx]]
    return best


def _contract_to(W: np.ndarray, active: list[int], target_k: int, rng: np.random.Generator) -> tuple[np.ndarray, list[int], bool]:
    """Contract graph down to target_k vertices using O(V) degree-weighted sampling per step.
    Returns (W, active, disconnected_flag)."""
    W = W.copy()
    active = list(active)
    while len(active) > target_k:
        sub = W[np.ix_(active, active)]
        deg = sub.sum(axis=1)
        total = float(deg.sum())
        if total <= 0.0:
            return W, active, True
        # Sample u proportional to degree, then v proportional to W[u, v] (O(k) per contraction!)
        r_u = rng.random() * total
        i_loc = int(np.searchsorted(np.cumsum(deg), r_u, side="right"))
        i_loc = min(i_loc, len(active) - 1)
        row_w = sub[i_loc]
        row_sum = float(row_w.sum())
        if row_sum <= 0.0:
            return W, active, True
        r_v = rng.random() * row_sum
        j_loc = int(np.searchsorted(np.cumsum(row_w), r_v, side="right"))
        j_loc = min(j_loc, len(active) - 1)
        if i_loc == j_loc:
            nz = np.flatnonzero(row_w > 0.0)
            if len(nz) == 0:
                return W, active, True
            j_loc = int(nz[0])
        u, v = active[i_loc], active[j_loc]
        W[u, :] += W[v, :]
        W[:, u] += W[:, v]
        W[u, u] = 0.0
        active.pop(j_loc)
    return W, active, False


def karger_mincut(adj: np.ndarray, trials: int, rng: np.random.Generator) -> float:
    n = adj.shape[0]
    if n < 2:
        raise ValueError("Graph must have at least 2 vertices")
    best = float("inf")
    init_active = list(range(n))
    for _ in range(trials):
        W2, act, disc = _contract_to(adj.astype(np.float64), init_active, 2, rng)
        if disc:
            return 0.0
        best = min(best, float(W2[act[0], act[1]]))
    return best


def _karger_stein_rec(W: np.ndarray, active: list[int], rng: np.random.Generator) -> float:
    """Pure randomized Karger-Stein (base case contracts to k=2 with 2 trials, no Stoer-Wagner shortcut)."""
    k = len(active)
    if k <= 6:
        best = float("inf")
        for _ in range(2):
            W2, act, disc = _contract_to(W, active, 2, rng)
            if disc:
                return 0.0
            best = min(best, float(W2[act[0], act[1]]))
        return best
    t = min(k - 1, max(2, int(math.ceil(1.0 + k / math.sqrt(2.0)))))
    W1, act1, d1 = _contract_to(W, active, t, rng)
    if d1:
        return 0.0
    W2, act2, d2 = _contract_to(W, active, t, rng)
    if d2:
        return 0.0
    return min(_karger_stein_rec(W1, act1, rng), _karger_stein_rec(W2, act2, rng))


def karger_stein_mincut(adj: np.ndarray, trials: int, rng: np.random.Generator) -> float:
    n = adj.shape[0]
    if n < 2:
        raise ValueError("Graph must have at least 2 vertices")
    init_active = list(range(n))
    best = float("inf")
    for _ in range(trials):
        best = min(best, _karger_stein_rec(adj.astype(np.float64), init_active, rng))
    return best


def repeated_maxflow_mincut(adj: np.ndarray) -> float:
    """Exact global min-cut via n-1 calls to SciPy integer maximum_flow."""
    n = adj.shape[0]
    if n < 2:
        raise ValueError("Graph must have at least 2 vertices")
    if not np.allclose(adj, np.rint(adj), atol=1e-9):
        raise ValueError("repeated_maxflow_mincut requires integer edge weights")
    int_adj = np.rint(adj).astype(np.int64)
    graph = csr_matrix(int_adj)
    best = float("inf")
    for t in range(1, n):
        res = maximum_flow(graph, 0, t)
        best = min(best, float(res.flow_value))
    return best


def make_planted_bridge_graph(n: int, rng: np.random.Generator, dense: bool = False, hard_bridge: bool = False) -> tuple[np.ndarray, float]:
    if n < 4:
        raise ValueError("n must be >= 4 for distinct 2-edge bridge")
    half = n // 2
    W = np.zeros((n, n), dtype=np.float64)
    p = 0.75 if dense else min(0.8, 5.0 / max(half, 1))
    for cluster in [range(0, half), range(half, n)]:
        nodes = list(cluster)
        for i in range(len(nodes) - 1):
            w = float(rng.integers(2, 4) if hard_bridge else rng.integers(8, 16))
            W[nodes[i], nodes[i + 1]] = W[nodes[i + 1], nodes[i]] = w
        for i in range(len(nodes)):
            for j in range(i + 2, len(nodes)):
                if rng.random() < p:
                    w = float(rng.integers(1, 3) if hard_bridge else rng.integers(4, 12))
                    W[nodes[i], nodes[j]] = W[nodes[j], nodes[i]] = w
    if hard_bridge:
        # Harder near-balanced bridge so flat Karger vs Karger-Stein separate cleanly
        W[0, half] = W[half, 0] = 2.0
        W[half - 1, n - 1] = W[n - 1, half - 1] = 2.0
        return W, stoer_wagner(W)
    W[0, half] = W[half, 0] = 2.0
    W[half - 1, n - 1] = W[n - 1, half - 1] = 3.0
    return W, 5.0
