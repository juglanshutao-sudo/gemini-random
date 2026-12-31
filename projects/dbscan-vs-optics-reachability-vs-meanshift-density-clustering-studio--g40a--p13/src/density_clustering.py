import math
import numpy as np


def _validate_X(X):
    arr = np.asarray(X)
    if arr.dtype == bool:
        raise ValueError("X must not have boolean dtype")
    arr = np.asarray(arr, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0 or not np.isfinite(arr).all():
        raise ValueError("X must be a non-empty 2D finite array with >= 1 feature")
    return arr


def _validate_pos_float(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0.0:
        raise ValueError(f"{name} must be a positive finite float")


def _validate_pos_int(x, name):
    if isinstance(x, bool) or not isinstance(x, int) or x < 1:
        raise ValueError(f"{name} must be an integer >= 1")


def _pairwise_dist(X):
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2))


def dbscan(X, eps=0.5, min_pts=4):
    X = _validate_X(X)
    _validate_pos_float(eps, "eps")
    _validate_pos_int(min_pts, "min_pts")
    D = _pairwise_dist(X)
    n = len(X)
    labels = [-2] * n
    cid = 0
    for i in range(n):
        if labels[i] != -2:
            continue
        nbrs = [j for j in range(n) if D[i, j] <= eps]
        if len(nbrs) < min_pts:
            labels[i] = -1
            continue
        labels[i] = cid
        queue = list(nbrs)
        idx = 0
        while idx < len(queue):
            q = queue[idx]; idx += 1
            if labels[q] == -1:
                labels[q] = cid
            if labels[q] != -2:
                continue
            labels[q] = cid
            qnbrs = [j for j in range(n) if D[q, j] <= eps]
            if len(qnbrs) >= min_pts:
                queue.extend(qnbrs)
        cid += 1
    return labels


def optics_ordering(X, eps=2.0, min_pts=4):
    X = _validate_X(X)
    _validate_pos_float(eps, "eps")
    _validate_pos_int(min_pts, "min_pts")
    D = _pairwise_dist(X)
    n = len(X)
    processed = [False] * n
    reach = [float("inf")] * n
    order = []

    def core_dist(i):
        nbrs = sorted(D[i, j] for j in range(n) if D[i, j] <= eps)
        return float(nbrs[min_pts - 1]) if len(nbrs) >= min_pts else float("inf")

    for i in range(n):
        if processed[i]:
            continue
        seeds = [i]
        while seeds:
            seeds.sort(key=lambda idx: reach[idx])
            p = seeds.pop(0)
            if processed[p]:
                continue
            processed[p] = True
            order.append(p)
            cd = core_dist(p)
            if cd < float("inf"):
                for q in range(n):
                    if not processed[q] and D[p, q] <= eps:
                        nr = max(cd, float(D[p, q]))
                        if nr < reach[q]:
                            reach[q] = nr
                            if q not in seeds:
                                seeds.append(q)
    return order, [reach[i] for i in order]


def mean_shift(X, bandwidth=1.0, max_iter=50, tol=1e-4):
    X = _validate_X(X)
    _validate_pos_float(bandwidth, "bandwidth")
    _validate_pos_int(max_iter, "max_iter")
    _validate_pos_float(tol, "tol")
    pts = X.copy()
    inv_2h2 = 1.0 / (2.0 * bandwidth * bandwidth)
    for _ in range(max_iter):
        diff = pts[:, None, :] - X[None, :, :]
        d2 = np.sum(diff * diff, axis=2)
        w = np.exp(-d2 * inv_2h2)
        nxt = (w @ X) / np.sum(w, axis=1, keepdims=True)
        if float(np.max(np.linalg.norm(nxt - pts, axis=1))) < tol:
            pts = nxt
            break
        pts = nxt
    modes, labels = [], []
    for p in pts:
        found = -1
        for k, m in enumerate(modes):
            if float(np.linalg.norm(p - m)) < bandwidth * 0.5:
                found = k
                break
        if found == -1:
            modes.append(p)
            found = len(modes) - 1
        labels.append(found)
    return labels, np.array(modes)
