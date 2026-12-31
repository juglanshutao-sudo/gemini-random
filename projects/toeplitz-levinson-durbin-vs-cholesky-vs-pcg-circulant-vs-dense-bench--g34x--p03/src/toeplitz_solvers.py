"""Symmetric Positive-Definite (SPD) Toeplitz linear system solvers T x = b (V2 hardened)."""
from __future__ import annotations
import numpy as np
from scipy.linalg import toeplitz, cho_factor, cho_solve, solve_toeplitz


def generate_spd_toeplitz(n: int, decay: str = "kac_murdock", rho: float = 0.85, seed: int = 42):
    """Generate first column c of an SPD Toeplitz matrix T and RHS b."""
    rng = np.random.default_rng(seed)
    idx = np.arange(n, dtype=np.float64)
    if decay == "kac_murdock":
        c = rho ** idx
    elif decay == "algebraic":
        c = 1.0 / ((1.0 + idx) ** 2)
        c[0] += 0.25
    else:
        raise ValueError(f"Unknown decay: {decay}")
    x_true = rng.standard_normal(n)
    b = toeplitz_matvec_fft(c, x_true)
    return c, b, x_true


def _precompute_fft_embedding(c: np.ndarray):
    n = len(c)
    m = 1 << (2 * n - 1).bit_length()
    first_col = np.zeros(m, dtype=np.float64)
    first_col[:n] = c
    if n > 1:
        first_col[m - n + 1:] = c[1:][::-1]
    return m, np.fft.rfft(first_col)


def toeplitz_matvec_fft(c: np.ndarray, x: np.ndarray, fft_cache=None) -> np.ndarray:
    """Exact symmetric Toeplitz matvec T(c) @ x in O(n log n) using 2n circulant embedding."""
    n = len(c)
    m, fc_fft = fft_cache if fft_cache is not None else _precompute_fft_embedding(c)
    x_pad = np.zeros(m, dtype=np.float64)
    x_pad[:n] = x
    y = np.fft.irfft(fc_fft * np.fft.rfft(x_pad), n=m)
    return y[:n]


def solve_levinson_durbin(c: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Symmetric Levinson-Durbin O(n^2) recursion via SciPy Hermitian path."""
    return solve_toeplitz(c, b)


def solve_pcg_strang(c: np.ndarray, b: np.ndarray, tol: float = 1e-11, max_iter: int = 300) -> np.ndarray:
    """Preconditioned Conjugate Gradient with Strang circulant preconditioner & cached FFT."""
    n = len(c)
    s = np.zeros(n, dtype=np.float64)
    s[0] = c[0]
    half = n // 2
    for j in range(1, half):
        s[j] = c[j]
        s[n - j] = c[j]
    if n % 2 == 0 and half > 0:
        s[half] = 0.0
    elif half > 0:
        s[half] = c[half]
        s[n - half] = c[half]
    eigs_s = np.fft.rfft(s).real
    # Purely relative eigenvalue floor (scale-invariant!)
    scale = float(np.max(eigs_s))
    if scale <= 0.0:
        eigs_s = np.ones_like(eigs_s)
    else:
        min_pos = max(scale * 1e-8, np.finfo(np.float64).tiny)
        eigs_s = np.where(eigs_s > min_pos, eigs_s, min_pos)

    fft_cache = _precompute_fft_embedding(c)

    def apply_precond(r: np.ndarray) -> np.ndarray:
        return np.fft.irfft(np.fft.rfft(r) / eigs_s, n=n)

    x = np.zeros(n, dtype=np.float64)
    r = b.copy()
    z = apply_precond(r)
    p = z.copy()
    rz = float(np.dot(r, z))
    b_norm = float(np.linalg.norm(b)) + 1e-30

    for _ in range(max_iter):
        if np.linalg.norm(r) <= tol * b_norm or rz <= 0.0:
            break
        Ap = toeplitz_matvec_fft(c, p, fft_cache=fft_cache)
        pAp = float(np.dot(p, Ap))
        if pAp <= 0.0:
            break
        alpha = rz / pAp
        x += alpha * p
        r -= alpha * Ap
        if np.linalg.norm(r) <= tol * b_norm:
            break
        z = apply_precond(r)
        rz_new = float(np.dot(r, z))
        if rz_new <= 0.0:
            break
        beta = rz_new / rz
        p = z + beta * p
        rz = rz_new
    return x


def solve_cholesky_dense(c: np.ndarray, b: np.ndarray) -> np.ndarray:
    T = toeplitz(c)
    cf, lower = cho_factor(T, lower=True, check_finite=False)
    return cho_solve((cf, lower), b, check_finite=False)


def solve_lu_dense(c: np.ndarray, b: np.ndarray) -> np.ndarray:
    T = toeplitz(c)
    return np.linalg.solve(T, b)


SOLVERS = [
    ("Levinson-Durbin", solve_levinson_durbin),
    ("Strang-Circulant PCG", solve_pcg_strang),
    ("Dense Cholesky", solve_cholesky_dense),
    ("Dense LU", solve_lu_dense),
]
