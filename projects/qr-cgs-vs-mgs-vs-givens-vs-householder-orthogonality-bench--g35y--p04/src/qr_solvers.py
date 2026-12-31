"""QR Factorization 4-Method Engine: CGS, MGS, Givens Rotations, Householder Reflections."""
from __future__ import annotations
import math
from typing import Tuple
import numpy as np


def qr_cgs(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Classical Gram-Schmidt (CGS)."""
    A = np.asarray(A, dtype=np.float64)
    m, n = A.shape
    Q = np.zeros((m, n), dtype=np.float64)
    R = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        v = A[:, j].copy()
        if j > 0:
            r = Q[:, :j].T @ v
            R[:j, j] = r
            v = v - Q[:, :j] @ r
        nrm = float(np.linalg.norm(v))
        R[j, j] = nrm
        if nrm > 0.0:
            Q[:, j] = v / nrm
    return Q, R


def qr_mgs(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Modified Gram-Schmidt (MGS)."""
    A = np.asarray(A, dtype=np.float64)
    m, n = A.shape
    V = A.copy()
    Q = np.zeros((m, n), dtype=np.float64)
    R = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        nrm = float(np.linalg.norm(V[:, i]))
        R[i, i] = nrm
        if nrm > 0.0:
            Q[:, i] = V[:, i] / nrm
        if i + 1 < n:
            r_row = Q[:, i] @ V[:, i + 1 :]
            R[i, i + 1 :] = r_row
            V[:, i + 1 :] -= np.outer(Q[:, i], r_row)
    return Q, R


def qr_givens(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Givens Rotations QR factorization."""
    A = np.asarray(A, dtype=np.float64)
    m, n = A.shape
    R = A.copy()
    Q = np.eye(m, dtype=np.float64)
    for j in range(n):
        for i in range(m - 1, j, -1):
            b = R[i, j]
            if b == 0.0:
                continue
            a = R[i - 1, j]
            r = math.hypot(a, b)
            c = a / r
            s = -b / r
            # Apply rotation to rows i-1, i of R[:, j:]
            r1 = R[i - 1, j:].copy()
            r2 = R[i, j:].copy()
            R[i - 1, j:] = c * r1 - s * r2
            R[i, j:] = s * r1 + c * r2
            R[i, j] = 0.0
            # Accumulate Q[:, i-1:i+1]
            q1 = Q[:, i - 1].copy()
            q2 = Q[:, i].copy()
            Q[:, i - 1] = c * q1 - s * q2
            Q[:, i] = s * q1 + c * q2
    return Q[:, :n], R[:n, :n]


def qr_householder(A: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Householder Reflections QR factorization."""
    A = np.asarray(A, dtype=np.float64)
    m, n = A.shape
    R = A.copy()
    Q = np.eye(m, dtype=np.float64)
    for k in range(min(m, n)):
        x = R[k:, k]
        norm_x = float(np.linalg.norm(x))
        if norm_x == 0.0:
            continue
        sign = 1.0 if x[0] >= 0.0 else -1.0
        v = x.copy()
        v[0] += sign * norm_x
        v_norm = float(np.linalg.norm(v))
        if v_norm == 0.0:
            continue
        v /= v_norm
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        Q[:, k:] -= 2.0 * np.outer(Q[:, k:] @ v, v)
    return Q[:, :n], R[:n, :n]


SOLVERS = {
    "Classical GS (CGS)": qr_cgs,
    "Modified GS (MGS)": qr_mgs,
    "Givens Rotations": qr_givens,
    "Householder Reflect.": qr_householder,
}
