"""From-scratch low-rank matrix completion: ALS, Biased SGD, Soft-Impute, and SVP."""

import numpy as np


def rmse_on_mask(M_true: np.ndarray, M_hat: np.ndarray, mask: np.ndarray) -> float:
    diff = M_hat[mask] - M_true[mask]
    return float(np.sqrt(np.mean(diff * diff)))


def als_complete(
    M_obs: np.ndarray,
    mask: np.ndarray,
    rank: int = 4,
    lam: float = 0.08,
    max_iter: int = 60,
    seed: int = 0,
) -> np.ndarray:
    m, n = M_obs.shape
    rng = np.random.default_rng(seed)
    U = rng.normal(0, 0.2, (m, rank))
    V = rng.normal(0, 0.2, (n, rank))
    eye = lam * np.eye(rank)

    for _ in range(max_iter):
        for i in range(m):
            idx = mask[i]
            if np.any(idx):
                Vi = V[idx]
                U[i] = np.linalg.solve(Vi.T @ Vi + eye, Vi.T @ M_obs[i, idx])
        for j in range(n):
            idx = mask[:, j]
            if np.any(idx):
                Uj = U[idx]
                V[j] = np.linalg.solve(Uj.T @ Uj + eye, Uj.T @ M_obs[idx, j])
    return U @ V.T


def biased_sgd_complete(
    M_obs: np.ndarray,
    mask: np.ndarray,
    rank: int = 4,
    lam: float = 0.05,
    lr: float = 0.03,
    epochs: int = 80,
    seed: int = 0,
) -> np.ndarray:
    m, n = M_obs.shape
    rng = np.random.default_rng(seed)
    rows, cols = np.where(mask)
    vals = M_obs[rows, cols]
    mu = float(np.mean(vals)) if vals.size > 0 else 0.0
    bu = np.zeros(m)
    bv = np.zeros(n)
    U = rng.normal(0, 0.15, (m, rank))
    V = rng.normal(0, 0.15, (n, rank))
    n_obs = len(rows)

    for ep in range(epochs):
        step = lr / (1.0 + 0.02 * ep)
        order = rng.permutation(n_obs)
        for k in order:
            i, j, y = rows[k], cols[k], vals[k]
            pred = mu + bu[i] + bv[j] + float(np.dot(U[i], V[j]))
            err = y - pred
            bu[i] += step * (err - lam * bu[i])
            bv[j] += step * (err - lam * bv[j])
            ui = U[i].copy()
            U[i] += step * (err * V[j] - lam * U[i])
            V[j] += step * (err * ui - lam * V[j])
    return mu + bu[:, None] + bv[None, :] + U @ V.T


def soft_impute(
    M_obs: np.ndarray,
    mask: np.ndarray,
    tau: float = 1.8,
    max_iter: int = 120,
    tol: float = 1e-4,
) -> np.ndarray:
    """Mazumder et al. (2010) iterative nuclear-norm proximal SVD."""
    Z = np.zeros_like(M_obs, dtype=np.float64)
    for _ in range(max_iter):
        Z_fill = np.where(mask, M_obs, Z)
        U, s, Vt = np.linalg.svd(Z_fill, full_matrices=False)
        s_shrunk = np.maximum(s - tau, 0.0)
        Z_new = (U * s_shrunk) @ Vt
        if np.linalg.norm(Z_new - Z) / (np.linalg.norm(Z) + 1e-12) < tol:
            Z = Z_new
            break
        Z = Z_new
    return Z


def svp_complete(
    M_obs: np.ndarray,
    mask: np.ndarray,
    rank: int = 4,
    step_scale: float = 1.0,
    max_iter: int = 120,
    tol: float = 1e-4,
) -> np.ndarray:
    """Jain et al. (2010) Singular Value Projection (hard-thresholded PGD)."""
    p = max(float(np.mean(mask)), 0.05)
    eta = step_scale / p
    # Cap step size for numerical stability at high missingness
    eta = min(eta, 1.5)
    X = np.zeros_like(M_obs, dtype=np.float64)
    for _ in range(max_iter):
        grad = np.where(mask, X - M_obs, 0.0)
        Y = X - eta * grad
        U, s, Vt = np.linalg.svd(Y, full_matrices=False)
        X_new = (U[:, :rank] * s[:rank]) @ Vt[:rank, :]
        if np.linalg.norm(X_new - X) / (np.linalg.norm(X) + 1e-12) < tol:
            X = X_new
            break
        X = X_new
    return X


def generate_low_rank(m: int = 60, n: int = 50, rank: int = 4, missing_rate: float = 0.7, noise_sd: float = 0.05, seed: int = 0):
    rng = np.random.default_rng(seed)
    A = rng.normal(0, 1.0, (m, rank))
    B = rng.normal(0, 1.0, (n, rank))
    M_true = (A @ B.T) / np.sqrt(rank)
    mask = rng.random((m, n)) >= missing_rate
    M_obs = np.where(mask, M_true + rng.normal(0, noise_sd, (m, n)), 0.0)
    return M_true, M_obs, mask
