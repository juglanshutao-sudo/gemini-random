"""Unsupervised Clustering: k-Means++, Full-Covariance GMM (EM), DBSCAN, Normalized Spectral."""
from __future__ import annotations

import numpy as np
from scipy.spatial.distance import cdist
from scipy.linalg import eigh


def kmeans_pp(X: np.ndarray, k: int, n_init: int = 5, max_iter: int = 100, seed: int = 0) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    rng = np.random.default_rng(seed)
    best_labels = np.zeros(n, dtype=int)
    best_inertia = np.inf

    for _ in range(n_init):
        centers = np.empty((k, d), dtype=np.float64)
        centers[0] = X[rng.integers(0, n)]
        for c in range(1, k):
            d2 = np.min(cdist(X, centers[:c], metric="sqeuclidean"), axis=1)
            probs = d2 / max(float(np.sum(d2)), 1e-15)
            centers[c] = X[rng.choice(n, p=probs)]

        labels = np.zeros(n, dtype=int)
        for _ in range(max_iter):
            dists = cdist(X, centers, metric="sqeuclidean")
            new_labels = np.argmin(dists, axis=1)
            if np.array_equal(new_labels, labels):
                break
            labels = new_labels
            for j in range(k):
                mask = labels == j
                if np.any(mask):
                    centers[j] = np.mean(X[mask], axis=0)
        inertia = float(np.sum(np.min(cdist(X, centers, metric="sqeuclidean"), axis=1)))
        if inertia < best_inertia:
            best_inertia = inertia
            best_labels = labels
    return best_labels


def gmm_em(X: np.ndarray, k: int, max_iter: int = 100, reg_covar: float = 1e-5, seed: int = 0) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n, d = X.shape
    init_labels = kmeans_pp(X, k, n_init=3, seed=seed)
    weights = np.full(k, 1.0 / k)
    means = np.zeros((k, d))
    covs = np.zeros((k, d, d))
    for j in range(k):
        mask = init_labels == j
        if np.sum(mask) > 1:
            means[j] = np.mean(X[mask], axis=0)
            covs[j] = np.cov(X[mask], rowvar=False) + reg_covar * np.eye(d)
            weights[j] = float(np.mean(mask))
        else:
            means[j] = X[j % n]
            covs[j] = np.eye(d)

    prev_ll = -np.inf
    resp = np.full((n, k), 1.0 / k)
    for _ in range(max_iter):
        log_prob = np.empty((n, k), dtype=np.float64)
        for j in range(k):
            cov = covs[j] + reg_covar * np.eye(d)
            sign, logdet = np.linalg.slogdet(cov)
            inv_cov = np.linalg.inv(cov)
            diff = X - means[j]
            maha = np.sum((diff @ inv_cov) * diff, axis=1)
            log_prob[:, j] = np.log(max(weights[j], 1e-12)) - 0.5 * (d * np.log(2 * np.pi) + logdet + maha)
        m = np.max(log_prob, axis=1, keepdims=True)
        lse = m + np.log(np.sum(np.exp(log_prob - m), axis=1, keepdims=True))
        ll = float(np.sum(lse))
        resp = np.exp(log_prob - lse)

        nk = np.sum(resp, axis=0) + 1e-10
        weights = nk / np.sum(nk)
        for j in range(k):
            means[j] = (resp[:, j] @ X) / nk[j]
            diff = X - means[j]
            covs[j] = (diff.T * resp[:, j]) @ diff / nk[j] + reg_covar * np.eye(d)
        if abs(ll - prev_ll) < 1e-5:
            break
        prev_ll = ll
    return np.argmax(resp, axis=1)


def dbscan(X: np.ndarray, eps: float = 0.35, min_samples: int = 5) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    D = cdist(X, X, metric="euclidean")
    labels = np.full(n, -1, dtype=int)
    visited = np.zeros(n, dtype=bool)
    cid = 0
    for i in range(n):
        if visited[i]:
            continue
        visited[i] = True
        nbrs = list(np.where(D[i] <= eps)[0])
        if len(nbrs) < min_samples:
            continue
        labels[i] = cid
        idx = 0
        while idx < len(nbrs):
            q = nbrs[idx]
            idx += 1
            if not visited[q]:
                visited[q] = True
                qn = np.where(D[q] <= eps)[0]
                if len(qn) >= min_samples:
                    nbrs.extend(qn.tolist())
            if labels[q] == -1:
                labels[q] = cid
        cid += 1
    return labels


def spectral_clustering(X: np.ndarray, k: int, n_neighbors: int = 12, seed: int = 0) -> np.ndarray:
    """Ng-Jordan-Weiss Normalized Spectral Clustering with symmetric k-NN affinity."""
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    D = cdist(X, X, metric="euclidean")
    W = np.zeros((n, n), dtype=np.float64)
    kn = min(n_neighbors, n - 1)
    nn_idx = np.argsort(D, axis=1)[:, 1 : kn + 1]
    sigma = float(np.median(D[np.arange(n)[:, None], nn_idx])) + 1e-8
    for i in range(n):
        for j in nn_idx[i]:
            w = float(np.exp(-(D[i, j] ** 2) / (2.0 * sigma * sigma)))
            W[i, j] = max(W[i, j], w)
            W[j, i] = max(W[j, i], w)
    deg = np.sum(W, axis=1)
    inv_sqrt_d = 1.0 / np.sqrt(np.maximum(deg, 1e-12))
    L_sym = np.eye(n) - (W * inv_sqrt_d[:, None]) * inv_sqrt_d[None, :]
    L_sym = 0.5 * (L_sym + L_sym.T)
    _, vecs = eigh(L_sym, subset_by_index=[0, k - 1])
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    U = vecs / np.maximum(norms, 1e-12)
    return kmeans_pp(U, k, n_init=5, seed=seed)


def adjusted_rand_index(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Exact Adjusted Rand Index (Hubert & Arabie 1985)."""
    yt = np.asarray(y_true)
    yp = np.asarray(y_pred)
    n = len(yt)
    if n < 2:
        return 1.0
    _, yt_i = np.unique(yt, return_inverse=True)
    _, yp_i = np.unique(yp, return_inverse=True)
    C = np.zeros((yt_i.max() + 1, yp_i.max() + 1), dtype=np.int64)
    np.add.at(C, (yt_i, yp_i), 1)
    comb2 = lambda a: a * (a - 1) / 2.0
    sum_c = float(np.sum(comb2(C)))
    sum_a = float(np.sum(comb2(np.sum(C, axis=1))))
    sum_b = float(np.sum(comb2(np.sum(C, axis=0))))
    tot = float(comb2(n))
    expected = sum_a * sum_b / max(tot, 1.0)
    denom = 0.5 * (sum_a + sum_b) - expected
    return float((sum_c - expected) / denom) if abs(denom) > 1e-12 else 1.0


def generate_regime(regime: str, n: int = 360, seed: int = 0) -> tuple[np.ndarray, np.ndarray, int]:
    rng = np.random.default_rng(seed)
    if regime == "isotropic_blobs":
        k = 3
        centers = np.array([[-3.0, -2.0], [3.0, -1.5], [0.0, 3.0]])
        X, y = [], []
        for j in range(k):
            X.append(centers[j] + rng.normal(0.0, 0.7, size=(n // k, 2)))
            y.append(np.full(n // k, j, dtype=int))
        return np.vstack(X), np.concatenate(y), k
    if regime == "anisotropic_ellipses":
        k = 3
        T = np.array([[0.7, -0.7], [-0.4, 0.9]]) @ np.diag([2.8, 0.25])
        centers = np.array([[-2.5, 0.0], [0.0, 1.2], [2.5, 2.4]])
        X, y = [], []
        for j in range(k):
            X.append(centers[j] + rng.normal(0.0, 1.0, size=(n // k, 2)) @ T.T)
            y.append(np.full(n // k, j, dtype=int))
        return np.vstack(X), np.concatenate(y), k
    if regime == "concentric_rings":
        k = 2
        m = n // 2
        th1 = rng.uniform(0, 2 * np.pi, m)
        th2 = rng.uniform(0, 2 * np.pi, m)
        r1 = 1.0 + rng.normal(0, 0.08, m)
        r2 = 2.8 + rng.normal(0, 0.10, m)
        X = np.vstack([np.c_[r1 * np.cos(th1), r1 * np.sin(th1)], np.c_[r2 * np.cos(th2), r2 * np.sin(th2)]])
        y = np.concatenate([np.zeros(m, dtype=int), np.ones(m, dtype=int)])
        return X, y, k
    if regime == "two_moons":
        k = 2
        m = n // 2
        th1 = rng.uniform(0, np.pi, m)
        th2 = rng.uniform(0, np.pi, m)
        X1 = np.c_[np.cos(th1), np.sin(th1)] + rng.normal(0, 0.09, (m, 2))
        X2 = np.c_[1.0 - np.cos(th2), 0.35 - np.sin(th2)] + rng.normal(0, 0.09, (m, 2))
        return np.vstack([X1, X2]), np.concatenate([np.zeros(m, dtype=int), np.ones(m, dtype=int)]), k
    raise ValueError(f"Unknown regime: {regime}")
