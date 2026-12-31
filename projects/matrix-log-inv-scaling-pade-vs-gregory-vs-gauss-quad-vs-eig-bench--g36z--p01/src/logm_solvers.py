import numpy as np
from scipy.linalg import sqrtm, solve

_GL4_NODES, _GL4_WEIGHTS = np.polynomial.legendre.leggauss(4)
_GL4_T = 0.5 * (_GL4_NODES + 1.0)
_GL4_W = 0.5 * _GL4_WEIGHTS

_GL12_NODES, _GL12_WEIGHTS = np.polynomial.legendre.leggauss(12)
_GL12_T = 0.5 * (_GL12_NODES + 1.0)
_GL12_W = 0.5 * _GL12_WEIGHTS

def _validate_spd(A: np.ndarray) -> np.ndarray:
    A = np.asarray(A, dtype=np.float64)
    if A.ndim != 2 or A.shape[0] != A.shape[1] or A.shape[0] == 0:
        raise ValueError("Input must be a non-empty square 2D matrix")
    if not np.all(np.isfinite(A)):
        raise ValueError("Input matrix must be finite")
    if not np.allclose(A, A.T, atol=1e-10, rtol=1e-10):
        raise ValueError("Input matrix must be symmetric for real SPD logm solvers")
    eigs = np.linalg.eigvalsh(0.5 * (A + A.T))
    if np.any(eigs <= 0.0):
        raise ValueError("Input matrix must be strictly positive definite (all eigenvalues > 0)")
    return A

def make_spd_matrix(n: int, kappa: float, rng: np.random.Generator):
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = np.geomspace(1.0, float(kappa), n)
    A = (Q * eigs) @ Q.T
    A = 0.5 * (A + A.T)
    L_exact = (Q * np.log(eigs)) @ Q.T
    L_exact = 0.5 * (L_exact + L_exact.T)
    return A, L_exact

def _inv_scale(A: np.ndarray, tol: float = 0.25, max_s: int = 24):
    X = np.array(A, dtype=np.float64, copy=True)
    I = np.eye(X.shape[0], dtype=np.float64)
    s = 0
    while np.linalg.norm(X - I, ord=1) > tol and s < max_s:
        S = sqrtm(X)
        if np.max(np.abs(np.imag(S))) > 1e-8:
            raise ValueError("Non-real principal square root encountered")
        X = np.real(S)
        s += 1
    return X, s

def logm_iss_pade(A: np.ndarray) -> np.ndarray:
    """Inverse scaling & squaring (tol=0.25) + 4-node Gauss-Legendre [4/4] Pade."""
    A = _validate_spd(A)
    X, s = _inv_scale(A, tol=0.25)
    I = np.eye(X.shape[0], dtype=np.float64)
    Y = X - I
    acc = np.zeros_like(Y)
    for ti, wi in zip(_GL4_T, _GL4_W):
        acc += wi * solve(I + ti * Y, Y)
    return (2.0 ** s) * acc

def logm_gregory(A: np.ndarray, terms: int = 10) -> np.ndarray:
    """Inverse scaling (tol=0.25, aligned with ISS-Pade) + Gregory series."""
    A = _validate_spd(A)
    X, s = _inv_scale(A, tol=0.25)
    I = np.eye(X.shape[0], dtype=np.float64)
    Z = solve(X + I, X - I)
    Z2 = Z @ Z
    acc = np.zeros_like(Z)
    cur = Z.copy()
    for k in range(terms):
        acc += cur / (2 * k + 1)
        cur = cur @ Z2
    return (2.0 ** (s + 1)) * acc

def logm_gauss_quad(A: np.ndarray) -> np.ndarray:
    """Direct 12-node Gauss-Legendre quadrature (no inverse scaling; degrades at high kappa)."""
    A = _validate_spd(A)
    I = np.eye(A.shape[0], dtype=np.float64)
    Y = A - I
    acc = np.zeros_like(Y)
    for ti, wi in zip(_GL12_T, _GL12_W):
        acc += wi * solve(I + ti * Y, Y)
    return acc

def logm_eig_sym(A: np.ndarray) -> np.ndarray:
    """Spectral decomposition V diag(log(lambda)) V^T for SPD matrices."""
    A = _validate_spd(A)
    vals, vecs = np.linalg.eigh(0.5 * (A + A.T))
    return (vecs * np.log(vals)) @ vecs.T

SOLVERS = {
    "ISS-Pade [4/4]": logm_iss_pade,
    "ISS-Gregory (10)": logm_gregory,
    "Direct Gauss-Leg (12)": logm_gauss_quad,
    "Spectral eigh": logm_eig_sym,
}
