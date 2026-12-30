"""Dense linear system direct solvers: LU-PP, Cholesky, Householder QR, MGS, CGS, SciPy LAPACK."""
from __future__ import annotations

import numpy as np
from scipy import linalg as spla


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
        y[i] = s if unit_diag else s / L[i, i]
    return y


def solve_lu_pp(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Gaussian elimination with partial pivoting (PA = LU)."""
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
    y = forward_substitute(L, pb, unit_diag=True)
    return back_substitute(U, y)


def solve_cholesky(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Cholesky factorization A = L L^T for symmetric positive definite A."""
    n = A.shape[0]
    L = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        for j in range(i):
            L[i, j] = (A[i, j] - float(np.dot(L[i, :j], L[j, :j]))) / L[j, j]
        diag = A[i, i] - float(np.dot(L[i, :i], L[i, :i]))
        if diag <= 0.0:
            raise np.linalg.LinAlgError("Matrix not positive definite in Cholesky")
        L[i, i] = np.sqrt(diag)
    y = forward_substitute(L, b, unit_diag=False)
    return back_substitute(L.T, y)


def qr_householder(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Householder QR factorization returning explicit Q and R."""
    m, n = A.shape
    R = A.astype(np.float64).copy()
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
    return Q, R


def solve_qr_householder(A: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, float]:
    Q, R = qr_householder(A)
    x = back_substitute(R, Q.T @ b)
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(A.shape[0]), ord="fro"))
    return x, orth_err


def qr_mgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Modified Gram-Schmidt QR."""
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


def solve_qr_mgs(A: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, float]:
    Q, R = qr_mgs(A)
    x = back_substitute(R, Q.T @ b)
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(A.shape[0]), ord="fro"))
    return x, orth_err


def qr_cgs(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Classical Gram-Schmidt QR (included to demonstrate catastrophic orthogonality loss)."""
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


def solve_qr_cgs(A: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, float]:
    Q, R = qr_cgs(A)
    x = back_substitute(R, Q.T @ b)
    orth_err = float(np.linalg.norm(Q.T @ Q - np.eye(A.shape[0]), ord="fro"))
    return x, orth_err


def solve_scipy(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    return spla.solve(A, b, assume_a="pos")


def make_spd_matrix(n: int, cond: float, rng: np.random.Generator) -> np.ndarray:
    """Construct SPD matrix with exact prescribed 2-norm condition number cond."""
    G = rng.standard_normal((n, n))
    Q, _ = np.linalg.qr(G)
    s = np.geomspace(1.0, 1.0 / cond, n)
    A = (Q * s) @ Q.T
    return 0.5 * (A + A.T)
