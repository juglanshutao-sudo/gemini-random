"""Sparse L1 Lasso Solvers: Coordinate Descent, ISTA, FISTA (Adaptive Restart), ADMM (Woodbury).

Objective: F(beta) = (1 / (2n)) * ||X beta - y||_2^2 + lam * ||beta||_1.
All solvers time from immediately after input validation (reporting setup_ms + iter_ms = total_ms).
"""
from __future__ import annotations

import time
import numpy as np
from scipy.linalg import cho_factor, cho_solve


def lasso_objective(X: np.ndarray, y: np.ndarray, beta: np.ndarray, lam: float) -> float:
    n = X.shape[0]
    r = X @ beta - y
    return float(0.5 * np.dot(r, r) / n + lam * np.sum(np.abs(beta)))


def kkt_residual(X: np.ndarray, y: np.ndarray, beta: np.ndarray, lam: float) -> float:
    """Infinity-norm KKT stationarity residual for L1 Lasso."""
    n = X.shape[0]
    grad = (X.T @ (X @ beta - y)) / n
    res = np.zeros_like(beta)
    nz = np.abs(beta) > 1e-12
    res[nz] = np.abs(grad[nz] + lam * np.sign(beta[nz]))
    res[~nz] = np.maximum(0.0, np.abs(grad[~nz]) - lam)
    return float(np.max(res)) if res.size else 0.0


def soft_threshold(v: np.ndarray | float, thresh: float):
    return np.sign(v) * np.maximum(np.abs(v) - thresh, 0.0)


def _validate(X: np.ndarray, y: np.ndarray, lam: float):
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if X.ndim != 2 or y.ndim != 1 or X.shape[0] != y.shape[0] or X.shape[0] == 0:
        raise ValueError("Invalid X/y shapes for Lasso")
    if not (np.all(np.isfinite(X)) and np.all(np.isfinite(y))):
        raise ValueError("X and y must contain only finite values")
    if not np.isfinite(lam) or lam < 0.0:
        raise ValueError("lam must be finite and non-negative")
    return X, y


def solve_coordinate_descent(X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8) -> dict:
    """Cyclical Coordinate Descent (Python loop over coordinates; periodic residual refresh)."""
    X, y = _validate(X, y, lam)
    t_start = time.perf_counter()
    n, p = X.shape
    beta = np.zeros(p, dtype=np.float64)
    r = y.copy()
    col_norms = np.sum(X * X, axis=0) / n
    setup_ms = (time.perf_counter() - t_start) * 1000.0

    history, times_ms = [], []
    for it in range(1, max_iter + 1):
        max_diff = 0.0
        for j in range(p):
            cj = col_norms[j]
            if cj <= 1e-15:
                continue
            old = beta[j]
            xj = X[:, j]
            rho = np.dot(xj, r) / n + cj * old
            new = float(soft_threshold(rho, lam) / cj)
            if new != old:
                beta[j] = new
                r -= xj * (new - old)
                diff = abs(new - old)
                if diff > max_diff:
                    max_diff = diff
        if it % 50 == 0:
            r = y - X @ beta
        t_now = (time.perf_counter() - t_start) * 1000.0
        obj = float(0.5 * np.dot(r, r) / n + lam * np.sum(np.abs(beta)))
        history.append(obj)
        times_ms.append(t_now)
        if tol > 0.0 and max_diff < tol:
            break
    total_ms = times_ms[-1] if times_ms else setup_ms
    return {"beta": beta, "history": history, "times_ms": times_ms, "setup_ms": setup_ms, "iter_ms": max(0.0, total_ms - setup_ms), "iters": len(history)}


def _estimate_lipschitz_power(X: np.ndarray, n_iters: int = 25) -> float:
    """Fast power iteration for L = ||X||_2^2 / n (avoids full SVD)."""
    n, p = X.shape
    v = np.ones(p, dtype=np.float64) / np.sqrt(max(p, 1))
    for _ in range(n_iters):
        u = X @ v
        nu = np.linalg.norm(u)
        if nu <= 1e-15:
            return 1e-12
        v = X.T @ (u / nu)
        nv = np.linalg.norm(v)
        if nv <= 1e-15:
            return 1e-12
        v /= nv
    u = X @ v
    return float(np.dot(u, u) / n) * 1.01 + 1e-12


def solve_ista(X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8) -> dict:
    X, y = _validate(X, y, lam)
    t_start = time.perf_counter()
    n, p = X.shape
    L = _estimate_lipschitz_power(X)
    step = 1.0 / L
    beta = np.zeros(p, dtype=np.float64)
    setup_ms = (time.perf_counter() - t_start) * 1000.0

    history, times_ms = [], []
    for _ in range(max_iter):
        res = X @ beta - y
        grad = (X.T @ res) / n
        nxt = soft_threshold(beta - step * grad, lam * step)
        diff = float(np.max(np.abs(nxt - beta)))
        beta = nxt
        t_now = (time.perf_counter() - t_start) * 1000.0
        history.append(lasso_objective(X, y, beta, lam))
        times_ms.append(t_now)
        if tol > 0.0 and diff < tol:
            break
    total_ms = times_ms[-1] if times_ms else setup_ms
    return {"beta": beta, "history": history, "times_ms": times_ms, "setup_ms": setup_ms, "iter_ms": max(0.0, total_ms - setup_ms), "iters": len(history)}


def solve_fista(X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8, restart: bool = True) -> dict:
    """FISTA (Beck & Teboulle 2009) with O'Donoghue & Candes (2012) adaptive gradient restart."""
    X, y = _validate(X, y, lam)
    t_start = time.perf_counter()
    n, p = X.shape
    L = _estimate_lipschitz_power(X)
    step = 1.0 / L
    beta = np.zeros(p, dtype=np.float64)
    z = beta.copy()
    t_k = 1.0
    setup_ms = (time.perf_counter() - t_start) * 1000.0

    history, times_ms = [], []
    for _ in range(max_iter):
        grad = (X.T @ (X @ z - y)) / n
        nxt = soft_threshold(z - step * grad, lam * step)
        if restart and float(np.dot(z - nxt, nxt - beta)) > 0.0:
            t_k = 1.0
            z = nxt.copy()
        else:
            t_next = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * t_k * t_k))
            z = nxt + ((t_k - 1.0) / t_next) * (nxt - beta)
            t_k = t_next
        diff = float(np.max(np.abs(nxt - beta)))
        beta = nxt
        t_now = (time.perf_counter() - t_start) * 1000.0
        history.append(lasso_objective(X, y, beta, lam))
        times_ms.append(t_now)
        if tol > 0.0 and diff < tol:
            break
    total_ms = times_ms[-1] if times_ms else setup_ms
    return {"beta": beta, "history": history, "times_ms": times_ms, "setup_ms": setup_ms, "iter_ms": max(0.0, total_ms - setup_ms), "iters": len(history)}


def solve_admm(X: np.ndarray, y: np.ndarray, lam: float, rho: float = 1.0, max_iter: int = 300, tol: float = 1e-8) -> dict:
    """ADMM (Boyd et al. 2011) with cached Cholesky / Woodbury factorization (setup timed)."""
    X, y = _validate(X, y, lam)
    if not np.isfinite(rho) or rho <= 0.0:
        raise ValueError("rho must be finite and positive")
    t_start = time.perf_counter()
    n, p = X.shape
    Xs = X / np.sqrt(n)
    ys = y / np.sqrt(n)
    Xty = Xs.T @ ys

    use_woodbury = p > n
    if use_woodbury:
        M = rho * np.eye(n) + Xs @ Xs.T
        c_fac = cho_factor(M)
    else:
        M = Xs.T @ Xs + rho * np.eye(p)
        c_fac = cho_factor(M)

    x = np.zeros(p, dtype=np.float64)
    z = np.zeros(p, dtype=np.float64)
    u = np.zeros(p, dtype=np.float64)
    setup_ms = (time.perf_counter() - t_start) * 1000.0

    history, times_ms = [], []
    for _ in range(max_iter):
        q = Xty + rho * (z - u)
        if use_woodbury:
            rhs = Xs @ q
            x = (q - Xs.T @ cho_solve(c_fac, rhs)) / rho
        else:
            x = cho_solve(c_fac, q)
        z_old = z
        z = soft_threshold(x + u, lam / rho)
        u = u + x - z
        t_now = (time.perf_counter() - t_start) * 1000.0
        history.append(lasso_objective(X, y, z, lam))
        times_ms.append(t_now)
        if tol > 0.0 and np.linalg.norm(x - z) < tol and np.linalg.norm(rho * (z - z_old)) < tol:
            break
    total_ms = times_ms[-1] if times_ms else setup_ms
    return {"beta": z, "history": history, "times_ms": times_ms, "setup_ms": setup_ms, "iter_ms": max(0.0, total_ms - setup_ms), "iters": len(history)}


def make_lasso_problem(n: int = 200, p: int = 120, k_sparse: int = 12, corr: float = 0.5, noise_std: float = 0.3, seed: int = 0):
    rng = np.random.default_rng(seed)
    idx = np.arange(p)
    cov = corr ** np.abs(idx[:, None] - idx[None, :])
    L_cov = np.linalg.cholesky(cov + 1e-10 * np.eye(p))
    X = rng.standard_normal((n, p)) @ L_cov.T
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-12)
    beta_true = np.zeros(p, dtype=np.float64)
    support = rng.choice(p, size=min(k_sparse, p), replace=False)
    beta_true[support] = rng.choice([-1.0, 1.0], size=len(support)) * rng.uniform(0.8, 2.0, size=len(support))
    y = X @ beta_true + rng.normal(0.0, noise_std, size=n)
    lam_max = float(np.max(np.abs(X.T @ y)) / n)
    return X, y, 0.15 * lam_max, beta_true
