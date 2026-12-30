"""1D Linear Advection PDE Solvers: Upwind, Lax-Wendroff, MUSCL-TVD (Minmod/Superbee), Spectral FFT."""
from __future__ import annotations

import numpy as np


def total_variation(u: np.ndarray) -> float:
    """Periodic total variation sum |u_{i+1} - u_i|."""
    return float(np.sum(np.abs(np.roll(u, -1) - u)))


def exact_advection(u0_fn, x: np.ndarray, c: float, t: float, L: float = 1.0) -> np.ndarray:
    """Exact periodic solution u(x, t) = u0((x - c*t) mod L)."""
    return u0_fn((x - c * t) % L)


def solve_upwind(u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """First-order Godunov/Upwind scheme (c >= 0, CFL <= 1)."""
    if dx <= 0 or dt <= 0 or n_steps < 0:
        raise ValueError("dx, dt must be positive and n_steps >= 0")
    u = np.asarray(u0, dtype=np.float64).copy()
    nu = c * dt / dx
    if c >= 0:
        for _ in range(n_steps):
            u = u - nu * (u - np.roll(u, 1))
    else:
        for _ in range(n_steps):
            u = u - nu * (np.roll(u, -1) - u)
    return u


def solve_lax_wendroff(u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Second-order Lax-Wendroff scheme (dispersive oscillations near discontinuities)."""
    if dx <= 0 or dt <= 0 or n_steps < 0:
        raise ValueError("dx, dt must be positive and n_steps >= 0")
    u = np.asarray(u0, dtype=np.float64).copy()
    nu = c * dt / dx
    nu2 = 0.5 * nu * nu
    half_nu = 0.5 * nu
    for _ in range(n_steps):
        up = np.roll(u, -1)
        um = np.roll(u, 1)
        u = u - half_nu * (up - um) + nu2 * (up - 2.0 * u + um)
    return u


def _flux_limiter(r: np.ndarray, kind: str) -> np.ndarray:
    if kind == "minmod":
        return np.maximum(0.0, np.minimum(1.0, r))
    if kind == "superbee":
        return np.maximum(0.0, np.maximum(np.minimum(2.0 * r, 1.0), np.minimum(r, 2.0)))
    if kind == "vanleer":
        return (r + np.abs(r)) / (1.0 + np.abs(r))
    raise ValueError(f"Unknown limiter: {kind}")


def solve_muscl_tvd(
    u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int, limiter: str = "superbee"
) -> np.ndarray:
    """Second-order TVD flux-limited advection (Sweby form, c > 0)."""
    if dx <= 0 or dt <= 0 or n_steps < 0 or c < 0:
        raise ValueError("Requires dx>0, dt>0, n_steps>=0, c>=0")
    u = np.asarray(u0, dtype=np.float64).copy()
    nu = c * dt / dx
    eps = 1e-14
    for _ in range(n_steps):
        du_p = np.roll(u, -1) - u  # u_{i+1} - u_i
        du_m = u - np.roll(u, 1)   # u_i - u_{i-1}
        # Ratio r_i = (u_i - u_{i-1}) / (u_{i+1} - u_i)
        denom = np.where(np.abs(du_p) > eps, du_p, np.where(du_p >= 0, eps, -eps))
        r = du_m / denom
        phi = _flux_limiter(r, limiter)
        # Flux F_{i+1/2} = c * [u_i + 0.5*(1 - nu)*phi_i*(u_{i+1} - u_i)]
        f_plus = u + 0.5 * (1.0 - nu) * phi * du_p
        f_minus = np.roll(f_plus, 1)
        u = u - nu * (f_plus - f_minus)
    return u


def solve_spectral_fft(u0: np.ndarray, c: float, L: float, t: float) -> np.ndarray:
    """Exact Fourier spectral advection for periodic domain [0, L)."""
    u = np.asarray(u0, dtype=np.float64)
    n = u.size
    k = 2.0 * np.pi * np.fft.rfftfreq(n, d=L / n)
    u_hat = np.fft.rfft(u)
    return np.fft.irfft(u_hat * np.exp(-1j * k * c * t), n=n)


def ic_gaussian(x: np.ndarray) -> np.ndarray:
    return np.exp(-((x - 0.5) / 0.08) ** 2)


def ic_square_wave(x: np.ndarray) -> np.ndarray:
    return ((x >= 0.25) & (x <= 0.55)).astype(np.float64)


def ic_composite(x: np.ndarray) -> np.ndarray:
    g = np.exp(-((x - 0.25) / 0.05) ** 2)
    s = ((x >= 0.55) & (x <= 0.80)).astype(np.float64)
    return g + s
