"""1D Linear Advection PDE Solvers (V2 Hardened): Upwind, Lax-Wendroff, MUSCL-TVD, Spectral FFT."""
from __future__ import annotations

import numpy as np


def total_variation(u: np.ndarray) -> float:
    return float(np.sum(np.abs(np.roll(u, -1) - u)))


def exact_advection(u0_fn, x: np.ndarray, c: float, t: float, L: float = 1.0) -> np.ndarray:
    return u0_fn((x - c * t) % L)


def _check_cfl(c: float, dx: float, dt: float, n_steps: int, allow_unstable: bool = False) -> float:
    if dx <= 0 or dt <= 0 or n_steps < 0:
        raise ValueError("dx, dt must be positive and n_steps >= 0")
    nu = c * dt / dx
    if not allow_unstable and abs(nu) > 1.0 + 1e-12:
        raise ValueError(f"CFL={abs(nu):.4g} exceeds explicit stability limit 1.0")
    return nu


def solve_upwind(u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int, allow_unstable: bool = False) -> np.ndarray:
    nu = _check_cfl(c, dx, dt, n_steps, allow_unstable)
    u = np.asarray(u0, dtype=np.float64).copy()
    if c >= 0:
        for _ in range(n_steps):
            u = u - nu * (u - np.roll(u, 1))
    else:
        for _ in range(n_steps):
            u = u - nu * (np.roll(u, -1) - u)
    return u


def solve_lax_wendroff(u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int, allow_unstable: bool = False) -> np.ndarray:
    nu = _check_cfl(c, dx, dt, n_steps, allow_unstable)
    u = np.asarray(u0, dtype=np.float64).copy()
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
    u0: np.ndarray, c: float, dx: float, dt: float, n_steps: int, limiter: str = "superbee", allow_unstable: bool = False
) -> np.ndarray:
    nu = _check_cfl(c, dx, dt, n_steps, allow_unstable)
    if c < 0:
        return solve_muscl_tvd(np.asarray(u0, dtype=np.float64)[::-1], -c, dx, dt, n_steps, limiter=limiter, allow_unstable=allow_unstable)[::-1]
    u = np.asarray(u0, dtype=np.float64).copy()
    eps = 1e-14
    for _ in range(n_steps):
        du_p = np.roll(u, -1) - u
        du_m = u - np.roll(u, 1)
        mask = np.abs(du_p) > eps
        safe_denom = np.where(mask, du_p, 1.0)
        r = np.where(mask, du_m / safe_denom, 0.0)
        phi = np.where(mask, _flux_limiter(r, limiter), 0.0)
        f_plus = u + 0.5 * (1.0 - nu) * phi * du_p
        f_minus = np.roll(f_plus, 1)
        u = u - nu * (f_plus - f_minus)
    return u


def solve_spectral_fft(u0: np.ndarray, c: float, L: float, t: float) -> np.ndarray:
    u = np.asarray(u0, dtype=np.float64)
    if L <= 0 or u.size == 0:
        raise ValueError("L must be positive and u0 non-empty")
    n = u.size
    k = 2.0 * np.pi * np.fft.rfftfreq(n, d=L / n)
    u_hat = np.fft.rfft(u)
    return np.fft.irfft(u_hat * np.exp(-1j * k * c * t), n=n)


def ic_gaussian(x: np.ndarray) -> np.ndarray:
    return np.exp(-((x - 0.5) / 0.08) ** 2)


def ic_square_wave(x: np.ndarray) -> np.ndarray:
    return ((x >= 0.25) & (x <= 0.55)).astype(np.float64)


def ic_composite(x: np.ndarray) -> np.ndarray:
    return np.exp(-((x - 0.25) / 0.05) ** 2) + ((x >= 0.55) & (x <= 0.80)).astype(np.float64)
