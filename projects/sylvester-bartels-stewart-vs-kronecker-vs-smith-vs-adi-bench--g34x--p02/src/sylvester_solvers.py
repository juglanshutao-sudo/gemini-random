"""Solvers for the continuous Sylvester matrix equation A X + X B = C (V2 hardened)."""
from __future__ import annotations
import numpy as np
from scipy.linalg import schur, lu_factor, lu_solve
from scipy.linalg.lapack import dtrsyl


def generate_stable_sylvester(n: int, cond_scale: float = 1.0, seed: int = 42):
    """Generate Hurwitz-stable A, B (Re(eig) < 0) so A X + X B = C has a unique solution."""
    rng = np.random.default_rng(seed)
    qa, _ = np.linalg.qr(rng.standard_normal((n, n)))
    qb, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs_a = -np.geomspace(1.0, max(2.0, 10.0 * cond_scale), n)
    eigs_b = -np.geomspace(1.2, max(2.4, 12.0 * cond_scale), n)
    ua = np.diag(eigs_a) + 0.15 * np.triu(rng.standard_normal((n, n)), k=1) / np.sqrt(n)
    ub = np.diag(eigs_b) + 0.15 * np.triu(rng.standard_normal((n, n)), k=1) / np.sqrt(n)
    A = qa @ ua @ qa.T
    B = qb @ ub @ qb.T
    X_true = rng.standard_normal((n, n))
    C = A @ X_true + X_true @ B
    return A, B, C, X_true


def relative_residual(A: np.ndarray, B: np.ndarray, C: np.ndarray, X: np.ndarray) -> float:
    denom = (np.linalg.norm(A, "fro") + np.linalg.norm(B, "fro")) * np.linalg.norm(X, "fro") + np.linalg.norm(C, "fro")
    return float(np.linalg.norm(A @ X + X @ B - C, "fro") / max(denom, 1e-15))


def solve_bartels_stewart(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Bartels-Stewart algorithm via real Schur decomposition + direct LAPACK dtrsyl (no double Schur)."""
    R, U = schur(A, output="real")
    S, V = schur(B, output="real")
    F = U.T @ C @ V
    Y, scale, info = dtrsyl(R, S, F)
    if info < 0:
        raise RuntimeError(f"LAPACK dtrsyl error: info={info}")
    if scale != 1.0:
        Y = Y / scale
    return U @ Y @ V.T


def solve_kronecker_direct(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Direct Kronecker vectorization (I_n kron A + B^T kron I_n) vec(X) = vec(C) (O(n^6))."""
    n = A.shape[0]
    I = np.eye(n)
    K = np.kron(I, A) + np.kron(B.T, I)
    vec_x = np.linalg.solve(K, C.reshape(-1, order="F"))
    return vec_x.reshape((n, n), order="F")


def solve_smith_doubling(A: np.ndarray, B: np.ndarray, C: np.ndarray, tol: float = 1e-12, max_iter: int = 35) -> np.ndarray:
    """Squared Smith iteration via Cayley transform using LU solves (no explicit inv())."""
    n = A.shape[0]
    I = np.eye(n)
    eig_a = np.abs(np.linalg.eigvals(A))
    eig_b = np.abs(np.linalg.eigvals(B))
    p = float(np.sqrt(np.sqrt(np.min(eig_a) * np.max(eig_a)) * np.sqrt(np.min(eig_b) * np.max(eig_b))))
    if not np.isfinite(p) or p <= 0.0:
        p = 1.0
    lu_a = lu_factor(A - p * I, check_finite=False)
    lu_bt = lu_factor((B - p * I).T, check_finite=False)
    Ad = lu_solve(lu_a, A + p * I, check_finite=False)
    Bd = lu_solve(lu_bt, (B + p * I).T, check_finite=False).T
    tmp = lu_solve(lu_a, C, check_finite=False)
    X = -2.0 * p * lu_solve(lu_bt, tmp.T, check_finite=False).T
    Ak = Ad.copy()
    Bk = Bd.copy()
    for _ in range(max_iter):
        delta = Ak @ X @ Bk
        X = X + delta
        if np.linalg.norm(delta, "fro") <= tol * (np.linalg.norm(X, "fro") + 1e-15):
            break
        Ak = Ak @ Ak
        Bk = Bk @ Bk
    return X


def solve_adi(A: np.ndarray, B: np.ndarray, C: np.ndarray, tol: float = 1e-11, max_iter: int = 64) -> np.ndarray:
    """Alternating Direction Implicit (ADI) with spectral shifts (complex-safe) & cached LU factors."""
    n = A.shape[0]
    I = np.eye(n)
    eigs_a = np.linalg.eigvals(A)
    eigs_b = np.linalg.eigvals(B)
    # Use spectral magnitude bounds (no 0.5 hard floor, no inv())
    a_min = max(1e-6, float(np.min(np.abs(eigs_a))))
    a_max = max(a_min * 1.01, float(np.max(np.abs(eigs_a))))
    b_min = max(1e-6, float(np.min(np.abs(eigs_b))))
    b_max = max(b_min * 1.01, float(np.max(np.abs(eigs_b))))
    has_large_imag = (np.max(np.abs(eigs_a.imag)) > 2.0 * np.max(np.abs(eigs_a.real))) or (
        np.max(np.abs(eigs_b.imag)) > 2.0 * np.max(np.abs(eigs_b.real))
    )
    if has_large_imag:
        # Use complex Ritz/eigenvalue shifts from -eigs for oscillatory Hurwitz spectra
        n_shifts = min(8, n)
        idx_a = np.linspace(0, n - 1, n_shifts, dtype=int)
        idx_b = np.linspace(0, n - 1, n_shifts, dtype=int)
        p_shifts = np.sort_complex(eigs_a)[idx_a]
        q_shifts = np.sort_complex(eigs_b)[idx_b]
    else:
        n_shifts = 8
        p_shifts = -np.geomspace(a_min, a_max, n_shifts)
        q_shifts = -np.geomspace(b_min, b_max, n_shifts)

    # Pre-factorize cyclic shift matrices with lu_factor
    lu_a_list = [lu_factor(A + q * I, check_finite=False) for q in q_shifts]
    lu_bt_list = [lu_factor((B + p * I).T, check_finite=False) for p in p_shifts]

    X = np.zeros_like(C, dtype=np.complex128 if has_large_imag else np.float64)
    for it in range(max_iter):
        k = it % n_shifts
        p = p_shifts[k]
        q = q_shifts[k]
        rhs1 = C - X @ (B - q * I)
        X_half = lu_solve(lu_a_list[k], rhs1, check_finite=False)
        rhs2 = C - (A - p * I) @ X_half
        X = lu_solve(lu_bt_list[k], rhs2.T, check_finite=False).T
        if it % 2 == 1:
            if relative_residual(A, B, C, X.real if has_large_imag else X) <= tol:
                break
    return X.real if has_large_imag else X


SOLVERS = [
    ("Bartels-Stewart (Schur)", solve_bartels_stewart),
    ("Kronecker Direct", solve_kronecker_direct),
    ("Smith Doubling", solve_smith_doubling),
    ("ADI (Cached-LU Shifts)", solve_adi),
]
