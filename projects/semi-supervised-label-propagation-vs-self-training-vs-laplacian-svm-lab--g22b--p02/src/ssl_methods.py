"""Semi-supervised learning: Label Propagation, Label Spreading, Self-Training, and Supervised k-NN."""

from __future__ import annotations

import numpy as np


def make_dataset(regime: str = "moons", n: int = 240, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    n2 = n // 2
    if regime == "moons":
        t1 = np.linspace(0, np.pi, n2)
        t2 = np.linspace(0, np.pi, n - n2)
        x1 = np.c_[np.cos(t1), np.sin(t1)]
        x2 = np.c_[1.0 - np.cos(t2), 0.5 - np.sin(t2)]
        X = np.vstack([x1, x2]) + rng.normal(0.0, 0.12, size=(n, 2))
        y = np.array([0] * n2 + [1] * (n - n2), dtype=np.int64)
    elif regime == "circles":
        t1 = rng.uniform(0, 2 * np.pi, n2)
        t2 = rng.uniform(0, 2 * np.pi, n - n2)
        x1 = 0.45 * np.c_[np.cos(t1), np.sin(t1)]
        x2 = 1.05 * np.c_[np.cos(t2), np.sin(t2)]
        X = np.vstack([x1, x2]) + rng.normal(0.0, 0.08, size=(n, 2))
        y = np.array([0] * n2 + [1] * (n - n2), dtype=np.int64)
    elif regime == "blobs":
        x1 = rng.normal([-1.1, 0.0], 0.65, size=(n2, 2))
        x2 = rng.normal([1.1, 0.0], 0.65, size=(n - n2, 2))
        X = np.vstack([x1, x2])
        y = np.array([0] * n2 + [1] * (n - n2), dtype=np.int64)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    perm = rng.permutation(n)
    return X[perm], y[perm]


def rbf_affinity(X: np.ndarray, gamma: float = 15.0) -> np.ndarray:
    sq = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=-1)
    W = np.exp(-gamma * sq)
    np.fill_diagonal(W, 0.0)
    return W


def label_propagation(X: np.ndarray, y_obs: np.ndarray, gamma: float = 15.0, max_iter: int = 200) -> np.ndarray:
    """Zhu & Ghahramani (2002) Label Propagation with hard label clamping."""
    n = X.shape[0]
    W = rbf_affinity(X, gamma=gamma)
    P = W / np.maximum(W.sum(axis=1, keepdims=True), 1e-12)
    labeled = y_obs >= 0
    F = np.zeros((n, 2), dtype=np.float64)
    F[labeled, y_obs[labeled]] = 1.0
    Y0 = F.copy()
    for _ in range(max_iter):
        F_new = P @ F
        F_new[labeled] = Y0[labeled]
        if np.max(np.abs(F_new - F)) < 1e-6:
            F = F_new
            break
        F = F_new
    return np.argmax(F, axis=1)


def label_spreading(X: np.ndarray, y_obs: np.ndarray, gamma: float = 15.0, alpha: float = 0.85, max_iter: int = 200) -> np.ndarray:
    """Zhou et al. (2003) Label Spreading using normalized graph Laplacian S = D^{-1/2} W D^{-1/2}."""
    n = X.shape[0]
    W = rbf_affinity(X, gamma=gamma)
    d = np.maximum(W.sum(axis=1), 1e-12)
    inv_sqrt_d = 1.0 / np.sqrt(d)
    S = (W * inv_sqrt_d[:, None]) * inv_sqrt_d[None, :]
    labeled = y_obs >= 0
    Y0 = np.zeros((n, 2), dtype=np.float64)
    Y0[labeled, y_obs[labeled]] = 1.0
    F = Y0.copy()
    for _ in range(max_iter):
        F_new = alpha * (S @ F) + (1.0 - alpha) * Y0
        if np.max(np.abs(F_new - F)) < 1e-6:
            F = F_new
            break
        F = F_new
    return np.argmax(F, axis=1)


def _fit_logreg(X: np.ndarray, y: np.ndarray, l2: float = 0.1, steps: int = 120) -> tuple[np.ndarray, float]:
    w = np.zeros(X.shape[1], dtype=np.float64)
    b = 0.0
    lr = 0.3
    for _ in range(steps):
        z = np.clip(X @ w + b, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        err = p - y
        w -= lr * ((X.T @ err) / len(y) + l2 * w)
        b -= lr * float(np.mean(err))
    return w, b


def self_training_logreg(X: np.ndarray, y_obs: np.ndarray, conf_thresh: float = 0.8, rounds: int = 8) -> np.ndarray:
    y_work = y_obs.copy()
    for _ in range(rounds):
        lab = y_work >= 0
        if len(np.unique(y_work[lab])) < 2:
            break
        w, b = _fit_logreg(X[lab], y_work[lab])
        unlab = ~lab
        if not np.any(unlab):
            break
        p = 1.0 / (1.0 + np.exp(-np.clip(X[unlab] @ w + b, -30.0, 30.0)))
        conf = np.maximum(p, 1.0 - p)
        take = conf >= conf_thresh
        if not np.any(take):
            break
        u_idx = np.nonzero(unlab)[0][take]
        y_work[u_idx] = (p[take] >= 0.5).astype(np.int64)
    lab = y_work >= 0
    w, b = _fit_logreg(X[lab], y_work[lab])
    return (X @ w + b >= 0.0).astype(np.int64)


def supervised_knn(X: np.ndarray, y_obs: np.ndarray, k: int = 3) -> np.ndarray:
    lab = np.nonzero(y_obs >= 0)[0]
    sq = np.sum((X[:, None, :] - X[None, lab, :]) ** 2, axis=-1)
    kk = min(k, len(lab))
    nn = np.argsort(sq, axis=1)[:, :kk]
    votes = np.mean(y_obs[lab[nn]], axis=1)
    return (votes >= 0.5).astype(np.int64)
