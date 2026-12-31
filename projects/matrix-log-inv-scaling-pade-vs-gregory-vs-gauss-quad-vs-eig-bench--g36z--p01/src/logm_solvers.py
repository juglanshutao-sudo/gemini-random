import numpy as np
from scipy.linalg import sqrtm, solve, lu_factor, lu_solve

def make_spd_matrix(n: int, kappa: float, rng: np.random.Generator) -> np.ndarray:
    Q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    eigs = np.geomspace(1.0, float(kappa), n)
    A = (Q * eigs) @ Q.T
    return 0.5 * (A + A.T)

def _inv_scale(A: np.ndarray, tol: float = 0.25, max_s: int = 24):
    X = np.array(A, dtype=np.float64, copy=True)
    I = np.eye(X.shape[0], dtype=np.float64)
    s = 0
    while np.linalg.norm(X - I, ord=1) > tol and s < max_s:
        X = np.real(sqrtm(X))
        s += 1
    return X, s

def logm_iss_pade(A: np.ndarray) -> np.ndarray:
    """Inverse scaling and squaring with [4/4] Gauss-Legendre Pade approximant."""
    X, s = _inv_scale(A, tol=0.25)
    I = np.eye(X.shape[0], dtype=np.float64)
    Y = X - I
    # 4-point Gauss-Legendre nodes/weights on [0, 1] equivalent to [4/4] Pade for log(I+Y)
    nodes, weights = np.polynomial.legendre.leggauss(4)
    t = 0.5 * (nodes + 1.0)
    w = 0.5 * weights
    acc = np.zeros_like(Y)
    for ti, wi in zip(t, w):
        acc += wi * solve(I + ti * Y, Y)
    return (2.0 ** s) * acc

def logm_gregory(A: np.ndarray, terms: int = 10) -> np.ndarray:
    """Inverse scaling + Gregory series: log(X) = 2 * sum_{k=0}^{m-1} Z^{2k+1}/(2k+1), Z=(X-I)(X+I)^{-1}."""
    X, s = _inv_scale(A, tol=0.35)
    I = np.eye(X.shape[0], dtype=np.float64)
    Z = solve(X + I, X - I)
    Z2 = Z @ Z
    acc = np.zeros_like(Z)
    cur = Z.copy()
    for k in range(terms):
        acc += cur / (2 * k + 1)
        cur = cur @ Z2
    return (2.0 ** (s + 1)) * acc

def logm_gauss_quad(A: np.ndarray, order: int = 12) -> np.ndarray:
    """Direct Gauss-Legendre quadrature on integral_0^1 (A-I)((1-t)I + tA)^{-1} dt (no sqrtm)."""
    A = np.asarray(A, dtype=np.float64)
    I = np.eye(A.shape[0], dtype=np.float64)
    Y = A - I
    nodes, weights = np.polynomial.legendre.leggauss(order)
    t = 0.5 * (nodes + 1.0)
    w = 0.5 * weights
    acc = np.zeros_like(Y)
    for ti, wi in zip(t, w):
        acc += wi * solve(I + ti * Y, Y)
    return acc

def logm_eig_sym(A: np.ndarray) -> np.ndarray:
    """Spectral decomposition V diag(log(lambda)) V^T for SPD matrices."""
    A = 0.5 * (A + A.T)
    vals, vecs = np.linalg.eigh(A)
    if np.any(vals <= 0):
        raise ValueError("Matrix must be strictly positive definite for real symmetric logm.")
    return (vecs * np.log(vals)) @ vecs.T

SOLVERS = {
    "ISS-Pade [4/4]": logm_iss_pade,
    "ISS-Gregory (10)": logm_gregory,
    "Direct Gauss-Leg (12)": logm_gauss_quad,
    "Spectral eigh": logm_eig_sym,
}
