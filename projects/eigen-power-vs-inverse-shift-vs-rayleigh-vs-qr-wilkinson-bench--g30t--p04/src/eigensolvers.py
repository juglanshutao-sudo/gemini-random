"""Symmetric Eigenvalue Solvers: Power Iteration, Shift-and-Invert, Rayleigh Quotient Iteration, and Wilkinson-Shift QR."""
import numpy as np


def power_iteration(A: np.ndarray, v0: np.ndarray, tol: float = 1e-10, max_iter: int = 500):
    v = v0 / np.linalg.norm(v0)
    history = []
    lam = float(v @ (A @ v))
    for k in range(1, max_iter + 1):
        w = A @ v
        v = w / np.linalg.norm(w)
        lam = float(v @ (A @ v))
        res = float(np.linalg.norm(A @ v - lam * v))
        history.append(res)
        if res < tol:
            return lam, v, k, history
    return lam, v, max_iter, history


def inverse_shift_iteration(A: np.ndarray, v0: np.ndarray, sigma: float, tol: float = 1e-10, max_iter: int = 500):
    n = A.shape[0]
    v = v0 / np.linalg.norm(v0)
    M = A - sigma * np.eye(n)
    # Regularize slightly if sigma hits an exact eigenvalue
    history = []
    lam = float(v @ (A @ v))
    for k in range(1, max_iter + 1):
        try:
            w = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            w = np.linalg.lstsq(M, v, rcond=None)[0]
        v = w / np.linalg.norm(w)
        lam = float(v @ (A @ v))
        res = float(np.linalg.norm(A @ v - lam * v))
        history.append(res)
        if res < tol:
            return lam, v, k, history
    return lam, v, max_iter, history


def rayleigh_quotient_iteration(A: np.ndarray, v0: np.ndarray, sigma0: float = None, tol: float = 1e-10, max_iter: int = 100):
    n = A.shape[0]
    v = v0 / np.linalg.norm(v0)
    lam = float(sigma0) if sigma0 is not None else float(v @ (A @ v))
    history = []
    for k in range(1, max_iter + 1):
        M = A - lam * np.eye(n)
        try:
            w = np.linalg.solve(M, v)
        except np.linalg.LinAlgError:
            history.append(0.0)
            return lam, v, k, history
        nrm = np.linalg.norm(w)
        if not np.isfinite(nrm) or nrm == 0.0:
            history.append(0.0)
            return lam, v, k, history
        v = w / nrm
        lam = float(v @ (A @ v))
        res = float(np.linalg.norm(A @ v - lam * v))
        history.append(res)
        if res < tol:
            return lam, v, k, history
    return lam, v, max_iter, history


def householder_tridiagonalize(A: np.ndarray) -> np.ndarray:
    """Reduce symmetric A to tridiagonal form T via orthogonal Householder reflections."""
    T = np.array(A, dtype=float, copy=True)
    n = T.shape[0]
    for k in range(n - 2):
        x = T[k + 1 :, k]
        norm_x = np.linalg.norm(x)
        if norm_x < 1e-15:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        v = x.copy()
        v[0] += sign * norm_x
        v /= np.linalg.norm(v)
        # Symmetric rank-2 update: T_sub <- T_sub - v w^T - w v^T
        sub = T[k + 1 :, k + 1 :]
        p = 2.0 * (sub @ v)
        w = p - float(v @ p) * v
        T[k + 1 :, k + 1 :] = sub - np.outer(v, w) - np.outer(w, v)
        T[k + 1, k] = -sign * norm_x
        T[k, k + 1] = -sign * norm_x
        T[k + 2 :, k] = 0.0
        T[k, k + 2 :] = 0.0
    return T


def qr_wilkinson_symmetric(A: np.ndarray, tol: float = 1e-11, max_iter: int = 2000):
    """Full-spectrum Symmetric Eigenvalue Solver: Householder Tridiagonalization + Wilkinson-Shift QR with Deflation."""
    T = householder_tridiagonalize(A)
    n = T.shape[0]
    evals = []
    iters = 0
    m = n
    while m > 1 and iters < max_iter:
        if abs(T[m - 1, m - 2]) <= tol * (abs(T[m - 2, m - 2]) + abs(T[m - 1, m - 1]) + 1e-15):
            evals.append(float(T[m - 1, m - 1]))
            m -= 1
            continue
        # Wilkinson shift from trailing 2x2 block
        a = T[m - 2, m - 2]
        b = T[m - 2, m - 1]
        c = T[m - 1, m - 1]
        delta = 0.5 * (a - c)
        sign_d = 1.0 if delta >= 0.0 else -1.0
        mu = c - sign_d * (b * b) / (abs(delta) + np.hypot(delta, b) + 1e-30)
        Q, R = np.linalg.qr(T[:m, :m] - mu * np.eye(m))
        T[:m, :m] = R @ Q + mu * np.eye(m)
        iters += 1
    while m > 0:
        evals.append(float(T[m - 1, m - 1]))
        m -= 1
    return np.sort(np.array(evals, dtype=float)), iters
