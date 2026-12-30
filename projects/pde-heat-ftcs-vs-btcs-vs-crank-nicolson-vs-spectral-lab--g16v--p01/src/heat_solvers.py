"""1D Heat Equation Solvers (V2): FTCS, BTCS (LAPACK banded), Crank-Nicolson, and Exact DST Spectral."""
from __future__ import annotations
import numpy as np
from scipy.linalg import solve_banded


def _validate_inputs(u0: np.ndarray, alpha: float, dx: float = 1.0, dt: float = 0.0, n_steps: int = 0, L: float = 1.0):
    if len(u0) < 3:
        raise ValueError("u0 must have at least 3 grid points (including 2 Dirichlet boundaries).")
    if alpha < 0.0:
        raise ValueError("Thermal diffusivity alpha must be non-negative.")
    if dx <= 0.0 or L <= 0.0:
        raise ValueError("Grid spacing dx and domain length L must be positive.")
    if dt < 0.0 or n_steps < 0:
        raise ValueError("Time step dt and n_steps must be non-negative.")


def total_variation(u: np.ndarray) -> float:
    return float(np.sum(np.abs(np.diff(u))))


def _dst1(v: np.ndarray) -> np.ndarray:
    """Discrete Sine Transform Type-I via odd-extended real FFT."""
    m = len(v)
    n = m + 1
    ext = np.zeros(2 * n, dtype=np.float64)
    ext[1:n] = v
    ext[n + 1:] = -v[::-1]
    spec = np.fft.rfft(ext)
    return -0.5 * spec[1:n].imag


def _idst1(c: np.ndarray) -> np.ndarray:
    """Inverse DST Type-I."""
    n = len(c) + 1
    return (2.0 / n) * _dst1(c)


def solve_heat_ftcs(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Explicit Forward-Time Central-Space (conditionally stable for r = alpha*dt/dx^2 <= 0.5)."""
    _validate_inputs(u0, alpha, dx, dt, n_steps)
    u = np.array(u0, dtype=np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    r = alpha * dt / (dx * dx)
    for _ in range(n_steps):
        u_next = u.copy()
        u_next[1:-1] = u[1:-1] + r * (u[2:] - 2.0 * u[1:-1] + u[:-2])
        u = u_next
        if not np.all(np.isfinite(u)) or np.max(np.abs(u)) > 1e12:
            break
    return u


def solve_heat_btcs(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Implicit Backward-Time Central-Space (unconditionally stable & TVD, using LAPACK solve_banded)."""
    _validate_inputs(u0, alpha, dx, dt, n_steps)
    u = np.array(u0, dtype=np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    m = len(u) - 2
    r = alpha * dt / (dx * dx)
    ab = np.zeros((3, m), dtype=np.float64)
    ab[0, 1:] = -r
    ab[1, :] = 1.0 + 2.0 * r
    ab[2, :-1] = -r
    for _ in range(n_steps):
        u[1:-1] = solve_banded((1, 1), ab, u[1:-1], overwrite_ab=False, overwrite_b=False, check_finite=False)
    return u


def solve_heat_crank_nicolson(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Crank-Nicolson 2nd-order in time & space (unconditionally stable, non-TVD ringing at large r)."""
    _validate_inputs(u0, alpha, dx, dt, n_steps)
    u = np.array(u0, dtype=np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    m = len(u) - 2
    r = alpha * dt / (dx * dx)
    ab = np.zeros((3, m), dtype=np.float64)
    ab[0, 1:] = -0.5 * r
    ab[1, :] = 1.0 + r
    ab[2, :-1] = -0.5 * r
    for _ in range(n_steps):
        rhs = 0.5 * r * u[:-2] + (1.0 - r) * u[1:-1] + 0.5 * r * u[2:]
        u[1:-1] = solve_banded((1, 1), ab, rhs, overwrite_ab=False, overwrite_b=True, check_finite=False)
    return u


def solve_heat_spectral(u0: np.ndarray, alpha: float, t_end: float, L: float = 1.0) -> np.ndarray:
    """Exact-in-time Fourier Sine Spectral (DST-I) solver for homogeneous Dirichlet BC on [0, L]."""
    _validate_inputs(u0, alpha, dx=L / max(1, len(u0) - 1), dt=t_end, n_steps=1, L=L)
    if abs(float(u0[0])) > 1e-12 or abs(float(u0[-1])) > 1e-12:
        raise ValueError("solve_heat_spectral requires homogeneous Dirichlet boundaries u0[0]=u0[-1]=0.")
    u = np.array(u0, dtype=np.float64, copy=True)
    u[0] = 0.0
    u[-1] = 0.0
    c0 = _dst1(u[1:-1])
    k = np.arange(1, len(c0) + 1, dtype=np.float64)
    decay = np.exp(-alpha * (k * np.pi / L) ** 2 * t_end)
    u[1:-1] = _idst1(c0 * decay)
    return u


def exact_reference_solution(regime: str, x: np.ndarray, alpha: float, t_end: float, L: float = 1.0, n_modes: int = 400) -> np.ndarray:
    """Analytic Fourier sine series reference solution on [0, L] with homogeneous Dirichlet BCs."""
    x_arr = np.asarray(x, dtype=np.float64)
    u = np.zeros_like(x_arr, dtype=np.float64)
    if regime == "smooth_sine":
        u = (
            np.sin(np.pi * x_arr / L) * np.exp(-alpha * (np.pi / L) ** 2 * t_end)
            + 0.5 * np.sin(3.0 * np.pi * x_arr / L) * np.exp(-alpha * (3.0 * np.pi / L) ** 2 * t_end)
        )
    elif regime == "high_freq_stiff":
        u = (
            np.sin(np.pi * x_arr / L) * np.exp(-alpha * (np.pi / L) ** 2 * t_end)
            + 0.6 * np.sin(9.0 * np.pi * x_arr / L) * np.exp(-alpha * (9.0 * np.pi / L) ** 2 * t_end)
            + 0.4 * np.sin(17.0 * np.pi * x_arr / L) * np.exp(-alpha * (17.0 * np.pi / L) ** 2 * t_end)
        )
    elif regime == "square_pulse":
        # Grid-aligned [0.25*L, 0.75*L] so N=64/128/256 discrete nodes align cleanly with step edges
        a, b = 0.25 * L, 0.75 * L
        for k in range(1, n_modes + 1):
            ck = (2.0 / (k * np.pi)) * (np.cos(k * np.pi * a / L) - np.cos(k * np.pi * b / L))
            u += ck * np.sin(k * np.pi * x_arr / L) * np.exp(-alpha * (k * np.pi / L) ** 2 * t_end)
    elif regime == "triangle_kink":
        for k in range(1, n_modes + 1):
            ck = (8.0 / ((k * np.pi) ** 2)) * np.sin(0.5 * k * np.pi)
            u += ck * np.sin(k * np.pi * x_arr / L) * np.exp(-alpha * (k * np.pi / L) ** 2 * t_end)
    else:
        raise ValueError(f"Unknown regime: {regime}")
    u = np.where(np.isclose(x_arr, 0.0) | np.isclose(x_arr, L), 0.0, u)
    return u
