import numpy as np


def _pairwise_dist(X: np.ndarray) -> np.ndarray:
    diff = X[:, None, :] - X[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=-1))


def kmedoids_pam(X: np.ndarray, k: int = 3, max_iter: int = 50, seed: int = 0):
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) < k or k < 1:
        raise ValueError("Invalid X or k for PAM")
    rng = np.random.default_rng(seed)
    D = _pairwise_dist(X)
    medoids = rng.choice(len(X), size=k, replace=False)
    for _ in range(max_iter):
        labels = np.argmin(D[:, medoids], axis=1)
        new_medoids = medoids.copy()
        for ci in range(k):
            idx = np.where(labels == ci)[0]
            if len(idx) == 0:
                continue
            subD = D[np.ix_(idx, idx)]
            new_medoids[ci] = idx[int(np.argmin(np.sum(subD, axis=1)))]
        if np.array_equal(new_medoids, medoids):
            break
        medoids = new_medoids
    labels = np.argmin(D[:, medoids], axis=1)
    cost = float(np.sum(D[np.arange(len(X)), medoids[labels]]))
    return labels, medoids, cost


def clara_kmedoids(X: np.ndarray, k: int = 3, n_draws: int = 5, sample_size: int = 40, seed: int = 0):
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) < k or k < 1:
        raise ValueError("Invalid X or k for CLARA")
    rng = np.random.default_rng(seed)
    m = min(len(X), max(k + 2, sample_size))
    best_cost = float("inf")
    best_meds = None
    best_labels = None
    for d in range(n_draws):
        sub_idx = rng.choice(len(X), size=m, replace=False)
        _, sub_meds, _ = kmedoids_pam(X[sub_idx], k=k, seed=seed + d)
        global_meds = sub_idx[sub_meds]
        dists = np.linalg.norm(X[:, None, :] - X[global_meds][None, :, :], axis=-1)
        labels = np.argmin(dists, axis=1)
        cost = float(np.sum(dists[np.arange(len(X)), labels]))
        if cost < best_cost:
            best_cost, best_meds, best_labels = cost, global_meds, labels
    return best_labels, best_meds, best_cost


def fuzzy_cmeans(X: np.ndarray, k: int = 3, m: float = 2.0, max_iter: int = 80, tol: float = 1e-5, seed: int = 0):
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) < k or k < 1 or m <= 1.0:
        raise ValueError("Invalid parameters for Fuzzy C-Means")
    rng = np.random.default_rng(seed)
    U = rng.dirichlet(np.ones(k), size=len(X))
    exp = 2.0 / (m - 1.0)
    centers = np.zeros((k, X.shape[1]), dtype=np.float64)
    for _ in range(max_iter):
        Um = U ** m
        centers = (Um.T @ X) / np.maximum(np.sum(Um, axis=0)[:, None], 1e-12)
        dists = np.maximum(np.linalg.norm(X[:, None, :] - centers[None, :, :], axis=-1), 1e-12)
        inv = dists ** (-exp)
        U_new = inv / np.sum(inv, axis=1, keepdims=True)
        if np.max(np.abs(U_new - U)) < tol:
            U = U_new
            break
        U = U_new
    labels = np.argmax(U, axis=1)
    return labels, centers, U
