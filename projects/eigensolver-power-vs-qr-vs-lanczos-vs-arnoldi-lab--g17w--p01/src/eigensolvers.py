"""Symmetric Eigenvalue Solvers: Power Iteration, Wilkinson-Shifted QR, Lanczos (Plain & Full-Reorth), SciPy eigh."""
from __future__ import annotations
from typing import Dict, Tuple
import numpy as np
from scipy.linalg import eigh, eigh_tridiagonal


def _validate_sym(A: np.ndarray):
    if A.ndim != 2 or A.shape[0] != A.shape[1] or A.shape[0] == 0:
        raise ValueError("A must be a non-empty square matrix.")


def power_iteration_topk(A: np.ndarray, k: int = 5, max_iter: int = 600, tol: float = 1e-10, seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Top-k eigenpairs of symmetric matrix via Power Iteration with Hotelling deflation."""
    _validate_sym(A)
    n = A.shape[0]
    k_eff = min(k, n)
    rng = np.random.default_rng(seed)
    B = np.array(A, dtype=np.float64, copy=True)
    vals = np.zeros(k_eff, dtype=np.float64)
    vecs = np.zeros((n, k_eff), dtype=np.float64)
    for j in range(k_eff):
        v = rng.normal(size=n)
        v /= np.linalg.norm(v) + 1e-15
        lam = 0.0
        for _ in range(max_iter):
            w = B @ v
            # Orthogonalize against previously found eigenvectors
            if j > 0:
                w -= vecs[:, :j] @ (vecs[:, :j].T @ w)
            nrm = float(np.linalg.norm(w))
            if nrm < 1e-15:
                break
            v_new = w / nrm
            lam_new = float(v_new @ (A @ v_new))
            if abs(lam_new - lam) < tol and float(np.linalg.norm(v_new - v)) < tol:
                v, lam = v_new, lam_new
                break
            v, lam = v_new, lam_new
        vals[j] = lam
        vecs[:, j] = v
        B -= lam * np.outer(v, v)
    order = np.argsort(-vals)
    return vals[order], vecs[:, order]


def householder_tridiagonal(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Reduce symmetric A to tridiagonal T via Householder reflections; return (diag, offdiag)."""
    _validate_sym(A)
    n = A.shape[0]
    T = np.array(A, dtype=np.float64, copy=True)
    for k in range(n - 2):
        x = T[k + 1:, k]
        nrm = float(np.linalg.norm(x))
        if nrm < 1e-15:
            continue
        sgn = 1.0 if x[0] >= 0.0 else -1.0
        u = x.copy()
        u[0] += sgn * nrm
        u_nrm = float(np.linalg.norm(u))
        if u_nrm < 1e-15:
            continue
        u /= u_nrm
        p = 2.0 * (T[k + 1:, k + 1:] @ u)
        K = float(u @ p)
        q = p - K * u
        T[k + 1:, k + 1:] -= np.outer(u, q) + np.outer(q, u)
        T[k + 1, k] = -sgn * nrm
        T[k, k + 1] = -sgn * nrm
        T[k + 2:, k] = 0.0
        T[k, k + 2:] = 0.0
    return np.diag(T).copy(), np.diag(T, 1).copy()


def qr_wilkinson_eigenvalues(A: np.ndarray, max_iter_per_eig: int = 80, tol: float = 1e-12) -> np.ndarray:
    """All eigenvalues of symmetric matrix via Householder tridiagonalization + Wilkinson-shifted QR."""
    _validate_sym(A)
    n = A.shape[0]
    if n == 1:
        return np.array([float(A[0, 0])])
    d, e = householder_tridiagonal(A)
    T = np.diag(d) + np.diag(e, 1) + np.diag(e, -1)
    eigs = []
    m = n
    while m > 1:
        for _ in range(max_iter_per_eig):
            if abs(T[m - 1, m - 2]) <= tol * (abs(T[m - 2, m - 2]) + abs(T[m - 1, m - 1]) + 1e-15):
                break
            # Wilkinson shift from bottom 2x2 block
            a = T[m - 2, m - 2]
            b = T[m - 1, m - 2]
            c = T[m - 1, m - 1]
            delta = 0.5 * (a - c)
            sgn = 1.0 if delta >= 0.0 else -1.0
            mu = c - (b * b) / (delta + sgn * np.sqrt(delta * delta + b * b) + 1e-30)
            Q, R = np.linalg.qr(T[:m, :m] - mu * np.eye(m))
            T[:m, :m] = R @ Q + mu * np.eye(m)
        eigs.append(float(T[m - 1, m - 1]))
        m -= 1
    eigs.append(float(T[0, 0]))
    return np.sort(np.array(eigs, dtype=np.float64))[::-1]


def lanczos_topk(
    A: np.ndarray, m_steps: int = 35, k: int = 5, reorthogonalize: bool = True, seed: int = 42
) -> Tuple[np.ndarray, np.ndarray, Dict[str, float]]:
    """Lanczos tridiagonalization (plain or full Gram-Schmidt reorthogonalization) for top-k eigenpairs."""
    _validate_sym(A)
    n = A.shape[0]
    m = min(m_steps, n)
    rng = np.random.default_rng(seed)
    q = rng.normal(size=n)
    q /= np.linalg.norm(q)
    Q = np.zeros((n, m), dtype=np.float64)
    alphas = np.zeros(m, dtype=np.float64)
    betas = np.zeros(max(0, m - 1), dtype=np.float64)
    actual_m = 0
    for j in range(m):
        Q[:, j] = q
        actual_m = j + 1
        w = A @ q
        if j > 0:
            w -= betas[j - 1] * Q[:, j - 1]
        a = float(q @ w)
        alphas[j] = a
        w -= a * q
        if reorthogonalize and j > 0:
            # Twice-is-enough classical Gram-Schmidt
            for _ in range(2):
                h = Q[:, :j + 1].T @ w
                w -= Q[:, :j + 1] @ h
        b = float(np.linalg.norm(w))
        if j < m - 1:
            if b < 1e-13:
                break
            betas[j] = b
            q = w / b
    Q_used = Q[:, :actual_m]
    orth_loss = float(np.max(np.abs(Q_used.T @ Q_used - np.eye(actual_m))))
    t_vals, t_vecs = eigh_tridiagonal(alphas[:actual_m], betas[:max(0, actual_m - 1)])
    idx = np.argsort(-t_vals)[:min(k, actual_m)]
    vals = t_vals[idx]
    vecs = Q_used @ t_vecs[:, idx]
    return vals, vecs, {"orth_loss": orth_loss, "steps_used": actual_m}


def generate_symmetric_spectrum(regime: str, n: int = 120, seed: int = 42) -> Tuple[np.ndarray, np.ndarray]:
    """Generate symmetric matrix A = Q diag(lam) Q^T with known exact eigenvalues."""
    rng = np.random.default_rng(seed)
    G = rng.normal(size=(n, n))
    Q, _ = np.linalg.qr(G)
    if regime == "well_separated":
        eigs = np.linspace(1.0, 20.0, n)[::-1]
        eigs[:5] = np.array([35.0, 28.0, 24.0, 21.5, 20.2])
    elif regime == "clustered_top":
        eigs = np.linspace(0.5, 5.0, n)[::-1]
        eigs[:5] = np.array([10.0, 9.95, 9.90, 9.82, 9.70])
    elif regime == "geometric_stiff":
        eigs = np.geomspace(1e3, 1e-3, n)
    else:
        raise ValueError(regime)
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    return A, np.sort(eigs)[::-1]
