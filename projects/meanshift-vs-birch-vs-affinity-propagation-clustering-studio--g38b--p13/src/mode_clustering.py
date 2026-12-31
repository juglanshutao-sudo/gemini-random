import numpy as np
from scipy.spatial.distance import cdist


def _validate_X(X: np.ndarray) -> np.ndarray:
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0:
        raise ValueError("X must be a non-empty 2D array")
    if not np.all(np.isfinite(arr)):
        raise ValueError("X contains NaN or Inf")
    return arr


def make_multimodal_blobs(n_per_cluster: int = 35, seed: int = 42):
    rng = np.random.default_rng(seed)
    centers = np.array([[-2.2, -1.5], [2.0, -1.2], [0.2, 2.3]])
    xs, ys = [], []
    for cid, c in enumerate(centers):
        xs.append(c + rng.normal(0.0, 0.45, size=(n_per_cluster, 2)))
        ys.append(np.full(n_per_cluster, cid, dtype=int))
    return np.vstack(xs), np.concatenate(ys)


def mean_shift(X: np.ndarray, bandwidth: float = 1.2, max_iter: int = 40, tol: float = 1e-4) -> np.ndarray:
    if bandwidth <= 0 or max_iter <= 0:
        raise ValueError("bandwidth and max_iter must be > 0")
    X = _validate_X(X)
    shifted = X.copy()
    inv_2h2 = 1.0 / (2.0 * bandwidth * bandwidth)
    for _ in range(max_iter):
        D2 = cdist(shifted, X, metric="sqeuclidean")
        W = np.exp(-D2 * inv_2h2)
        nxt = (W @ X) / np.maximum(np.sum(W, axis=1, keepdims=True), 1e-12)
        if float(np.max(np.linalg.norm(nxt - shifted, axis=1))) < tol:
            shifted = nxt
            break
        shifted = nxt
    modes = []
    labels = np.empty(X.shape[0], dtype=int)
    for i, p in enumerate(shifted):
        assigned = -1
        for mid, m in enumerate(modes):
            if float(np.linalg.norm(p - m)) < bandwidth * 0.5:
                assigned = mid
                break
        if assigned == -1:
            assigned = len(modes)
            modes.append(p)
        labels[i] = assigned
    return labels


def birch_cf_cluster(X: np.ndarray, threshold: float = 1.5) -> np.ndarray:
    if threshold <= 0:
        raise ValueError("threshold must be > 0")
    X = _validate_X(X)
    cfs = []
    for x in X:
        best_i, best_d = -1, float("inf")
        for i, (n, ls, ss) in enumerate(cfs):
            d = float(np.linalg.norm(x - ls / n))
            if d < best_d:
                best_d, best_i = d, i
        if best_i != -1:
            n, ls, ss = cfs[best_i]
            n2, ls2, ss2 = n + 1, ls + x, ss + float(np.dot(x, x))
            radius = float(np.sqrt(max(ss2 / n2 - float(np.dot(ls2 / n2, ls2 / n2)), 0.0)))
            if radius <= threshold:
                cfs[best_i] = [n2, ls2, ss2]
                continue
        cfs.append([1, x.copy(), float(np.dot(x, x))])
    centers = np.array([ls / n for n, ls, _ in cfs])
    return np.argmin(cdist(X, centers), axis=1)


def affinity_propagation(X: np.ndarray, damping: float = 0.7, max_iter: int = 80) -> np.ndarray:
    if not (0.5 <= damping < 1.0) or max_iter <= 0:
        raise ValueError("damping must be in [0.5, 1.0) and max_iter > 0")
    X = _validate_X(X)
    n = X.shape[0]
    S = -cdist(X, X, metric="sqeuclidean")
    np.fill_diagonal(S, float(np.median(S)))
    R = np.zeros((n, n), dtype=np.float64)
    A = np.zeros((n, n), dtype=np.float64)
    idx = np.arange(n)
    for _ in range(max_iter):
        AS = A + S
        I1 = np.argmax(AS, axis=1)
        Y1 = AS[idx, I1]
        AS[idx, I1] = -np.inf
        Y2 = np.max(AS, axis=1)
        R_new = S - Y1[:, None]
        R_new[idx, I1] = S[idx, I1] - Y2
        R = damping * R + (1.0 - damping) * R_new

        Rp = np.maximum(R, 0.0)
        np.fill_diagonal(Rp, np.diag(R))
        col_sum = np.sum(Rp, axis=0)
        A_new = np.minimum(0.0, col_sum[None, :] - Rp)
        np.fill_diagonal(A_new, np.maximum(0.0, col_sum - np.diag(Rp)))
        A = damping * A + (1.0 - damping) * A_new

    exemplars = np.flatnonzero(np.diag(A + R) > 0)
    if exemplars.size == 0:
        return np.zeros(n, dtype=int)
    return np.argmax(S[:, exemplars], axis=1)
