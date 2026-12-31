"""Density-Based Clustering: DBSCAN, OPTICS Reachability Ordering, and Mean-Shift."""
from __future__ import annotations
import heapq, math
import numpy as np


def _pairwise_dist(X: np.ndarray) -> np.ndarray:
    return np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2)


def dbscan(X: np.ndarray, eps: float = 0.6, min_pts: int = 4) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) == 0 or not np.all(np.isfinite(X)):
        raise ValueError("X must be non-empty finite 2D array")
    if eps <= 0 or min_pts < 1:
        raise ValueError("eps > 0 and min_pts >= 1 required")
    D = _pairwise_dist(X)
    n = len(X)
    labels = np.full(n, -1, dtype=int)
    visited = np.zeros(n, dtype=bool)
    cid = 0
    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        nbrs = list(np.where(D[i] <= eps)[0])
        if len(nbrs) < min_pts:
            continue
        labels[i] = cid
        queue = list(nbrs)
        k = 0
        while k < len(queue):
            q = queue[k]; k += 1
            if not visited[q]:
                visited[q] = True
                qn = list(np.where(D[q] <= eps)[0])
                if len(qn) >= min_pts:
                    queue.extend(qn)
            if labels[q] == -1:
                labels[q] = cid
        cid += 1
    return labels


def optics_ordering(X: np.ndarray, eps: float = 2.0, min_pts: int = 4) -> tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) == 0 or not np.all(np.isfinite(X)):
        raise ValueError("X must be non-empty finite 2D array")
    D = _pairwise_dist(X)
    n = len(X)
    processed = np.zeros(n, dtype=bool)
    reach = np.full(n, np.inf)
    order = []
    for i in range(n):
        if processed[i]:
            continue
        pq = [(0.0, i)]
        while pq:
            rdist, p = heapq.heappop(pq)
            if processed[p]:
                continue
            processed[p] = True
            order.append(p)
            nbrs = np.where(D[p] <= eps)[0]
            if len(nbrs) >= min_pts:
                core_d = float(np.sort(D[p, nbrs])[min_pts - 1])
                for o in nbrs:
                    if not processed[o]:
                        nd = max(core_d, float(D[p, o]))
                        if nd < reach[o]:
                            reach[o] = nd
                            heapq.heappush(pq, (nd, int(o)))
    return np.asarray(order, dtype=int), reach


def mean_shift(X: np.ndarray, bandwidth: float = 1.0, max_iter: int = 40, tol: float = 1e-3) -> tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) == 0 or not np.all(np.isfinite(X)):
        raise ValueError("X must be non-empty finite 2D array")
    if bandwidth <= 0:
        raise ValueError("bandwidth must be > 0")
    pts = X.copy()
    inv_2h2 = 0.5 / (bandwidth * bandwidth)
    for _ in range(max_iter):
        d2 = np.sum((pts[:, None, :] - X[None, :, :]) ** 2, axis=2)
        w = np.exp(-d2 * inv_2h2)
        nxt = (w @ X) / np.maximum(np.sum(w, axis=1, keepdims=True), 1e-12)
        if float(np.max(np.linalg.norm(nxt - pts, axis=1))) < tol:
            pts = nxt
            break
        pts = nxt
    modes = []
    labels = np.empty(len(X), dtype=int)
    for i, p in enumerate(pts):
        found = -1
        for mi, m in enumerate(modes):
            if float(np.linalg.norm(p - m)) < 0.5 * bandwidth:
                found = mi; break
        if found == -1:
            found = len(modes); modes.append(p)
        labels[i] = found
    return np.asarray(modes), labels
