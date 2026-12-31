from typing import List, Tuple
import numpy as np
from scipy.linalg import solve_triangular


def _validate_system(A: np.ndarray, b: np.ndarray, diag_tol: float = 1e-15) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    A = np.asarray(A, dtype=float)
    b = np.asarray(b, dtype=float)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError("A must be a square 2D matrix")
    if b.ndim != 1 or b.shape[0] != A.shape[0]:
        raise ValueError("b length must match A")
    d = np.diag(A)
    if np.any(np.abs(d) <= diag_tol):
        raise ValueError("Matrix A has zero or near-zero diagonal entry; stationary splitting undefined")
    return A, b, d


def jacobi_solve(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_sweeps: int = 800) -> Tuple[np.ndarray, int, int, List[float], bool]:
    A, b, d = _validate_system(A, b)
    R = A - np.diag(d)
    x = np.zeros_like(b, dtype=float)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for it in range(1, max_sweeps + 1):
        x = (b - R @ x) / d
        res = float(np.linalg.norm(b - A @ x) / bnorm)
        hist.append(res)
        if not np.isfinite(res):
            return x, it, it, hist, False
        if res < tol:
            return x, it, it, hist, True
    return x, max_sweeps, max_sweeps, hist, False


def sor_solve(A: np.ndarray, b: np.ndarray, omega: float = 1.0, tol: float = 1e-8, max_sweeps: int = 800) -> Tuple[np.ndarray, int, int, List[float], bool]:
    """BLAS-backed triangular-split SOR (V2 fix R1 #6: same execution tier as Jacobi)."""
    if not (0.0 < omega < 2.0):
        raise ValueError("omega must satisfy 0 < omega < 2 (Ostrowski-Reich)")
    A, b, d = _validate_system(A, b)
    L = np.tril(A, k=-1)
    U = np.triu(A, k=1)
    M = np.diag(d) + omega * L
    N = (1.0 - omega) * np.diag(d) - omega * U
    wb = omega * b
    x = np.zeros_like(b, dtype=float)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    for it in range(1, max_sweeps + 1):
        rhs = N @ x + wb
        x = solve_triangular(M, rhs, lower=True, check_finite=False)
        res = float(np.linalg.norm(b - A @ x) / bnorm)
        hist.append(res)
        if not np.isfinite(res):
            return x, it, it, hist, False
        if res < tol:
            return x, it, it, hist, True
    return x, max_sweeps, max_sweeps, hist, False


def gauss_seidel_solve(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_sweeps: int = 800) -> Tuple[np.ndarray, int, int, List[float], bool]:
    return sor_solve(A, b, omega=1.0, tol=tol, max_sweeps=max_sweeps)


def ssor_solve(A: np.ndarray, b: np.ndarray, omega: float = 1.0, tol: float = 1e-8, max_sweeps: int = 800) -> Tuple[np.ndarray, int, int, List[float], bool]:
    """BLAS-backed SSOR; each iteration performs 2 triangular sweeps (forward + backward)."""
    if not (0.0 < omega < 2.0):
        raise ValueError("omega must satisfy 0 < omega < 2")
    A, b, d = _validate_system(A, b)
    L = np.tril(A, k=-1)
    U = np.triu(A, k=1)
    M_f = np.diag(d) + omega * L
    N_f = (1.0 - omega) * np.diag(d) - omega * U
    M_b = np.diag(d) + omega * U
    N_b = (1.0 - omega) * np.diag(d) - omega * L
    wb = omega * b
    x = np.zeros_like(b, dtype=float)
    bnorm = max(1e-15, float(np.linalg.norm(b)))
    hist: List[float] = []
    max_iters = max(1, max_sweeps // 2)
    for it in range(1, max_iters + 1):
        # Forward sweep
        x = solve_triangular(M_f, N_f @ x + wb, lower=True, check_finite=False)
        res_f = float(np.linalg.norm(b - A @ x) / bnorm)
        hist.append(res_f)
        if res_f < tol:
            return x, it, 2 * it - 1, hist, True
        # Backward sweep
        x = solve_triangular(M_b, N_b @ x + wb, lower=False, check_finite=False)
        res_b = float(np.linalg.norm(b - A @ x) / bnorm)
        hist.append(res_b)
        if not np.isfinite(res_b):
            return x, it, 2 * it, hist, False
        if res_b < tol:
            return x, it, 2 * it, hist, True
    return x, max_iters, 2 * max_iters, hist, False


def jacobi_spectral_radius(A: np.ndarray) -> Tuple[float, bool]:
    A, _, d = _validate_system(A, np.zeros(A.shape[0]))
    B_J = -np.diag(1.0 / d) @ (A - np.diag(d))
    eigs = np.linalg.eigvals(B_J)
    rho = float(np.max(np.abs(eigs)))
    is_real_spec = bool(np.max(np.abs(np.imag(eigs))) < 1e-8)
    return rho, is_real_spec


def optimal_sor_omega(A: np.ndarray) -> float:
    """Young's optimal SOR omega for consistently ordered (Property A) matrices with rho(B_J) < 1."""
    rho, is_real_spec = jacobi_spectral_radius(A)
    if rho >= 1.0:
        raise ValueError(f"Jacobi iteration matrix diverges (rho={rho:.4f} >= 1.0)")
    if not is_real_spec:
        raise ValueError("Jacobi iteration matrix has complex eigenvalues; Young's formula requires real spectrum")
    return float(2.0 / (1.0 + np.sqrt(1.0 - rho * rho)))


def tune_ssor_omega(A: np.ndarray, b: np.ndarray, tol: float = 1e-8, max_sweeps: int = 800) -> float:
    """Empirical grid search for SSOR omega (since Young's SOR omega* is suboptimal for SSOR)."""
    best_w, best_sw = 1.0, max_sweeps + 1
    for w in [0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6]:
        _, _, sw, _, ok = ssor_solve(A, b, omega=w, tol=tol, max_sweeps=max_sweeps)
        if ok and sw < best_sw:
            best_sw = sw
            best_w = w
    return best_w
