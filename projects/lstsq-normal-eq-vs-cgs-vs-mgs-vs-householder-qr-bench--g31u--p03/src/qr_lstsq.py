from typing import Tuple
import numpy as np
from scipy.linalg import solve_triangular


def _rel_tol(A: np.ndarray) -> float:
    norm_a = float(np.linalg.norm(A, ord="fro"))
    return max(np.finfo(float).tiny, np.finfo(float).eps * max(A.shape) * norm_a)


def solve_upper_triangular(R: np.ndarray, y: np.ndarray, norm_ref: float) -> np.ndarray:
    """LAPACK triangular solve with scale-relative rank-deficiency guard (V2 fix R2 #8-9)."""
    n = R.shape[0]
    tol = np.finfo(float).eps * n * max(norm_ref, np.finfo(float).tiny)
    if np.any(np.abs(np.diag(R)) <= tol):
        # Return truncated/safe solve via pseudoinverse only if R is numerically singular
        return np.linalg.lstsq(R, y, rcond=None)[0]
    return solve_triangular(R, y, lower=False, check_finite=False)


def solve_normal_eq(A: np.ndarray, b: np.ndarray) -> Tuple[np.ndarray, bool]:
    """Cholesky on A^T A. V2 fix (R1 #11, R2 #7): NO silent SVD fallback; return NaN on failure."""
    A = np.asarray(A, dtype=float)
    b = np.asarray(b, dtype=float)
    ATA = A.T @ A
    ATb = A.T @ b
    try:
        L = np.linalg.cholesky(ATA)
        y = solve_triangular(L, ATb, lower=True, check_finite=False)
        x = solve_triangular(L.T, y, lower=False, check_finite=False)
        return x, True
    except np.linalg.LinAlgError:
        return np.full(A.shape[1], np.nan, dtype=float), False


def qr_cgs(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    A = np.asarray(A, dtype=float)
    m, n = A.shape
    if m < n:
        raise ValueError("Thin QR requires m >= n")
    tol = _rel_tol(A)
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    for j in range(n):
        v = A[:, j].copy()
        for i in range(j):
            R[i, j] = float(np.dot(Q[:, i], A[:, j]))
            v -= R[i, j] * Q[:, i]
        R[j, j] = float(np.linalg.norm(v))
        if R[j, j] > tol:
            Q[:, j] = v / R[j, j]
    return Q, R


def qr_mgs(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    A = np.asarray(A, dtype=float)
    m, n = A.shape
    if m < n:
        raise ValueError("Thin QR requires m >= n")
    tol = _rel_tol(A)
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    V = A.copy()
    for i in range(n):
        R[i, i] = float(np.linalg.norm(V[:, i]))
        if R[i, i] > tol:
            Q[:, i] = V[:, i] / R[i, i]
        for j in range(i + 1, n):
            R[i, j] = float(np.dot(Q[:, i], V[:, j]))
            V[:, j] -= R[i, j] * Q[:, i]
    return Q, R


def solve_mgs_augmented(A: np.ndarray, b: np.ndarray) -> Tuple[np.ndarray, float]:
    """V2 addition (R1 #12): Björck augmented MGS on [A | b] achieving O(eps * kappa) LS stability."""
    A = np.asarray(A, dtype=float)
    b = np.asarray(b, dtype=float)
    m, n = A.shape
    if m < n:
        raise ValueError("Thin QR requires m >= n")
    tol = _rel_tol(A)
    V = np.column_stack([A, b]).astype(float)
    Q = np.zeros((m, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    z = np.zeros(n, dtype=float)
    for i in range(n):
        R[i, i] = float(np.linalg.norm(V[:, i]))
        if R[i, i] > tol:
            Q[:, i] = V[:, i] / R[i, i]
        for j in range(i + 1, n):
            R[i, j] = float(np.dot(Q[:, i], V[:, j]))
            V[:, j] -= R[i, j] * Q[:, i]
        z[i] = float(np.dot(Q[:, i], V[:, n]))
        V[:, n] -= z[i] * Q[:, i]
    x = solve_upper_triangular(R, z, float(np.linalg.norm(A, ord="fro")))
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(n), ord="fro"))
    return x, orth_err


def qr_householder(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    A = np.asarray(A, dtype=float)
    m, n = A.shape
    if m < n:
        raise ValueError("Thin QR requires m >= n")
    tol = _rel_tol(A)
    R = A.copy()
    Q = np.eye(m, dtype=float)
    for k in range(n):
        x = R[k:, k]
        norm_x = float(np.linalg.norm(x))
        if norm_x <= tol:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        v = x.copy()
        v[0] += sign * norm_x
        norm_v = float(np.linalg.norm(v))
        if norm_v <= 0.0:
            continue
        v /= norm_v
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        Q[:, k:] -= 2.0 * np.outer(Q[:, k:] @ v, v)
    return Q[:, :n], R[:n, :n]


def solve_via_qr(A: np.ndarray, b: np.ndarray, qr_fn) -> Tuple[np.ndarray, float]:
    Q, R = qr_fn(A)
    x = solve_upper_triangular(R, Q.T @ b, float(np.linalg.norm(A, ord="fro")))
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(A.shape[1]), ord="fro"))
    return x, orth_err
