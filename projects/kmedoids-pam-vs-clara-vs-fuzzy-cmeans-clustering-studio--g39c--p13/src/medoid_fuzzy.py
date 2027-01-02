"""K-Medoids (PAM), CLARA & Fuzzy C-Means Clustering (V2 hardened & stabilized)."""
from __future__ import annotations
import math
import numpy as np


def _validate_X(X: np.ndarray) -> np.ndarray:
    arr = np.asarray(X, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] == 0 or not np.all(np.isfinite(arr)):
        raise ValueError("X must be a non-empty finite 2D array")
    return arr


def _chk_pos_int(v: int, name: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise ValueError(f"{name} must be int >= 1")
    return int(v)


def _pairwise_dist(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    return np.linalg.norm(A[:, None, :] - B[None, :, :], axis=2)


def kmedoids_pam(X: np.ndarray, k: int = 3, max_iter: int = 30, seed: int = 0) -> tuple[np.ndarray, np.ndarray, float]:
    X = _validate_X(X)
    k = _chk_pos_int(k, "k")
    max_iter = _chk_pos_int(max_iter, "max_iter")
    n = len(X)
    if k > n:
        raise ValueError("k must be <= number of points")
    rng = np.random.default_rng(int(seed))
    D = _pairwise_dist(X, X)
    medoids = rng.choice(n, size=k, replace=False)
    for _ in range(max_iter):
        labels = np.argmin(D[:, medoids], axis=1)
        cur_cost = float(np.sum(D[np.arange(n), medoids[labels]]))
        improved = False
        for m_idx in range(k):
            for cand in range(n):
                if cand in medoids:
                    continue
                trial = medoids.copy()
                trial[m_idx] = cand
                t_labels = np.argmin(D[:, trial], axis=1)
                t_cost = float(np.sum(D[np.arange(n), trial[t_labels]]))
                if t_cost + 1e-9 < cur_cost:
                    medoids = trial
                    cur_cost = t_cost
                    improved = True
        if not improved:
            break
    labels = np.argmin(D[:, medoids], axis=1)
    cost = float(np.sum(D[np.arange(n), medoids[labels]]))
    return medoids, labels, cost


def clara_kmedoids(X: np.ndarray, k: int = 3, sample_size: int = 40, n_draws: int = 5, max_iter: int = 20, seed: int = 0) -> tuple[np.ndarray, np.ndarray, float]:
    X = _validate_X(X)
    k = _chk_pos_int(k, "k")
    sample_size = _chk_pos_int(sample_size, "sample_size")
    n_draws = _chk_pos_int(n_draws, "n_draws")
    max_iter = _chk_pos_int(max_iter, "max_iter")
    n = len(X)
    if k > n:
        raise ValueError("k must be <= number of points")
    s_eff = min(n, max(sample_size, k))
    rng = np.random.default_rng(int(seed))
    best_med, best_lab, best_cost = None, None, float("inf")
    for d in range(n_draws):
        sub_idx = rng.choice(n, size=s_eff, replace=False)
        local_med, _, _ = kmedoids_pam(X[sub_idx], k=k, max_iter=max_iter, seed=seed + d * 13)
        global_med = sub_idx[local_med]
        D_full = _pairwise_dist(X, X[global_med])
        labels = np.argmin(D_full, axis=1)
        cost = float(np.sum(D_full[np.arange(n), labels]))
        if cost < best_cost:
            best_med, best_lab, best_cost = global_med, labels, cost
    return best_med, best_lab, best_cost


def fuzzy_cmeans(X: np.ndarray, k: int = 3, m: float = 2.0, max_iter: int = 50, tol: float = 1e-4, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Fuzzy C-Means with log-sum-exp stabilization for m near 1.0 (R5 P1 fix)."""
    X = _validate_X(X)
    k = _chk_pos_int(k, "k")
    max_iter = _chk_pos_int(max_iter, "max_iter")
    if isinstance(m, bool) or not isinstance(m, (int, float)) or not math.isfinite(m) or m <= 1.0:
        raise ValueError("m must be finite > 1.0")
    if isinstance(tol, bool) or not isinstance(tol, (int, float)) or not math.isfinite(tol) or tol < 0.0:
        raise ValueError("tol must be finite >= 0")
    n = len(X)
    if k > n:
        raise ValueError("k must be <= number of points")
    rng = np.random.default_rng(int(seed))
    U = rng.random((n, k))
    U /= np.sum(U, axis=1, keepdims=True)
    exp = 2.0 / (m - 1.0)
    centers = np.zeros((k, X.shape[1]), dtype=np.float64)
    for _ in range(max_iter):
        Um = U ** m
        denom = np.maximum(np.sum(Um, axis=0, keepdims=True).T, 1e-12)
        centers = (Um.T @ X) / denom
        dists = np.maximum(_pairwise_dist(X, centers), 1e-12)
        # Log-sum-exp stabilized membership update: u_ij = exp(-exp*log(d_ij)) / sum_l exp(-exp*log(d_il))
        log_w = -exp * np.log(dists)
        log_w -= np.max(log_w, axis=1, keepdims=True)
        W = np.exp(log_w)
        U_new = W / np.sum(W, axis=1, keepdims=True)
        if float(np.max(np.abs(U_new - U))) < tol:
            U = U_new
            break
        U = U_new
    return centers, U
