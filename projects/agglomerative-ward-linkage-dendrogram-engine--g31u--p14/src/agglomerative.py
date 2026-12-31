import numpy as np


def pairwise_euclidean(X: np.ndarray) -> np.ndarray:
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.maximum(0.0, np.sum(diff * diff, axis=-1)))


def agglomerative_linkage(X: np.ndarray, method: str = "ward") -> np.ndarray:
    """Lance-Williams hierarchical agglomerative clustering returning (n-1, 4) linkage matrix Z."""
    X = np.asarray(X, dtype=float)
    n = X.shape[0]
    if n < 2:
        raise ValueError("Need at least 2 observations")
    if method not in ("single", "complete", "average", "ward"):
        raise ValueError(f"Unsupported linkage method: {method}")

    D = pairwise_euclidean(X)
    active = {i: 1 for i in range(n)}
    # Store distances in dict for active cluster IDs
    dist = {(i, j): float(D[i, j]) for i in range(n) for j in range(i + 1, n)}
    Z = np.zeros((n - 1, 4), dtype=float)

    for step in range(n - 1):
        # Find closest active pair
        best_pair = min(dist.keys(), key=lambda p: dist[p])
        ci, cj = best_pair
        d_ij = dist[best_pair]
        ni, nj = active[ci], active[cj]
        new_id = n + step
        Z[step] = [ci, cj, d_ij, ni + nj]

        # Lance-Williams update for remaining clusters
        others = [k for k in active if k != ci and k != cj]
        for k in others:
            nk = active[k]
            d_ik = dist[(min(ci, k), max(ci, k))]
            d_jk = dist[(min(cj, k), max(cj, k))]
            if method == "single":
                d_new = min(d_ik, d_jk)
            elif method == "complete":
                d_new = max(d_ik, d_jk)
            elif method == "average":
                d_new = (ni * d_ik + nj * d_jk) / (ni + nj)
            else:  # ward
                tot = ni + nj + nk
                val = ((ni + nk) * d_ik * d_ik + (nj + nk) * d_jk * d_jk - nk * d_ij * d_ij) / tot
                d_new = float(np.sqrt(max(0.0, val)))
            dist[(min(k, new_id), max(k, new_id))] = d_new

        # Remove merged clusters
        for k in list(dist.keys()):
            if ci in k or cj in k:
                del dist[k]
        del active[ci]
        del active[cj]
        active[new_id] = ni + nj

    return Z


def cut_tree(Z: np.ndarray, n_clusters: int) -> np.ndarray:
    n = Z.shape[0] + 1
    if not (1 <= n_clusters <= n):
        raise ValueError("n_clusters must be in [1, n]")
    parent = {i: {i} for i in range(n)}
    for step in range(n - n_clusters):
        c1, c2 = int(Z[step, 0]), int(Z[step, 1])
        parent[n + step] = parent.pop(c1) | parent.pop(c2)
    labels = np.zeros(n, dtype=int)
    for lbl, members in enumerate(parent.values()):
        for idx in members:
            labels[idx] = lbl
    return labels


def cophenetic_correlation(X: np.ndarray, Z: np.ndarray) -> float:
    n = X.shape[0]
    D = pairwise_euclidean(X)
    C = np.zeros((n, n), dtype=float)
    members = {i: [i] for i in range(n)}
    for step in range(n - 1):
        c1, c2, h = int(Z[step, 0]), int(Z[step, 1]), float(Z[step, 2])
        for a in members[c1]:
            for b in members[c2]:
                C[a, b] = C[b, a] = h
        members[n + step] = members[c1] + members[c2]
    iu = np.triu_indices(n, k=1)
    d_vec, c_vec = D[iu], C[iu]
    if np.std(d_vec) < 1e-15 or np.std(c_vec) < 1e-15:
        return 1.0
    return float(np.corrcoef(d_vec, c_vec)[0, 1])
