"""Solvers for the continuous Sylvester matrix equation A X + X B = C."""
from __future__ import annotations
import numpy as np
from scipy.linalg import schur, solve_sylvester, lu_factor, lu_solve


def generate_stable_sylvester(n: int, cond_scale: float = 1.0, seed: int = 42):
    """Generate Hurwitz-stable A, B (Re(eig) < 0) so A X + X B = C has a unique solution."""
    rng = np.random.default_rng(seed)
    qa, _ = np.linalg.qr(rng.standard_normal((n, n)))
    qb, _ = np.linalg.qr(rng.standard_normal((n, n)))
    # Negative eigenvalues spaced geometrically according to cond_scale
    eigs_a = -np.geomspace(1.0, max(2.0, 10.0 * cond_scale), n)
    eigs_b = -np.geomspace(1.2, max(2.4, 12.0 * cond_scale), n)
    # Add mild non-normality via strict upper triangular perturbation
    ua = np.diag(eigs_a) + 0.15 * np.triu(rng.standard_normal((n, n)), k=1) / np.sqrt(n)
    ub = np.diag(eigs_b) + 0.15 * np.triu(rng.standard_normal((n, n)), k=1) / np.sqrt(n)
    A = qa @ ua @ qa.T
    B = qb @ ub @ qb.T
    X_true = rng.standard_normal((n, n))
    C = A @ X_true + X_true @ B
    return A, B, C, X_true


def solve_bartels_stewart(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Bartels-Stewart algorithm via real Schur decomposition (O(n^3))."""
    R, U = schur(A, output="real")
    S, V = schur(B, output="real")
    # Transform: R Y + Y S = F where F = U^T C V, X = U Y V^T
    F = U.T @ C @ V
    # Solve quasi-triangular Sylvester via SciPy LAPACK trsyl wrapper or direct back-sub
    Y = solve_sylvester(R, S, F)
    return U @ Y @ V.T


def solve_kronecker_direct(A: np.ndarray, B: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Direct Kronecker vectorization (I_n kron A + B^T kron I_n) vec(X) = vec(C) (O(n^6))."""
    n = A.shape[0]
    I = np.eye(n)
    K = np.kron(I, A) + np.kron(B.T, I)
    vec_x = np.linalg.solve(K, C.reshape(-1, order="F"))
    return vec_x.reshape((n, n), order="F")


def solve_smith_doubling(A: np.ndarray, B: np.ndarray, C: np.ndarray, tol: float = 1e-12, max_iter: int = 30) -> np.ndarray:
    """Squared Smith iteration via Cayley transform to discrete-time Sylvester."""
    n = A.shape[0]
    I = np.eye(n)
    # Choose shift p = sqrt(norm(A)*norm(B)) > 0
    p = float(np.sqrt(np.linalg.norm(A, 2) * np.linalg.norm(B, 2)))
    if p <= 0:
        p = 1.0
    inv_Ap = np.linalg.inv(A - p * I)
    inv_Bp = np.linalg.inv(B - p * I)
    Ad = inv_Ap @ (A + p * I)
    Bd = (B + p * I) @ inv_Bp
    X = -2.0 * p * (inv_Ap @ C @ inv_Bp)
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


def solve_adi(A: np.ndarray, B: np.ndarray, C: np.ndarray, tol: float = 1e-11, max_iter: int = 60) -> np.ndarray:
    """Alternating Direction Implicit (ADI) iteration with geometric Wachspress-like shifts."""
    n = A.shape[0]
    I = np.eye(n)
    # Estimate spectral bounds using Gershgorin / norm
    a_max = float(np.linalg.norm(A, 2))
    b_max = float(np.linalg.norm(B, 2))
    a_min = max(0.5, 1.0 / (float(np.linalg.norm(np.linalg.inv(A), 2)) + 1e-12))
    b_min = max(0.5, 1.0 / (float(np.linalg.norm(np.linalg.inv(B), 2)) + 1e-12))
    n_shifts = 8
    p_shifts = -np.geomspace(a_min, a_max, n_shifts)
    q_shifts = -np.geomspace(b_min, b_max, n_shifts)

    X = np.zeros_like(C)
    c_norm = np.linalg.norm(C, "fro") + 1e-15
    for it in range(max_iter):
        p = p_shifts[it % n_shifts]
        q = q_shifts[it % n_shifts]
        # Half-step 1: (A + q I) X_{k+1/2} = C - X_k (B - q I)
        rhs1 = C - X @ (B - q * I)
        X_half = np.linalg.solve(A + q * I, rhs1)
        # Half-step 2: X_{k+1} (B + p I) = C - (A - p I) X_{k+1/2}
        rhs2 = C - (A - p * I) @ X_half
        X = np.linalg.solve((B + p * I).T, rhs2.T).T
        if it % 2 == 1:
            res = np.linalg.norm(A @ X + X @ B - C, "fro") / c_norm
            if res <= tol:
                break
    return X


def relative_residual(A: np.ndarray, B: np.ndarray, C: np.ndarray, X: np.ndarray) -> float:
    denom = (np.linalg.norm(A, "fro") + np.linalg.norm(B, "fro")) * np.linalg.norm(X, "fro") + np.linalg.norm(C, "fro")
    return float(np.linalg.norm(A @ X + X @ B - C, "fro") / max(denom, 1e-15))


SOLVERS = [
    ("Bartels-Stewart (Schur)", solve_bartels_stewart),
    ("Kronecker Direct", solve_kronecker_direct),
    ("Smith Doubling", solve_smith_doubling),
    ("ADI (Cyclic Shifts)", solve_adi),
]
