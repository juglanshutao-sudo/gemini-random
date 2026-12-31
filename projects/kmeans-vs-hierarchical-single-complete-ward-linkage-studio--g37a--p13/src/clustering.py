import numpy as np
from scipy.optimize import linear_sum_assignment


def make_anisotropic_blobs(n_per_cluster: int = 35, seed: int = 42):
    rng = np.random.default_rng(seed)
    c1 = rng.standard_normal((n_per_cluster, 2)) @ np.array([[0.8, 0.0], [0.0, 0.12]]) + np.array([0.0, 0.0])
    c2 = rng.standard_normal((n_per_cluster, 2)) @ np.array([[0.8, 0.0], [0.0, 0.12]]) + np.array([0.0, 1.3])
    c3 = rng.standard_normal((n_per_cluster, 2)) @ np.array([[0.8, 0.0], [0.0, 0.12]]) + np.array([0.0, 2.6])
    X = np.vstack([c1, c2, c3])
    y = np.array([0] * n_per_cluster + [1] * n_per_cluster + [2] * n_per_cluster)
    return X, y


def agglomerative_cluster(X: np.ndarray, k: int, linkage: str = "ward") -> np.ndarray:
    n = X.shape[0]
    if k < 1 or k > n:
        raise ValueError("k must be in [1, n]")
    if linkage not in ("single", "complete", "ward"):
        raise ValueError(f"Unsupported linkage: {linkage}")
    clusters = [[i] for i in range(n)]
    diff = X[:, None, :] - X[None, :, :]
    pw = np.sqrt(np.sum(diff * diff, axis=2))

    while len(clusters) > k:
        best_d = float("inf")
        bi, bj = 0, 1
        m = len(clusters)
        for i in range(m):
            ci = clusters[i]
            for j in range(i + 1, m):
                cj = clusters[j]
                if linkage == "single":
                    d = float(np.min(pw[np.ix_(ci, cj)]))
                elif linkage == "complete":
                    d = float(np.max(pw[np.ix_(ci, cj)]))
                else:
                    mi = np.mean(X[ci], axis=0)
                    mj = np.mean(X[cj], axis=0)
                    ni, nj = len(ci), len(cj)
                    d = float((ni * nj) / (ni + nj) * np.sum((mi - mj) ** 2))
                if d < best_d:
                    best_d = d
                    bi, bj = i, j
        clusters[bi] = clusters[bi] + clusters[bj]
        clusters.pop(bj)

    labels = np.zeros(n, dtype=int)
    for cid, idxs in enumerate(clusters):
        labels[idxs] = cid
    return labels


def kmeans_pp(X: np.ndarray, k: int, seed: int = 42, iters: int = 40) -> np.ndarray:
    n = X.shape[0]
    if k < 1 or k > n:
        raise ValueError("k must be in [1, n]")
    rng = np.random.default_rng(seed)
    centers = [X[rng.integers(0, n)].copy()]
    for _ in range(1, k):
        d2 = np.min([np.sum((X - c) ** 2, axis=1) for c in centers], axis=0)
        s = float(np.sum(d2))
        probs = d2 / s if s > 0 else np.ones(n) / n
        centers.append(X[rng.choice(n, p=probs)].copy())
    C = np.vstack(centers)
    labels = np.zeros(n, dtype=int)
    for _ in range(iters):
        dists = np.sum((X[:, None, :] - C[None, :, :]) ** 2, axis=2)
        new_labels = np.argmin(dists, axis=1)
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for j in range(k):
            pts = X[labels == j]
            if len(pts) > 0:
                C[j] = np.mean(pts, axis=0)
    return labels


def clustering_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    if len(yt) != len(yp):
        raise ValueError("y_true and y_pred must have equal length")
    if len(yt) == 0:
        return 0.0
    true_vals, yt_idx = np.unique(yt, return_inverse=True)
    pred_vals, yp_idx = np.unique(yp, return_inverse=True)
    cm = np.zeros((len(true_vals), len(pred_vals)), dtype=np.int64)
    np.add.at(cm, (yt_idx, yp_idx), 1)
    r_ind, c_ind = linear_sum_assignment(-cm)
    return float(cm[r_ind, c_ind].sum() / len(yt))
