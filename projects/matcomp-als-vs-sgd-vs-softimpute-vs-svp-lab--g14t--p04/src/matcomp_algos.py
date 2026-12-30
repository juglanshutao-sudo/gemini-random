"""From-scratch low-rank matrix completion: ALS, Biased SGD, Soft-Impute (with CV), and SVP (V2)."""

import numpy as np


def rmse_on_mask(M_true: np.ndarray, M_hat: np.ndarray, mask: np.ndarray) -> float:
    if not np.any(mask):
        return 0.0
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
            else:
                U[i] = 0.0
        for j in range(n):
            idx = mask[:, j]
            if np.any(idx):
                Uj = U[idx]
                V[j] = np.linalg.solve(Uj.T @ Uj + eye, Uj.T @ M_obs[idx, j])
            else:
                V[j] = 0.0
    return U @ V.T


def biased_sgd_complete(
    M_obs: np.ndarray,
    mask: np.ndarray,
    rank: int = 4,
    lam: float = 0.04,
    lr: float = 0.04,
    epochs: int = 90,
    use_bias: bool = True,
    seed: int = 0,
) -> np.ndarray:
    m, n = M_obs.shape
    rng = np.random.default_rng(seed)
    rows, cols = np.where(mask)
    vals = M_obs[rows, cols]
    mu = float(np.mean(vals)) if (use_bias and vals.size > 0) else 0.0
    bu = np.zeros(m)
    bv = np.zeros(n)
    U = rng.normal(0, 0.15, (m, rank))
    V = rng.normal(0, 0.15, (n, rank))
    n_obs = len(rows)

    for ep in range(epochs):
        step = lr / (1.0 + 0.015 * ep)
        order = rng.permutation(n_obs)
        for k in order:
            i, j, y = rows[k], cols[k], vals[k]
            pred = (mu + bu[i] + bv[j] if use_bias else 0.0) + float(np.dot(U[i], V[j]))
            err = y - pred
            if use_bias:
                bu[i] += step * (err - lam * bu[i])
                bv[j] += step * (err - lam * bv[j])
            ui = U[i].copy()
            U[i] += step * (err * V[j] - lam * U[i])
            V[j] += step * (err * ui - lam * V[j])
    return (mu + bu[:, None] + bv[None, :] if use_bias else 0.0) + U @ V.T


def soft_impute(
    M_obs: np.ndarray,
    mask: np.ndarray,
    tau: float = 1.5,
    max_iter: int = 120,
    tol: float = 1e-4,
    Z_init: np.ndarray = None,
) -> np.ndarray:
    """Mazumder et al. (2010) iterative nuclear-norm proximal SVD with optional warm start."""
    Z = np.zeros_like(M_obs, dtype=np.float64) if Z_init is None else Z_init.copy()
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


def soft_impute_cv(
    M_obs: np.ndarray,
    mask: np.ndarray,
    val_frac: float = 0.15,
    n_grid: int = 6,
    max_iter: int = 150,
    seed: int = 0,
) -> np.ndarray:
    """Warm-started Soft-Impute selecting nuclear-norm threshold tau via inner validation split."""
    rng = np.random.default_rng(seed)
    rows, cols = np.where(mask)
    if len(rows) < 10:
        return soft_impute(M_obs, mask, tau=1.0, max_iter=max_iter)
    perm = rng.permutation(len(rows))
    n_val = max(2, int(len(rows) * val_frac))
    val_mask = np.zeros_like(mask, dtype=bool)
    val_mask[rows[perm[:n_val]], cols[perm[:n_val]]] = True
    train_mask = mask & (~val_mask)

    M_zero = np.where(train_mask, M_obs, 0.0)
    s_max = float(np.linalg.svd(M_zero, compute_uv=False)[0])
    taus = np.geomspace(max(s_max * 0.20, 0.15), max(s_max * 0.003, 0.01), n_grid)

    best_tau, best_err, best_Z = float(taus[0]), float("inf"), None
    Z_warm = None
    for tau in taus:
        Z_warm = soft_impute(M_obs, train_mask, tau=float(tau), max_iter=80, tol=3e-4, Z_init=Z_warm)
        err = rmse_on_mask(M_obs, Z_warm, val_mask)
        if err < best_err:
            best_err = err
            best_tau = float(tau)
            best_Z = Z_warm.copy()
    return soft_impute(M_obs, mask, tau=best_tau, max_iter=max_iter, tol=1e-4, Z_init=best_Z)


def svp_complete(
    M_obs: np.ndarray,
    mask: np.ndarray,
    rank: int = 4,
    step_scale: float = 0.9,
    max_eta: float = 2.5,
    max_iter: int = 120,
    tol: float = 1e-4,
) -> np.ndarray:
    """Jain et al. (2010) Singular Value Projection with monotone backtracking line search."""
    p = max(float(np.mean(mask)), 0.05)
    eta = min(step_scale / p, max_eta)
    X = np.zeros_like(M_obs, dtype=np.float64)
    prev_loss = float(np.sum((M_obs[mask]) ** 2)) if np.any(mask) else 0.0

    for _ in range(max_iter):
        grad = np.where(mask, X - M_obs, 0.0)
        cur_eta = eta
        X_new = X
        for _bt in range(5):
            Y = X - cur_eta * grad
            U, s, Vt = np.linalg.svd(Y, full_matrices=False)
            k = min(rank, len(s))
            cand = (U[:, :k] * s[:k]) @ Vt[:k, :]
            loss = float(np.sum((cand[mask] - M_obs[mask]) ** 2)) if np.any(mask) else 0.0
            if loss <= prev_loss * 1.02 + 1e-12:
                X_new = cand
                prev_loss = loss
                break
            cur_eta *= 0.5
        else:
            X_new = cand
            prev_loss = loss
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
