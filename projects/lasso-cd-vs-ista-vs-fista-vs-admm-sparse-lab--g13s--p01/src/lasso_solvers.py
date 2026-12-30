"""L1 Lasso Optimization: Coordinate Descent, ISTA, FISTA (Adaptive Restart), and ADMM."""
from __future__ import annotations

import time
import numpy as np
from scipy.linalg import cho_factor, cho_solve


def soft_threshold(x: np.ndarray, thresh: float) -> np.ndarray:
    return np.sign(x) * np.maximum(np.abs(x) - thresh, 0.0)


def lasso_objective(X: np.ndarray, y: np.ndarray, beta: np.ndarray, lam: float) -> float:
    n = len(y)
    r = X @ beta - y
    return float(0.5 / n * np.dot(r, r) + lam * np.sum(np.abs(beta)))


def _validate(X: np.ndarray, y: np.ndarray, lam: float) -> tuple[np.ndarray, np.ndarray]:
    X = np.asarray(X, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or len(y) == 0:
        raise ValueError("Invalid X/y shapes")
    if lam < 0 or not np.isfinite(lam):
        raise ValueError("lam must be finite non-negative")
    return X, y


def solve_coordinate_descent(
    X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8
) -> dict:
    """Cyclic Coordinate Descent with incremental residual maintenance."""
    X, y = _validate(X, y, lam)
    n, p = X.shape
    beta = np.zeros(p, dtype=np.float64)
    r = y.copy()
    col_norms = np.sum(X * X, axis=0) / n
    history, times = [], []
    t0 = time.perf_counter()

    for it in range(max_iter):
        max_diff = 0.0
        for j in range(p):
            c = col_norms[j]
            if c <= 1e-15:
                continue
            old = beta[j]
            xj = X[:, j]
            rho = np.dot(xj, r) / n + c * old
            new = float(np.sign(rho) * max(abs(rho) - lam, 0.0) / c)
            if new != old:
                r -= xj * (new - old)
                beta[j] = new
                diff = abs(new - old)
                if diff > max_diff:
                    max_diff = diff
        history.append(lasso_objective(X, y, beta, lam))
        times.append((time.perf_counter() - t0) * 1000.0)
        if max_diff < tol:
            break
    return {"beta": beta, "history": history, "times_ms": times, "iters": len(history)}


def solve_ista(
    X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8
) -> dict:
    """Proximal Gradient Descent (ISTA) with Lipschitz step 1/L."""
    X, y = _validate(X, y, lam)
    n, p = X.shape
    L = float(np.linalg.norm(X, ord=2) ** 2 / n)
    step = 1.0 / max(L, 1e-12)
    beta = np.zeros(p, dtype=np.float64)
    history, times = [], []
    t0 = time.perf_counter()

    for _ in range(max_iter):
        grad = (X.T @ (X @ beta - y)) / n
        nxt = soft_threshold(beta - step * grad, step * lam)
        diff = float(np.max(np.abs(nxt - beta)))
        beta = nxt
        history.append(lasso_objective(X, y, beta, lam))
        times.append((time.perf_counter() - t0) * 1000.0)
        if diff < tol:
            break
    return {"beta": beta, "history": history, "times_ms": times, "iters": len(history)}


def solve_fista(
    X: np.ndarray, y: np.ndarray, lam: float, max_iter: int = 300, tol: float = 1e-8, restart: bool = True
) -> dict:
    """Fast ISTA (Beck & Teboulle 2009) with O'Donoghue-Candes adaptive gradient restart."""
    X, y = _validate(X, y, lam)
    n, p = X.shape
    L = float(np.linalg.norm(X, ord=2) ** 2 / n)
    step = 1.0 / max(L, 1e-12)
    beta = np.zeros(p, dtype=np.float64)
    z = beta.copy()
    tk = 1.0
    history, times = [], []
    t0 = time.perf_counter()

    for _ in range(max_iter):
        grad = (X.T @ (X @ z - y)) / n
        nxt = soft_threshold(z - step * grad, step * lam)
        if restart and np.dot(z - nxt, nxt - beta) > 0.0:
            tk = 1.0
            z = nxt.copy()
        else:
            t_next = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * tk * tk))
            z = nxt + ((tk - 1.0) / t_next) * (nxt - beta)
            tk = t_next
        diff = float(np.max(np.abs(nxt - beta)))
        beta = nxt
        history.append(lasso_objective(X, y, beta, lam))
        times.append((time.perf_counter() - t0) * 1000.0)
        if diff < tol:
            break
    return {"beta": beta, "history": history, "times_ms": times, "iters": len(history)}


def solve_admm(
    X: np.ndarray, y: np.ndarray, lam: float, rho: float = 1.0, max_iter: int = 300, tol: float = 1e-8
) -> dict:
    """ADMM for Lasso with cached Cholesky factorization (Woodbury when p > n)."""
    X, y = _validate(X, y, lam)
    if rho <= 0:
        raise ValueError("rho must be positive")
    n, p = X.shape
    Xs = X / np.sqrt(n)
    ys = y / np.sqrt(n)
    Xty = Xs.T @ ys

    use_woodbury = p > n
    if use_woodbury:
        # (Xs^T Xs + rho I)^-1 = (1/rho) (I - Xs^T (rho I_n + Xs Xs^T)^-1 Xs)
        M = rho * np.eye(n) + Xs @ Xs.T
        cM = cho_factor(M, lower=True)
    else:
        M = Xs.T @ Xs + rho * np.eye(p)
        cM = cho_factor(M, lower=True)

    x = np.zeros(p, dtype=np.float64)
    z = np.zeros(p, dtype=np.float64)
    u = np.zeros(p, dtype=np.float64)
    history, times = [], []
    t0 = time.perf_counter()

    for _ in range(max_iter):
        q = Xty + rho * (z - u)
        if use_woodbury:
            x = (q - Xs.T @ cho_solve(cM, Xs @ q)) / rho
        else:
            x = cho_solve(cM, q)
        z_old = z
        z = soft_threshold(x + u, lam / rho)
        u = u + x - z
        history.append(lasso_objective(X, y, z, lam))
        times.append((time.perf_counter() - t0) * 1000.0)
        if float(np.linalg.norm(x - z)) < tol and float(np.linalg.norm(rho * (z - z_old))) < tol:
            break
    return {"beta": z, "history": history, "times_ms": times, "iters": len(history)}


def make_correlated_lasso(
    n: int = 200, p: int = 120, k_sparse: int = 12, corr: float = 0.7, noise: float = 0.5, seed: int = 0
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Generate Toeplitz-correlated Gaussian design matrix (Sigma_ij = corr^|i-j|)."""
    rng = np.random.default_rng(seed)
    idx = np.arange(p)
    Sigma = corr ** np.abs(idx[:, None] - idx[None, :])
    L = np.linalg.cholesky(Sigma + 1e-10 * np.eye(p))
    X = rng.normal(0.0, 1.0, size=(n, p)) @ L.T
    X = (X - X.mean(axis=0)) / np.maximum(X.std(axis=0), 1e-8)

    beta_true = np.zeros(p)
    supp = rng.choice(p, size=min(k_sparse, p), replace=False)
    beta_true[supp] = rng.choice([-1.0, 1.0], size=len(supp)) * rng.uniform(1.0, 2.5, size=len(supp))
    y = X @ beta_true + rng.normal(0.0, noise, size=n)
    lam_max = float(np.max(np.abs(X.T @ y)) / n)
    return X, y, beta_true, 0.15 * lam_max
