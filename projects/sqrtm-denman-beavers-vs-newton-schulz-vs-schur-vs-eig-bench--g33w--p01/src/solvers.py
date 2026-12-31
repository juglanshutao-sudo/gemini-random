"""Matrix square root solvers: Denman-Beavers, Scaled DB, Newton-Schulz, Schur-Bjorck."""
from __future__ import annotations
import time
from dataclasses import dataclass
import numpy as np
from scipy.linalg import schur


@dataclass
class SqrtmResult:
    X: np.ndarray
    iters: int
    rel_residual: float
    converged: bool
    wall_ms: float


def _rel_res(A: np.ndarray, X: np.ndarray) -> float:
    denom = float(np.linalg.norm(A, "fro"))
    if denom == 0.0:
        return float(np.linalg.norm(X @ X, "fro"))
    return float(np.linalg.norm(X @ X - A, "fro") / denom)


def denman_beavers(A: np.ndarray, tol: float = 1e-10, max_iter: int = 80, scaled: bool = False) -> SqrtmResult:
    t0 = time.perf_counter()
    n = A.shape[0]
    Y = A.astype(np.float64).copy()
    Z = np.eye(n, dtype=np.float64)
    converged = False
    iters = 0
    for k in range(1, max_iter + 1):
        iters = k
        try:
            if scaled:
                _, logdet_y = np.linalg.slogdet(Y)
                _, logdet_z = np.linalg.slogdet(Z)
                gamma = float(np.exp(-(logdet_y + logdet_z) / (2.0 * n)))
                gamma = min(max(gamma, 1e-6), 1e6)
            else:
                gamma = 1.0
            Y_inv = np.linalg.inv(Y)
            Z_inv = np.linalg.inv(Z)
        except np.linalg.LinAlgError:
            break
        Y_next = 0.5 * (gamma * Y + Z_inv / gamma)
        Z_next = 0.5 * (gamma * Z + Y_inv / gamma)
        diff = float(np.linalg.norm(Y_next - Y, "fro")) / max(float(np.linalg.norm(Y_next, "fro")), 1e-15)
        Y, Z = Y_next, Z_next
        if diff < tol:
            converged = True
            break
    rr = _rel_res(A, Y)
    converged = converged and np.isfinite(rr) and rr < 1e-6
    return SqrtmResult(Y, iters, rr, converged, (time.perf_counter() - t0) * 1000.0)


def newton_schulz_sqrtm(A: np.ndarray, tol: float = 1e-10, max_iter: int = 80) -> SqrtmResult:
    """Coupled Newton-Schulz iteration after Frobenius-norm scaling A / ||A||_F."""
    t0 = time.perf_counter()
    n = A.shape[0]
    scale = float(np.linalg.norm(A, "fro"))
    if scale == 0.0:
        return SqrtmResult(np.zeros_like(A), 0, 0.0, True, (time.perf_counter() - t0) * 1000.0)
    Y = A.astype(np.float64) / scale
    Z = np.eye(n, dtype=np.float64)
    I3 = 3.0 * np.eye(n, dtype=np.float64)
    converged = False
    iters = 0
    for k in range(1, max_iter + 1):
        iters = k
        M = 0.5 * (I3 - Z @ Y)
        Y_next = Y @ M
        Z_next = M @ Z
        if not np.all(np.isfinite(Y_next)):
            break
        diff = float(np.linalg.norm(Y_next - Y, "fro")) / max(float(np.linalg.norm(Y_next, "fro")), 1e-15)
        Y, Z = Y_next, Z_next
        if diff < tol:
            converged = True
            break
    X = Y * np.sqrt(scale)
    rr = _rel_res(A, X)
    converged = converged and np.isfinite(rr) and rr < 1e-6
    return SqrtmResult(X, iters, rr, converged, (time.perf_counter() - t0) * 1000.0)


def schur_bjorck_sqrtm(A: np.ndarray) -> SqrtmResult:
    """Real/Complex Schur decomposition A = Q T Q^H + Bjorck-Hammarling upper-triangular recurrence."""
    t0 = time.perf_counter()
    T, Q = schur(A.astype(np.float64), output="complex")
    n = A.shape[0]
    U = np.zeros((n, n), dtype=np.complex128)
    for i in range(n):
        U[i, i] = np.sqrt(T[i, i])
    for j in range(1, n):
        for i in range(j - 1, -1, -1):
            s = np.dot(U[i, i + 1 : j], U[i + 1 : j, j]) if j > i + 1 else 0.0
            denom = U[i, i] + U[j, j]
            if abs(denom) < 1e-15:
                U[i, j] = 0.0
            else:
                U[i, j] = (T[i, j] - s) / denom
    X_c = Q @ U @ Q.conj().T
    X = X_c.real if np.max(np.abs(X_c.imag)) < 1e-7 else X_c
    rr = float(np.linalg.norm(X @ X - A, "fro") / max(float(np.linalg.norm(A, "fro")), 1e-15))
    return SqrtmResult(X, 1, rr, bool(np.isfinite(rr) and rr < 1e-6), (time.perf_counter() - t0) * 1000.0)


def make_test_matrix(regime: str, n: int = 32, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    if regime == "SPD_WellCond":
        eigs = np.geomspace(1.0, 10.0, n)
        return Q @ np.diag(eigs) @ Q.T
    if regime == "SPD_IllCond_1e4":
        eigs = np.geomspace(1.0, 1e4, n)
        return Q @ np.diag(eigs) @ Q.T
    if regime == "NonNormal_PosSpec":
        R = np.triu(rng.standard_normal((n, n)) * 0.6, 1)
        D = np.diag(np.linspace(1.0, 8.0, n))
        return Q @ (D + R) @ Q.T
    if regime == "NearSingular_1e6":
        eigs = np.geomspace(1e-6, 1.0, n)
        return Q @ np.diag(eigs) @ Q.T
    raise ValueError(f"Unknown regime: {regime}")
