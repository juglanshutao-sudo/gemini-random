from typing import Dict, List, Tuple
import numpy as np


def pairwise_euclidean(X: np.ndarray) -> np.ndarray:
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2))


def agglomerative_linkage(X: np.ndarray, method: str = "ward") -> np.ndarray:
    """V2 fix (R5 #13-15): validate 2D finite input and use canonical (dist, i, j) tie-breaking."""
    if method not in ("single", "complete", "average", "ward"):
        raise ValueError("method must be single|complete|average|ward")
    X = np.asarray(X, dtype=float)
    if X.ndim != 2:
        raise ValueError(f"X must be a 2D array (got ndim={X.ndim})")
    n = X.shape[0]
    if n < 2:
        raise ValueError("Need at least 2 samples")
    if not np.all(np.isfinite(X)):
        raise ValueError("X must contain only finite values (no NaN or Inf)")

    D = pairwise_euclidean(X)
    active: Dict[int, int] = {i: 1 for i in range(n)}
    dist: Dict[Tuple[int, int], float] = {}
    for i in range(n):
        for j in range(i + 1, n):
            dist[(i, j)] = float(D[i, j])

    Z = np.zeros((n - 1, 4), dtype=float)
    next_id = n
    for step in range(n - 1):
        (a, b) = min(dist.keys(), key=lambda p: (dist[p], p[0], p[1]))
        d_ab = dist[(a, b)]
        na, nb = active[a], active[b]
        n_new = na + nb
        Z[step] = [a, b, d_ab, n_new]
        del active[a]
        del active[b]

        others = list(active.keys())
        new_dists: Dict[int, float] = {}
        for k in others:
            nk = active[k]
            dak = dist.pop((min(a, k), max(a, k)))
            dbk = dist.pop((min(b, k), max(b, k)))
            if method == "single":
                d_new = min(dak, dbk)
            elif method == "complete":
                d_new = max(dak, dbk)
            elif method == "average":
                d_new = (na * dak + nb * dbk) / n_new
            else:
                val = ((na + nk) * dak * dak + (nb + nk) * dbk * dbk - nk * d_ab * d_ab) / (na + nb + nk)
                d_new = float(np.sqrt(max(0.0, val)))
            new_dists[k] = d_new
        dist.pop((a, b), None)
        active[next_id] = n_new
        for k, d_new in new_dists.items():
            dist[(min(k, next_id), max(k, next_id))] = d_new
        next_id += 1
    return Z


def cut_tree(Z: np.ndarray, k: int) -> List[int]:
    n = Z.shape[0] + 1
    if not (1 <= k <= n):
        raise ValueError("k must be in [1, n]")
    clusters: Dict[int, List[int]] = {i: [i] for i in range(n)}
    for step in range(n - k):
        a, b = int(Z[step, 0]), int(Z[step, 1])
        clusters[n + step] = clusters.pop(a) + clusters.pop(b)
    labels = [0] * n
    for cid, members in enumerate(clusters.values()):
        for idx in members:
            labels[idx] = cid
    return labels
