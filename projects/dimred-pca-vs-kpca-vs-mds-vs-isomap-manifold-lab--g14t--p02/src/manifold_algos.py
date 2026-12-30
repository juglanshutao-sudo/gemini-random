"""From-scratch PCA, RBF Kernel PCA, Classical MDS, and Isomap with Trustworthiness/Continuity metrics."""

import heapq
import math
from typing import Tuple

import numpy as np


def pairwise_sq_dists(X: np.ndarray) -> np.ndarray:
    sq = np.sum(X * X, axis=1, keepdims=True)
    D2 = sq + sq.T - 2.0 * (X @ X.T)
    return np.maximum(D2, 0.0)


def pca_svd(X: np.ndarray, n_components: int = 2) -> np.ndarray:
    Xc = X - np.mean(X, axis=0, keepdims=True)
    U, S, _ = np.linalg.svd(Xc, full_matrices=False)
    return U[:, :n_components] * S[:n_components]


def classical_mds_from_dist(D: np.ndarray, n_components: int = 2) -> np.ndarray:
    n = D.shape[0]
    D2 = D * D
    row_mean = np.mean(D2, axis=1, keepdims=True)
    col_mean = np.mean(D2, axis=0, keepdims=True)
    grand_mean = np.mean(D2)
    B = -0.5 * (D2 - row_mean - col_mean + grand_mean)
    eigvals, eigvecs = np.linalg.eigh(B)
    idx = np.argsort(eigvals)[::-1][:n_components]
    vals = np.maximum(eigvals[idx], 0.0)
    vecs = eigvecs[:, idx]
    return vecs * np.sqrt(vals)


def classical_mds(X: np.ndarray, n_components: int = 2) -> np.ndarray:
    D = np.sqrt(pairwise_sq_dists(X))
    return classical_mds_from_dist(D, n_components=n_components)


def kernel_pca_rbf(X: np.ndarray, n_components: int = 2, gamma: float = None) -> np.ndarray:
    D2 = pairwise_sq_dists(X)
    if gamma is None:
        # Unsupervised median heuristic
        tri = D2[np.triu_indices(D2.shape[0], k=1)]
        med = float(np.median(tri[tri > 0])) if np.any(tri > 0) else 1.0
        gamma = 1.0 / max(med, 1e-12)
    K = np.exp(-gamma * D2)
    row_mean = np.mean(K, axis=1, keepdims=True)
    col_mean = np.mean(K, axis=0, keepdims=True)
    grand_mean = np.mean(K)
    Kc = K - row_mean - col_mean + grand_mean
    eigvals, eigvecs = np.linalg.eigh(Kc)
    idx = np.argsort(eigvals)[::-1][:n_components]
    vals = np.maximum(eigvals[idx], 0.0)
    return eigvecs[:, idx] * np.sqrt(vals)


def isomap(X: np.ndarray, n_components: int = 2, n_neighbors: int = 10) -> np.ndarray:
    n = X.shape[0]
    D = np.sqrt(pairwise_sq_dists(X))
    adj = [[] for _ in range(n)]
    k = min(n_neighbors, n - 1)
    for i in range(n):
        nbrs = np.argpartition(D[i], k + 1)[: k + 1]
        for j in nbrs:
            if j != i:
                w = float(D[i, j])
                adj[i].append((j, w))
                adj[j].append((i, w))

    # Deduplicate adjacency lists keeping min weight
    adj_clean = []
    for i in range(n):
        best = {}
        for j, w in adj[i]:
            if j not in best or w < best[j]:
                best[j] = w
        adj_clean.append(list(best.items()))

    # All-pairs shortest path via Dijkstra
    geo = np.full((n, n), np.inf, dtype=np.float64)
    for src in range(n):
        dist = [math.inf] * n
        dist[src] = 0.0
        pq = [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in adj_clean[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        geo[src] = dist

    # Handle disconnected components gracefully via finite fallback
    finite = geo[np.isfinite(geo)]
    fallback = float(np.max(finite)) * 1.5 if finite.size > 0 else 1.0
    geo = np.where(np.isfinite(geo), geo, fallback)
    geo = 0.5 * (geo + geo.T)
    return classical_mds_from_dist(geo, n_components=n_components)


def trustworthiness_continuity(X_high: np.ndarray, Z_low: np.ndarray, k: int = 10) -> Tuple[float, float]:
    """Venna & Kaski (2001) Trustworthiness T(k) and Continuity C(k) in [0, 1]."""
    n = X_high.shape[0]
    k = min(k, (n - 1) // 2)
    Dh = pairwise_sq_dists(X_high)
    Dl = pairwise_sq_dists(Z_low)

    rank_h = np.argsort(np.argsort(Dh, axis=1), axis=1)
    rank_l = np.argsort(np.argsort(Dl, axis=1), axis=1)

    t_pen = 0.0
    c_pen = 0.0
    for i in range(n):
        nh = set(np.where((rank_h[i] >= 1) & (rank_h[i] <= k))[0])
        nl = set(np.where((rank_l[i] >= 1) & (rank_l[i] <= k))[0])
        for j in nl - nh:
            t_pen += rank_h[i, j] - k
        for j in nh - nl:
            c_pen += rank_l[i, j] - k

    denom = n * k * (2.0 * n - 3.0 * k - 1.0)
    T = 1.0 - (2.0 / denom) * t_pen
    C = 1.0 - (2.0 / denom) * c_pen
    return float(max(0.0, min(1.0, T))), float(max(0.0, min(1.0, C)))


def generate_manifold(name: str, n: int = 240, seed: int = 0) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    if name == "linear_subspace":
        u = rng.uniform(-2.0, 2.0, n)
        v = rng.uniform(-2.0, 2.0, n)
        A = np.array([[1.0, 0.3], [-0.4, 1.2], [0.7, -0.8], [0.2, 0.5]])
        X = np.column_stack([u, v]) @ A.T + rng.normal(0, 0.05, (n, 4))
        return X, u
    if name == "swiss_roll":
        t = 1.5 * np.pi * (1.0 + 2.0 * rng.uniform(0, 1, n))
        h = 10.0 * rng.uniform(0, 1, n)
        X = np.column_stack([t * np.cos(t), h, t * np.sin(t)]) + rng.normal(0, 0.08, (n, 3))
        return X, t
    if name == "s_curve":
        t = 3.0 * np.pi * (rng.uniform(0, 1, n) - 0.5)
        h = 2.0 * rng.uniform(0, 1, n)
        X = np.column_stack([np.sin(t), h, np.sign(t) * (np.cos(t) - 1.0)]) + rng.normal(0, 0.04, (n, 3))
        return X, t
    if name == "noisy_helix":
        t = np.linspace(0, 4.0 * np.pi, n) + rng.normal(0, 0.02, n)
        r = 1.5 + 0.3 * np.sin(3.0 * t)
        X = np.column_stack([r * np.cos(t), r * np.sin(t), 0.35 * t]) + rng.normal(0, 0.05, (n, 3))
        return X, t
    raise ValueError(f"Unknown manifold: {name}")
