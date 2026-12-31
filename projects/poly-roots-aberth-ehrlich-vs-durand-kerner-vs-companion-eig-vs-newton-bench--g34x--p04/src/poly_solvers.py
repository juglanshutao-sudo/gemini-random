"""Simultaneous and deflation polynomial root-finding solvers (monic descending coefficients)."""
from __future__ import annotations
import numpy as np


def poly_from_roots(roots: np.ndarray) -> np.ndarray:
    """Return monic polynomial coefficients [1, c_{n-1}, ..., c_0] from roots."""
    return np.poly(roots).astype(np.complex128)


def generate_polynomial(deg: int, family: str = "unit_circle", seed: int = 42):
    """Generate test polynomial and known exact roots."""
    rng = np.random.default_rng(seed)
    if family == "unit_circle":
        angles = np.linspace(0, 2 * np.pi, deg, endpoint=False) + rng.uniform(-0.08, 0.08, deg)
        radii = rng.uniform(0.7, 1.3, deg)
        roots = radii * np.exp(1j * angles)
    elif family == "chebyshev_like":
        k = np.arange(1, deg + 1)
        roots = np.cos((2 * k - 1) * np.pi / (2 * deg)) + 0.02j * rng.standard_normal(deg)
    elif family == "clustered":
        # Pairs of closely spaced roots (harder conditioning)
        roots = []
        for i in range(deg):
            base_ang = 2 * np.pi * (i // 2) / max(1, (deg + 1) // 2)
            offset = (0.04 if i % 2 == 0 else -0.04) * np.exp(1j * (base_ang + 0.3))
            roots.append(np.exp(1j * base_ang) + offset)
        roots = np.array(roots, dtype=np.complex128)
    else:
        raise ValueError(f"Unknown family: {family}")
    coeffs = poly_from_roots(roots)
    return coeffs, roots


def _horner_eval_deriv(coeffs: np.ndarray, z: np.ndarray):
    """Evaluate monic polynomial P(z) and P'(z) vectorized via Horner's rule."""
    p = np.ones_like(z, dtype=np.complex128) * coeffs[0]
    dp = np.zeros_like(z, dtype=np.complex128)
    for c in coeffs[1:]:
        dp = dp * z + p
        p = p * z + c
    return p, dp


def _cauchy_initial_circle(coeffs: np.ndarray) -> np.ndarray:
    """Cauchy radius bound + asymmetric phase shift for initial root guesses."""
    n = len(coeffs) - 1
    r = 1.0 + float(np.max(np.abs(coeffs[1:] / coeffs[0])))
    r = min(r, 2.5)
    angles = (2.0 * np.pi * np.arange(n) / n) + 0.123456
    return r * np.exp(1j * angles)


def solve_aberth_ehrlich(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 200) -> np.ndarray:
    """Aberth-Ehrlich cubic-convergence simultaneous root finder."""
    c = coeffs / coeffs[0]
    n = len(c) - 1
    z = _cauchy_initial_circle(c)
    for _ in range(max_iter):
        p, dp = _horner_eval_deriv(c, z)
        # Avoid divide by zero
        safe_dp = np.where(np.abs(dp) > 1e-30, dp, 1e-30)
        newton = p / safe_dp
        diff = z[:, None] - z[None, :]
        np.fill_diagonal(diff, np.inf)
        inv_sum = np.sum(1.0 / diff, axis=1)
        denom = 1.0 - newton * inv_sum
        safe_denom = np.where(np.abs(denom) > 1e-30, denom, 1e-30)
        w = newton / safe_denom
        z = z - w
        if np.max(np.abs(w)) <= tol * (1.0 + np.max(np.abs(z))):
            break
    return z


def solve_durand_kerner(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 400) -> np.ndarray:
    """Durand-Kerner (Weierstrass) quadratic-convergence simultaneous root finder."""
    c = coeffs / coeffs[0]
    n = len(c) - 1
    z = _cauchy_initial_circle(c)
    for _ in range(max_iter):
        p, _ = _horner_eval_deriv(c, z)
        diff = z[:, None] - z[None, :]
        np.fill_diagonal(diff, 1.0)
        prod = np.prod(diff, axis=1)
        safe_prod = np.where(np.abs(prod) > 1e-30, prod, 1e-30)
        step = p / safe_prod
        z = z - step
        if np.max(np.abs(step)) <= tol * (1.0 + np.max(np.abs(z))):
            break
    return z


def solve_companion_eig(coeffs: np.ndarray) -> np.ndarray:
    """Companion matrix eigenvalues via LAPACK QR (NumPy roots)."""
    c = coeffs / coeffs[0]
    n = len(c) - 1
    comp = np.zeros((n, n), dtype=np.complex128)
    comp[1:, :-1] = np.eye(n - 1)
    comp[0, :] = -c[1:]
    return np.linalg.eigvals(comp)


def solve_newton_deflation(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 120) -> np.ndarray:
    """Sequential Newton-Horner root finding with synthetic deflation + polishing."""
    c_orig = (coeffs / coeffs[0]).astype(np.complex128)
    c = c_orig.copy()
    n = len(c) - 1
    found = []
    for k in range(n):
        deg = len(c) - 1
        if deg == 1:
            found.append(-c[1] / c[0])
            break
        z = 0.85 * np.exp(1j * (0.37 + 2.39996 * k))
        for _ in range(max_iter):
            # Scalar Horner
            p = c[0]
            dp = 0.0j
            for coeff in c[1:]:
                dp = dp * z + p
                p = p * z + coeff
            if abs(p) <= tol:
                break
            if abs(dp) < 1e-30:
                z += 0.1 + 0.1j
                continue
            step = p / dp
            z -= step
            if abs(step) <= tol * (1.0 + abs(z)):
                break
        # Polish on original polynomial to counteract deflation drift
        for _ in range(6):
            p = c_orig[0]
            dp = 0.0j
            for coeff in c_orig[1:]:
                dp = dp * z + p
                p = p * z + coeff
            if abs(dp) > 1e-30:
                z -= p / dp
        found.append(z)
        # Synthetic division by (x - z)
        new_c = np.empty(deg, dtype=np.complex128)
        new_c[0] = c[0]
        for i in range(1, deg):
            new_c[i] = c[i] + new_c[i - 1] * z
        c = new_c
    return np.array(found, dtype=np.complex128)


def hausdorff_root_error(computed: np.ndarray, exact: np.ndarray) -> float:
    """Symmetric Hausdorff distance between computed and exact root sets."""
    dmat = np.abs(computed[:, None] - exact[None, :])
    return float(max(np.max(np.min(dmat, axis=1)), np.max(np.min(dmat, axis=0))))


def max_poly_residual(coeffs: np.ndarray, roots: np.ndarray) -> float:
    """Max |P(z_i)| normalized by coefficient L1 norm."""
    p, _ = _horner_eval_deriv(coeffs, roots)
    scale = float(np.sum(np.abs(coeffs))) + 1e-15
    return float(np.max(np.abs(p)) / scale)


SOLVERS = [
    ("Aberth-Ehrlich (Cubic)", solve_aberth_ehrlich),
    ("Durand-Kerner (Quad)", solve_durand_kerner),
    ("Companion Matrix QR", solve_companion_eig),
    ("Newton-Horner Deflation", solve_newton_deflation),
]
