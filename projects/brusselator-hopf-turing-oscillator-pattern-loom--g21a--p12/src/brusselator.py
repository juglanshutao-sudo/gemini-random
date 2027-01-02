"""2D Brusselator reaction-diffusion solver with Hopf/Turing dispersion analysis (V2)."""

from __future__ import annotations

import numpy as np


def hopf_threshold(a: float) -> float:
    if a <= 0:
        raise ValueError("a must be > 0")
    return 1.0 + a * a


def turing_threshold(a: float, du: float, dv: float) -> float:
    if a <= 0 or du <= 0 or dv <= 0:
        raise ValueError("a, du, dv must be > 0")
    if du >= dv:
        raise ValueError("Turing instability requires du < dv")
    return (1.0 + a * np.sqrt(du / dv)) ** 2


def dispersion_growth_rate(k2: float, a: float, b: float, du: float, dv: float) -> float:
    """Maximum real eigenvalue Re(lambda(k^2)) of the linearized Brusselator."""
    j11 = b - 1.0 - du * k2
    j12 = a * a
    j21 = -b
    j22 = -a * a - dv * k2
    tr = j11 + j22
    det = j11 * j22 - j12 * j21
    disc = tr * tr - 4.0 * det
    if disc >= 0:
        return float(0.5 * (tr + np.sqrt(disc)))
    return float(0.5 * tr)


def simulate_brusselator_2d(
    n: int = 32,
    steps: int = 200,
    dt: float = 0.02,
    dx: float = 1.0,
    a: float = 2.0,
    b: float = 4.2,
    du: float = 0.1,
    dv: float = 1.0,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    if a <= 0 or du <= 0 or dv <= 0 or dx <= 0 or dt <= 0:
        raise ValueError("Parameters a, du, dv, dx, dt must be positive")
    cfl = (dx * dx) / (4.0 * max(du, dv))
    if dt > cfl:
        raise ValueError(f"dt={dt} exceeds diffusion CFL limit {cfl:.4f}")
    rng = np.random.default_rng(seed)
    u = a + 0.05 * rng.normal(size=(n, n))
    v = (b / a) + 0.05 * rng.normal(size=(n, n))
    inv_dx2 = 1.0 / (dx * dx)
    for _ in range(steps):
        lap_u = (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4.0 * u) * inv_dx2
        lap_v = (np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1) - 4.0 * v) * inv_dx2
        u2v = u * u * v
        u = u + dt * (du * lap_u + a - (b + 1.0) * u + u2v)
        v = v + dt * (dv * lap_v + b * u - u2v)
    return u, v
