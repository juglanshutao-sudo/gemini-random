import numpy as np

def make_two_moons(n: int = 160, noise: float = 0.06, seed: int = 42):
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
    rng = np.random.default_rng(seed)
    n = len(X)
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
    n = len(X)
    D2 = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
    sigma2 = max(float(np.median(D2)), 1e-6)
    W = np.zeros((n, n))
    for i in range(n):
        nn = np.argsort(D2[i])[1:n_neighbors + 1]
        for j in nn:
            w = np.exp(-D2[i, j] / (0.25 * sigma2))
            W[i, j] = max(W[i, j], w)
            W[j, i] = max(W[j, i], w)
    deg = np.sum(W, axis=1)
    inv_sqrt = np.where(deg > 1e-12, 1.0 / np.sqrt(deg), 0.0)
    L_sym = np.eye(n) - (inv_sqrt[:, None] * W) * inv_sqrt[None, :]
    L_sym = 0.5 * (L_sym + L_sym.T)
    _, vecs = np.linalg.eigh(L_sym)
    U = vecs[:, :k]
    norms = np.linalg.norm(U, axis=1, keepdims=True)
    U = np.where(norms > 1e-12, U / norms, U)
    return kmeans_pp(U, k=k, seed=seed)

def clustering_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    a = float(np.mean(y_true == y_pred))
    return max(a, 1.0 - a)
