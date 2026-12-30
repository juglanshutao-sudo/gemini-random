"""1D Heat Equation PDE Solvers: FTCS, BTCS (Thomas O(n)), Crank-Nicolson (Thomas O(n)), Spectral DST Exact."""
from __future__ import annotations
import numpy as np


def _thomas_solve(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> np.ndarray:
    """O(n) Thomas algorithm for strictly diagonally dominant tridiagonal systems."""
    n = len(d)
    cp = np.empty(n, dtype=float)
    dp = np.empty(n, dtype=float)
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / denom if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / denom
    x = np.empty(n, dtype=float)
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def _dst_i_exact_step(u_inner: np.ndarray, alpha: float, t_end: float) -> np.ndarray:
    """Exact Dirichlet sine-series propagation on interior points x_j = j/(N+1), j=1..N via FFT odd extension."""
    n = len(u_inner)
    # Odd periodic extension of length 2*(n+1)
    ext = np.zeros(2 * (n + 1), dtype=float)
    ext[1:n + 1] = u_inner
    ext[n + 2:] = -u_inner[::-1]
    fft_vals = np.fft.rfft(ext)
    # Sine modes correspond to -imag(fft_vals[1:n+1])
    k = np.arange(1, n + 1, dtype=float)
    decay = np.exp(-alpha * (k * np.pi) ** 2 * t_end)
    fft_vals[1:n + 1] *= decay
    out = np.fft.irfft(fft_vals, n=2 * (n + 1))
    return out[1:n + 1]


def solve_heat_ftcs(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Explicit Forward-Time Central-Space (Dirichlet 0 BCs). Stable iff r = alpha*dt/dx^2 <= 0.5."""
    u = np.asarray(u0, dtype=float).copy()
    r = alpha * dt / (dx * dx)
    for _ in range(n_steps):
        u_next = u.copy()
        u_next[1:-1] = u[1:-1] + r * (u[2:] - 2.0 * u[1:-1] + u[:-2])
        u_next[0] = 0.0
        u_next[-1] = 0.0
        u = u_next
        if not np.all(np.isfinite(u)) or np.max(np.abs(u)) > 1e12:
            break
    return u


def solve_heat_btcs(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Implicit Backward-Time Central-Space via O(N) Thomas algorithm (unconditionally stable & monotone)."""
    u = np.asarray(u0, dtype=float).copy()
    m = len(u) - 2
    r = alpha * dt / (dx * dx)
    a = np.full(m, -r, dtype=float); a[0] = 0.0
    b = np.full(m, 1.0 + 2.0 * r, dtype=float)
    c = np.full(m, -r, dtype=float); c[-1] = 0.0
    for _ in range(n_steps):
        u[1:-1] = _thomas_solve(a, b, c, u[1:-1])
        u[0] = 0.0
        u[-1] = 0.0
    return u


def solve_heat_crank_nicolson(u0: np.ndarray, alpha: float, dx: float, dt: float, n_steps: int) -> np.ndarray:
    """Crank-Nicolson O(dt^2 + dx^2) via O(N) Thomas algorithm (L2-stable, may ring on discontinuities at large r)."""
    u = np.asarray(u0, dtype=float).copy()
    m = len(u) - 2
    r = alpha * dt / (dx * dx)
    half_r = 0.5 * r
    a = np.full(m, -half_r, dtype=float); a[0] = 0.0
    b = np.full(m, 1.0 + r, dtype=float)
    c = np.full(m, -half_r, dtype=float); c[-1] = 0.0
    for _ in range(n_steps):
        rhs = half_r * u[:-2] + (1.0 - r) * u[1:-1] + half_r * u[2:]
        u[1:-1] = _thomas_solve(a, b, c, rhs)
        u[0] = 0.0
        u[-1] = 0.0
    return u


def solve_heat_spectral(u0: np.ndarray, alpha: float, t_end: float) -> np.ndarray:
    """Exact Dirichlet sine-spectral propagator via FFT odd extension (one-shot O(N log N))."""
    u = np.asarray(u0, dtype=float).copy()
    u[0] = 0.0
    u[-1] = 0.0
    u[1:-1] = _dst_i_exact_step(u[1:-1], alpha, t_end)
    return u


def get_initial_conditions(x: np.ndarray):
    return {
        "smooth_sine": ("Smooth Sine Modes", np.sin(np.pi * x) + 0.5 * np.sin(3.0 * np.pi * x)),
        "square_pulse": ("Discontinuous Square Pulse", np.where((x >= 0.3) & (x <= 0.7), 1.0, 0.0)),
        "high_freq_stiff": ("High-Freq Stiff sin(11πx)", np.sin(11.0 * np.pi * x)),
        "triangle_kink": ("C0 Triangle Tent", np.where(x <= 0.5, 2.0 * x, 2.0 * (1.0 - x))),
    }


def exact_reference_solution(regime: str, x: np.ndarray, alpha: float, t_end: float) -> np.ndarray:
    """Analytic Fourier sine-series reference solution on [0, 1] with Dirichlet 0 BCs."""
    if regime == "smooth_sine":
        return np.sin(np.pi * x) * np.exp(-alpha * np.pi**2 * t_end) + 0.5 * np.sin(3.0 * np.pi * x) * np.exp(-alpha * (3.0 * np.pi)**2 * t_end)
    if regime == "high_freq_stiff":
        return np.sin(11.0 * np.pi * x) * np.exp(-alpha * (11.0 * np.pi)**2 * t_end)
    # High-order Fourier sine series (200 modes) for square_pulse and triangle_kink
    u = np.zeros_like(x)
    for k in range(1, 201):
        kp = k * np.pi
        if regime == "square_pulse":
            bk = (2.0 / kp) * (np.cos(0.3 * kp) - np.cos(0.7 * kp))
        else:  # triangle_kink
            bk = (8.0 / (kp * kp)) * np.sin(0.5 * kp)
        u += bk * np.sin(kp * x) * np.exp(-alpha * kp * kp * t_end)
    u[0] = 0.0
    u[-1] = 0.0
    return u
