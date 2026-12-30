"""Schnakenberg activator-inhibitor Turing instability dispersion analyzer and 2D periodic PDE solver (V2)."""
from __future__ import annotations

import numpy as np


def homogeneous_steady_state(a: float, b: float) -> tuple[float, float]:
    if a <= 0 or b <= 0:
        raise ValueError("a and b must be positive")
    u0 = a + b
    v0 = b / (u0 ** 2)
    return u0, v0


def dispersion_max_real(a: float, b: float, du: float, dv: float, k_sq: np.ndarray) -> np.ndarray:
    """Compute Re(lambda(k^2)) of the linearized Schnakenberg Jacobian around (u0, v0)."""
    if du < 0 or dv < 0:
        raise ValueError("Diffusion coefficients du, dv must be non-negative")
    ksq = np.asarray(k_sq, dtype=np.float64)
    if np.any(ksq < 0):
        raise ValueError("Wavenumber squared k_sq must be non-negative")
    u0, v0 = homogeneous_steady_state(a, b)
    fu = 2.0 * u0 * v0 - 1.0
    fv = u0 * u0
    gu = -2.0 * u0 * v0
    gv = -u0 * u0
    tr = (fu + gv) - (du + dv) * ksq
    det = (fu - du * ksq) * (gv - dv * ksq) - fv * gu
    disc = tr * tr - 4.0 * det
    return np.where(disc >= 0.0, 0.5 * (tr + np.sqrt(np.maximum(disc, 0.0))), 0.5 * tr)


def simulate_schnakenberg(n: int = 32, steps: int = 650, dt: float = 0.01, dx: float = 1.0,
                          a: float = 0.1, b: float = 0.9, du: float = 0.05, dv: float = 1.0, seed: int = 42) -> tuple[np.ndarray, np.ndarray]:
    if n < 2 or steps < 0 or dt <= 0 or dx <= 0 or du < 0 or dv < 0:
        raise ValueError("Require n>=2, steps>=0, dt>0, dx>0, du>=0, dv>=0")
    cfl = max(du, dv) * dt / (dx * dx)
    if cfl > 0.25:
        raise ValueError(f"2D explicit diffusion CFL violated: D*dt/dx^2={cfl:.3f} > 0.25")
    rng = np.random.default_rng(seed)
    u0, v0 = homogeneous_steady_state(a, b)
    u = np.full((n, n), u0, dtype=np.float64) + rng.normal(0.0, 0.02, size=(n, n))
    v = np.full((n, n), v0, dtype=np.float64) + rng.normal(0.0, 0.02, size=(n, n))
    inv_dx2 = 1.0 / (dx * dx)
    for _ in range(steps):
        lap_u = (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4.0 * u) * inv_dx2
        lap_v = (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1) - 4.0 * v) * inv_dx2
        u2v = u * u * v
        u = u + dt * (du * lap_u + a - u + u2v)
        v = v + dt * (dv * lap_v + b - u2v)
        if not (np.all(np.isfinite(u)) and np.all(np.isfinite(v))):
            raise FloatingPointError("PDE diverged; reduce dt")
    return u, v
