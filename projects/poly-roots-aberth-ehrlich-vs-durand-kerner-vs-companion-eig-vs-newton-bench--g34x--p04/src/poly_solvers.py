"""Simultaneous and deflation polynomial root-finding solvers (V2 hardened)."""
from __future__ import annotations
import numpy as np


def _strip_leading_zeros(coeffs: np.ndarray) -> np.ndarray:
    c = np.asarray(coeffs, dtype=np.complex128)
    nz = np.flatnonzero(np.abs(c) > 0)
    if len(nz) == 0:
        raise ValueError("Zero polynomial has no well-defined roots")
    return c[nz[0]:]


def poly_from_roots(roots: np.ndarray) -> np.ndarray:
    return np.poly(roots).astype(np.complex128)


def generate_polynomial(deg: int, family: str = "unit_circle", seed: int = 42):
    rng = np.random.default_rng(seed)
    if family == "unit_circle":
        angles = np.linspace(0, 2 * np.pi, deg, endpoint=False) + rng.uniform(-0.08, 0.08, deg)
        radii = rng.uniform(0.7, 1.3, deg)
        roots = radii * np.exp(1j * angles)
    elif family == "chebyshev_like":
        k = np.arange(1, deg + 1)
        roots = np.cos((2 * k - 1) * np.pi / (2 * deg)) + 0.02j * rng.standard_normal(deg)
    elif family == "clustered":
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
    p = np.ones_like(z, dtype=np.complex128) * coeffs[0]
    dp = np.zeros_like(z, dtype=np.complex128)
    for c in coeffs[1:]:
        dp = dp * z + p
        p = p * z + c
    return p, dp


def _fujiwara_radius(c: np.ndarray) -> float:
    """Fujiwara upper bound on all root magnitudes (no artificial cap)."""
    n = len(c) - 1
    if n <= 0:
        return 1.0
    ratios = []
    for k in range(1, n + 1):
        val = abs(c[k] / c[0])
        if k == n:
            val *= 0.5
        if val > 0.0:
            ratios.append(val ** (1.0 / k))
    return max(1e-3, 2.0 * max(ratios)) if ratios else 1.0


def _initial_circle(c: np.ndarray) -> np.ndarray:
    n = len(c) - 1
    r = _fujiwara_radius(c)
    angles = (2.0 * np.pi * np.arange(n) / n) + 0.123456
    return r * np.exp(1j * angles)


def solve_aberth_ehrlich(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 250) -> np.ndarray:
    """Aberth-Ehrlich cubic-convergence simultaneous root finder with converged-root freezing."""
    c = _strip_leading_zeros(coeffs)
    c = c / c[0]
    n = len(c) - 1
    if n == 0:
        return np.array([], dtype=np.complex128)
    if n == 1:
        return np.array([-c[1]], dtype=np.complex128)
    z = _initial_circle(c)
    for _ in range(max_iter):
        p, dp = _horner_eval_deriv(c, z)
        active = np.abs(p) > tol * (1.0 + np.abs(z))
        if not np.any(active):
            break
        diff = z[:, None] - z[None, :]
        np.fill_diagonal(diff, np.inf)
        inv_sum = np.sum(1.0 / np.where(np.abs(diff) > 1e-30, diff, 1e-30), axis=1)
        w = np.zeros_like(z)
        dp_act = dp[active]
        bad_dp = np.abs(dp_act) < 1e-30
        if np.any(bad_dp):
            dp_act = np.where(bad_dp, 1e-12 + 1e-12j, dp_act)
        newton = p[active] / dp_act
        denom = 1.0 - newton * inv_sum[active]
        denom = np.where(np.abs(denom) > 1e-30, denom, 1e-12 + 1e-12j)
        w[active] = newton / denom
        z = z - w
        if np.max(np.abs(w)) <= tol * (1.0 + np.max(np.abs(z))):
            break
    return z


def solve_durand_kerner(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 450) -> np.ndarray:
    """Durand-Kerner quadratic simultaneous root finder with root scaling & active masking."""
    c = _strip_leading_zeros(coeffs)
    c = c / c[0]
    n = len(c) - 1
    if n == 0:
        return np.array([], dtype=np.complex128)
    if n == 1:
        return np.array([-c[1]], dtype=np.complex128)
    # Variable scaling x = alpha * y to avoid overflow in prod(z_i - z_j)
    alpha = max(1e-6, _fujiwara_radius(c) * 0.5)
    scales = alpha ** np.arange(n, -1, -1, dtype=np.float64)
    cs = (c * scales)
    cs = cs / cs[0]
    z = _initial_circle(cs)
    for _ in range(max_iter):
        p, _ = _horner_eval_deriv(cs, z)
        active = np.abs(p) > tol * (1.0 + np.abs(z))
        if not np.any(active):
            break
        diff = z[:, None] - z[None, :]
        np.fill_diagonal(diff, 1.0)
        prod = np.prod(diff, axis=1)
        safe_prod = np.where(np.abs(prod) > 1e-30, prod, 1e-12 + 1e-12j)
        step = np.where(active, p / safe_prod, 0.0j)
        z = z - step
        if np.max(np.abs(step)) <= tol * (1.0 + np.max(np.abs(z))):
            break
    return z * alpha


def solve_companion_eig(coeffs: np.ndarray) -> np.ndarray:
    """Scaled companion matrix eigenvalues via LAPACK QR."""
    c = _strip_leading_zeros(coeffs)
    c = c / c[0]
    n = len(c) - 1
    if n == 0:
        return np.array([], dtype=np.complex128)
    if n == 1:
        return np.array([-c[1]], dtype=np.complex128)
    alpha = float(abs(c[-1]) ** (1.0 / n)) if abs(c[-1]) > 1e-30 else 1.0
    alpha = max(1e-6, min(alpha, 1e6))
    scales = alpha ** np.arange(n, -1, -1, dtype=np.float64)
    cs = c * scales
    cs = cs / cs[0]
    comp = np.zeros((n, n), dtype=np.complex128)
    comp[1:, :-1] = np.eye(n - 1)
    comp[0, :] = -cs[1:]
    return np.linalg.eigvals(comp) * alpha


def _scalar_horner(c: np.ndarray, z: complex):
    p = c[0]
    dp = 0.0j
    for coeff in c[1:]:
        dp = dp * z + p
        p = p * z + coeff
    return p, dp


def solve_newton_deflation(coeffs: np.ndarray, tol: float = 1e-13, max_iter: int = 150) -> np.ndarray:
    """Safeguarded Newton-Horner with Maehly-style restart + monotone residual polishing."""
    c_orig = _strip_leading_zeros(coeffs)
    c_orig = (c_orig / c_orig[0]).astype(np.complex128)
    c = c_orig.copy()
    n = len(c) - 1
    if n == 0:
        return np.array([], dtype=np.complex128)
    found = []
    rad = _fujiwara_radius(c_orig)
    for k in range(n):
        deg = len(c) - 1
        if deg == 1:
            z = -c[1] / c[0]
        else:
            # Start inside Fujiwara radius with deterministic golden-angle spiral
            z = (0.45 * rad) * np.exp(1j * (0.37 + 2.399963 * k))
            best_z, best_p = z, abs(_scalar_horner(c, z)[0])
            for it in range(max_iter):
                p, dp = _scalar_horner(c, z)
                ap = abs(p)
                if ap < best_p:
                    best_p, best_z = ap, z
                if ap <= tol * (1.0 + abs(z)):
                    break
                if abs(dp) < 1e-30:
                    z = (0.6 * rad) * np.exp(1j * (0.91 + 1.618 * (k + it)))
                    continue
                step = p / dp
                # Damped line search if step blows up
                z_new = z - step
                if abs(_scalar_horner(c, z_new)[0]) > 4.0 * ap + 1.0:
                    z_new = z - 0.5 * step
                z = z_new
                if abs(step) <= tol * (1.0 + abs(z)):
                    break
            z = best_z

        # Residual-monotone safeguarded polishing on original polynomial
        p0, _ = _scalar_horner(c_orig, z)
        cur_res = abs(p0)
        for _ in range(8):
            p, dp = _scalar_horner(c_orig, z)
            if abs(dp) < 1e-30:
                break
            cand = z - p / dp
            cand_res = abs(_scalar_horner(c_orig, cand)[0])
            if cand_res < cur_res:
                z, cur_res = cand, cand_res
                if cur_res <= tol:
                    break
            else:
                break
        found.append(z)
        if deg > 1:
            new_c = np.empty(deg, dtype=np.complex128)
            new_c[0] = c[0]
            for i in range(1, deg):
                new_c[i] = c[i] + new_c[i - 1] * z
            c = new_c
    return np.array(found, dtype=np.complex128)


def hausdorff_root_error(computed: np.ndarray, exact: np.ndarray) -> float:
    dmat = np.abs(computed[:, None] - exact[None, :])
    return float(max(np.max(np.min(dmat, axis=1)), np.max(np.min(dmat, axis=0))))


def max_poly_residual(coeffs: np.ndarray, roots: np.ndarray) -> float:
    p, _ = _horner_eval_deriv(coeffs, roots)
    scale = float(np.sum(np.abs(coeffs))) + 1e-15
    return float(np.max(np.abs(p)) / scale)


SOLVERS = [
    ("Aberth-Ehrlich (Cubic)", solve_aberth_ehrlich),
    ("Durand-Kerner (Quad)", solve_durand_kerner),
    ("Companion Matrix QR", solve_companion_eig),
    ("Newton-Horner Deflation", solve_newton_deflation),
]
