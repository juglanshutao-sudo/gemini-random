"""Dense linear system direct solvers (V2): LU-PP, vectorized Cholesky, implicit/explicit Householder QR, MGS, CGS, SciPy LAPACK."""
from __future__ import annotations

import numpy as np
from scipy import linalg as spla


def _validate_square(A: np.ndarray, b: np.ndarray):
    if A.ndim != 2 or A.shape[0] != A.shape[1] or b.ndim != 1 or A.shape[0] != b.shape[0]:
        raise ValueError("A must be square (n, n) and b must have shape (n,)")


def back_substitute(U: np.ndarray, y: np.ndarray) -> np.ndarray:
    n = U.shape[0]
    x = np.zeros(n, dtype=np.float64)
    for i in range(n - 1, -1, -1):
        s = y[i] - float(np.dot(U[i, i + 1 :], x[i + 1 :]))
        if abs(U[i, i]) < 1e-300:
            raise np.linalg.LinAlgError("Singular upper triangular matrix")
        x[i] = s / U[i, i]
    return x


def forward_substitute(L: np.ndarray, b: np.ndarray, unit_diag: bool = False) -> np.ndarray:
    n = L.shape[0]
    y = np.zeros(n, dtype=np.float64)
    for i in range(n):
        s = b[i] - float(np.dot(L[i, :i], y[:i]))
        if unit_diag:
            y[i] = s
        else:
            if abs(L[i, i]) < 1e-300:
                raise np.linalg.LinAlgError("Singular lower triangular matrix")
            y[i] = s / L[i, i]
    return y


def solve_lu_pp(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Gaussian elimination with partial pivoting (PA = LU)."""
    _validate_square(A, b)
    n = A.shape[0]
    U = A.astype(np.float64).copy()
    L = np.eye(n, dtype=np.float64)
    pb = b.astype(np.float64).copy()
    for k in range(n - 1):
        piv = k + int(np.argmax(np.abs(U[k:, k])))
        if abs(U[piv, k]) < 1e-300:
            raise np.linalg.LinAlgError("Zero pivot in LU")
        if piv != k:
            U[[k, piv], k:] = U[[piv, k], k:]
            pb[[k, piv]] = pb[[piv, k]]
            if k > 0:
                L[[k, piv], :k] = L[[piv, k], :k]
        factors = U[k + 1 :, k] / U[k, k]
        L[k + 1 :, k] = factors
        U[k + 1 :, k:] -= np.outer(factors, U[k, k:])
        U[k + 1 :, k] = 0.0
    y = forward_substitute(L, pb, unit_diag=True)
    return back_substitute(U, y)


def solve_cholesky(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Vectorized column-oriented Cholesky A = L L^T for SPD matrices."""
    _validate_square(A, b)
    if not np.allclose(A, A.T, rtol=1e-10, atol=1e-12):
        raise np.linalg.LinAlgError("Matrix is not symmetric")
    n = A.shape[0]
    L = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        diag = A[j, j] - float(np.dot(L[j, :j], L[j, :j]))
        if diag <= 0.0:
            raise np.linalg.LinAlgError("Matrix not positive definite in Cholesky")
        ljj = float(np.sqrt(diag))
        L[j, j] = ljj
        if j + 1 < n:
            L[j + 1 :, j] = (A[j + 1 :, j] - L[j + 1 :, :j] @ L[j, :j]) / ljj
    y = forward_substitute(L, b, unit_diag=False)
    return back_substitute(L.T, y)


def qr_householder(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Explicit Householder QR factorization returning Q (m, m) and R (m, n)."""
    m, n = A.shape
    R = A.astype(np.float64).copy()
    Q = np.eye(m, dtype=np.float64)
    for k in range(min(m, n)):
        x = R[k:, k]
        scale = float(np.max(np.abs(x)))
        if scale == 0.0:
            continue
        xs = x / scale
        norm_x = float(np.linalg.norm(xs))
        sign = 1.0 if xs[0] >= 0.0 else -1.0
        v = xs.copy()
        v[0] += sign * norm_x
        v /= float(np.linalg.norm(v))
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        Q[:, k:] -= 2.0 * np.outer(Q[:, k:] @ v, v)
    return Q, R


def solve_qr_householder_implicit(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Solve Ax=b via implicit Householder reflectors applied directly to b (no explicit Q)."""
    _validate_square(A, b)
    n = A.shape[0]
    R = A.astype(np.float64).copy()
    y = b.astype(np.float64).copy()
    for k in range(n):
        x = R[k:, k]
        scale = float(np.max(np.abs(x)))
        if scale == 0.0:
            continue
        xs = x / scale
        norm_x = float(np.linalg.norm(xs))
        sign = 1.0 if xs[0] >= 0.0 else -1.0
        v = xs.copy()
        v[0] += sign * norm_x
        v /= float(np.linalg.norm(v))
        R[k:, k:] -= 2.0 * np.outer(v, v @ R[k:, k:])
        y[k:] -= 2.0 * v * float(np.dot(v, y[k:]))
    return back_substitute(R, y)


def solve_qr_householder(A: np.ndarray, b: np.ndarray, compute_orth: bool = False):
    if not compute_orth:
        return solve_qr_householder_implicit(A, b)
    Q, R = qr_householder(A)
    x = back_substitute(R, Q.T @ b)
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(Q.shape[1]), ord="fro"))
    return x, orth_err


def qr_mgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    Q = A.astype(np.float64).copy()
    R = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        for i in range(j):
            r = float(np.dot(Q[:, i], Q[:, j]))
            R[i, j] = r
            Q[:, j] -= r * Q[:, i]
        rjj = float(np.linalg.norm(Q[:, j]))
        if rjj < 1e-300:
            raise np.linalg.LinAlgError("Rank deficient in MGS")
        R[j, j] = rjj
        Q[:, j] /= rjj
    return Q, R


def solve_qr_mgs(A: np.ndarray, b: np.ndarray, compute_orth: bool = False):
    Q, R = qr_mgs(A)
    x = back_substitute(R, Q.T @ b)
    if not compute_orth:
        return x
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(Q.shape[1]), ord="fro"))
    return x, orth_err


def qr_cgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m, n = A.shape
    Q = np.zeros((m, n), dtype=np.float64)
    R = np.zeros((n, n), dtype=np.float64)
    for j in range(n):
        v = A[:, j].astype(np.float64).copy()
        if j > 0:
            r = Q[:, :j].T @ v
            R[:j, j] = r
            v = v - Q[:, :j] @ r
        rjj = float(np.linalg.norm(v))
        if rjj < 1e-300:
            raise np.linalg.LinAlgError("Rank deficient in CGS")
        R[j, j] = rjj
        Q[:, j] = v / rjj
    return Q, R


def solve_qr_cgs(A: np.ndarray, b: np.ndarray, compute_orth: bool = False):
    Q, R = qr_cgs(A)
    x = back_substitute(R, Q.T @ b)
    if not compute_orth:
        return x
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(Q.shape[1]), ord="fro"))
    return x, orth_err


def solve_scipy(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    return spla.solve(A, b, assume_a="pos")


def make_spd_matrix(n: int, cond: float, rng: np.random.Generator) -> np.ndarray:
    G = rng.standard_normal((n, n))
    Q, _ = np.linalg.qr(G)
    s = np.geomspace(1.0, 1.0 / cond, n)
    A = (Q * s) @ Q.T
    return 0.5 * (A + A.T)
