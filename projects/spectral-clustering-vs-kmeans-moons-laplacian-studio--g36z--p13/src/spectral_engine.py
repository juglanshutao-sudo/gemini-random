import numpy as np
from scipy.optimize import linear_sum_assignment

def make_two_moons(n: int = 160, noise: float = 0.06, seed: int = 42):
    if n < 2:
        raise ValueError("n must be >= 2")
    rng = np.random.default_rng(seed)
    n1 = n // 2; n2 = n - n1
    t1 = np.linspace(0, np.pi, n1)
    t2 = np.linspace(0, np.pi, n2)
    x1 = np.column_stack([np.cos(t1), np.sin(t1)])
    x2 = np.column_stack([1.0 - np.cos(t2), 0.5 - np.sin(t2)])
    X = np.vstack([x1, x2]) + rng.normal(0.0, noise, size=(n, 2))
    y = np.array([0] * n1 + [1] * n2)
    return X, y

def kmeans_pp(X: np.ndarray, k: int = 2, seed: int = 0, iters: int = 50) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    if n == 0 or k < 1 or k > n:
        raise ValueError(f"Invalid k={k} for n={n}")
    rng = np.random.default_rng(seed)
    centers = [X[rng.integers(n)]]
    for _ in range(1, k):
        d2 = np.min([np.sum((X - c) ** 2, axis=1) for c in centers], axis=0)
        tot = float(np.sum(d2))
        probs = d2 / tot if tot > 0 else np.full(n, 1.0 / n)
        centers.append(X[rng.choice(n, p=probs)])
    C = np.array(centers)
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
                C[j] = pts.mean(axis=0)
    return labels

def spectral_clustering(X: np.ndarray, k: int = 2, n_neighbors: int = 10, seed: int = 0) -> np.ndarray:
    X = np.asarray(X, dtype=np.float64)
    n = len(X)
    if n < 2 or k < 1 or k > n:
        raise ValueError(f"Invalid k={k} for n={n}")
    if n_neighbors < 1 or n_neighbors >= n:
        raise ValueError(f"n_neighbors={n_neighbors} must satisfy 1 <= n_neighbors < n={n}")
    D2 = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
    sigma2 = max(float(np.median(D2)), 1e-6)
    W = np.zeros((n, n))
    for i in range(n):
        nn = np.argsort(D2[i])[1:n_neighbors + 1]
        for j in nn:
            w = float(np.exp(-D2[i, j] / (0.25 * sigma2)))
            W[i, j] = max(W[i, j], w)
            W[j, i] = max(W[j, i], w)
    deg = np.sum(W, axis=1)
    inv_sqrt = np.zeros_like(deg)
    mask = deg > 1e-12
    inv_sqrt[mask] = 1.0 / np.sqrt(deg[mask])
    L_sym = np.eye(n) - (inv_sqrt[:, None] * W) * inv_sqrt[None, :]
    L_sym = 0.5 * (L_sym + L_sym.T)
    _, vecs = np.linalg.eigh(L_sym)
    U = vecs[:, :k]
    norms = np.linalg.norm(U, axis=1, keepdims=True)
    U_norm = np.zeros_like(U)
    np.divide(U, norms, out=U_norm, where=norms > 1e-12)
    return kmeans_pp(U_norm, k=k, seed=seed)

def clustering_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    yt = np.asarray(y_true); yp = np.asarray(y_pred)
    if yt.ndim != 1 or yp.ndim != 1 or len(yt) == 0 or len(yt) != len(yp):
        raise ValueError("y_true and y_pred must be non-empty 1D arrays of equal length")
    u_true = np.unique(yt); u_pred = np.unique(yp)
    dim = max(len(u_true), len(u_pred))
    cm = np.zeros((dim, dim), dtype=np.int64)
    for i, ct in enumerate(u_true):
        for j, cp in enumerate(u_pred):
            cm[i, j] = int(np.sum((yt == ct) & (yp == cp)))
    r, c = linear_sum_assignment(-cm)
    return float(cm[r, c].sum() / len(yt))
