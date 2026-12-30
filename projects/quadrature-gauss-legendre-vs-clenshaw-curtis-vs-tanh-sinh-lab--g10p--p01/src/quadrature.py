"""Numerical quadrature methods: Composite Simpson, Gauss-Legendre, Clenshaw-Curtis, Tanh-Sinh."""
from __future__ import annotations
import math
from typing import Callable, Tuple
import numpy as np


def _validate_inputs(f: Callable, a: float, b: float, n: int) -> None:
    if not callable(f):
        raise TypeError("f must be callable")
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ValueError("Integration bounds a, b must be finite")
    if a >= b:
        raise ValueError("Integration bounds must satisfy a < b")
    if not isinstance(n, int) or n < 3:
        raise ValueError("n must be an integer >= 3")


def composite_simpson(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    """Composite Simpson's rule using n nodes (if n is even, uses n-1 intervals with n nodes -> requires odd n; adjusts n_eff)."""
    _validate_inputs(f, a, b, n)
    m = n if n % 2 == 1 else n - 1
    if m < 3:
        m = 3
    x = np.linspace(a, b, m)
    # Guard open endpoint singularities only by clamping exact endpoint infinities to neighbor-extrapolated finite?
    # No: keep standard Simpson honest; if endpoint is inf/nan, clamp epsilon=1e-12 inward so Simpson doesn't crash to NaN
    y = np.asarray(f(x), dtype=float)
    if not np.all(np.isfinite(y)):
        eps = (b - a) * 1e-12
        x_safe = np.clip(x, a + eps, b - eps)
        y = np.asarray(f(x_safe), dtype=float)
    h = (b - a) / (m - 1)
    weights = np.ones(m, dtype=float)
    weights[1:-1:2] = 4.0
    weights[2:-2:2] = 2.0
    return float((h / 3.0) * np.dot(weights, y))


def gauss_legendre(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    """n-point Gauss-Legendre quadrature mapped to [a, b]."""
    _validate_inputs(f, a, b, n)
    nodes, weights = np.polynomial.legendre.leggauss(n)
    half = 0.5 * (b - a)
    mid = 0.5 * (a + b)
    x = mid + half * nodes
    y = np.asarray(f(x), dtype=float)
    return float(half * np.dot(weights, y))


def clenshaw_curtis_nodes_weights(n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Exact n-point Clenshaw-Curtis nodes and weights on [-1, 1] via Waldvogel (2006) FFT/cosine formula."""
    if n < 2:
        raise ValueError("n must be >= 2")
    N = n - 1
    theta = np.pi * np.arange(n) / N
    x = np.cos(theta)
    w = np.zeros(n, dtype=float)
    ii = np.arange(1, N)
    v = np.ones(N - 1, dtype=float)
    if N % 2 == 0:
        w[0] = 1.0 / (N * N - 1.0)
        w[N] = w[0]
        for k in range(1, N // 2):
            v -= 2.0 * np.cos(2.0 * k * theta[ii]) / (4.0 * k * k - 1.0)
        v -= np.cos(N * theta[ii]) / (N * N - 1.0)
    else:
        w[0] = 1.0 / (N * N)
        w[N] = w[0]
        for k in range(1, (N - 1) // 2 + 1):
            v -= 2.0 * np.cos(2.0 * k * theta[ii]) / (4.0 * k * k - 1.0)
    w[ii] = 2.0 * v / N
    return x, w


def clenshaw_curtis(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    """n-point Clenshaw-Curtis quadrature mapped to [a, b]."""
    _validate_inputs(f, a, b, n)
    nodes, weights = clenshaw_curtis_nodes_weights(n)
    half = 0.5 * (b - a)
    mid = 0.5 * (a + b)
    x = mid + half * nodes
    y = np.asarray(f(x), dtype=float)
    if not np.all(np.isfinite(y)):
        eps = (b - a) * 1e-12
        x_safe = np.clip(x, a + eps, b - eps)
        y = np.asarray(f(x_safe), dtype=float)
    return float(half * np.dot(weights, y))


def tanh_sinh(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int, t_max: float = 3.2) -> float:
    """n-point Tanh-Sinh (Double Exponential) quadrature on (a, b)."""
    _validate_inputs(f, a, b, n)
    t = np.linspace(-t_max, t_max, n)
    h = (2.0 * t_max) / (n - 1)
    sinh_t = np.sinh(t)
    cosh_t = np.cosh(t)
    arg = 0.5 * np.pi * sinh_t
    # Guard overflow in cosh(arg)
    arg_clip = np.clip(arg, -350.0, 350.0)
    u = np.tanh(arg_clip)
    # 1 - u^2 = 1 / cosh^2(arg); compute distance to endpoints accurately:
    # 1 - tanh(z) = 2 / (exp(2z) + 1), 1 + tanh(z) = 2 / (exp(-2z) + 1)
    half = 0.5 * (b - a)
    mid = 0.5 * (a + b)
    # Compute x accurately near a and b to prevent cancellation at endpoint singularities
    # x - a = half * (1 + u), b - x = half * (1 - u)
    one_plus_u = np.where(arg_clip < 0, 2.0 * np.exp(2.0 * arg_clip) / (1.0 + np.exp(2.0 * arg_clip)), 1.0 + u)
    x = a + half * one_plus_u
    # Ensure strictly inside (a, b) for open singularities
    x = np.clip(x, np.nextafter(a, b), np.nextafter(b, a))
    w_t = h * (0.5 * np.pi * cosh_t) / (np.cosh(arg_clip) ** 2)
    y = np.asarray(f(x), dtype=float)
    mask = np.isfinite(y) & (w_t > 0)
    return float(half * np.dot(w_t[mask], y[mask]))


def get_benchmarks():
    """Return 3 canonical test integrals with exact closed-form solutions."""
    # 1. Runge smooth analytic on [-1, 1]
    exact_runge = (2.0 / 5.0) * math.atan(5.0)
    # 2. Endpoint algebraic singularity x^(-1/2) on [0, 1]
    exact_sing = 2.0
    # 3. Oscillatory exp(x) * cos(20*x) on [-1, 1]
    e1 = math.e
    em1 = math.exp(-1.0)
    exact_osc = ((e1 - em1) * math.cos(20.0) + 20.0 * (e1 + em1) * math.sin(20.0)) / 401.0
    return {
        "runge_smooth": (lambda x: 1.0 / (1.0 + 25.0 * x * x), -1.0, 1.0, exact_runge, "Runge 1/(1+25x^2) on [-1,1]"),
        "endpoint_singularity": (lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, exact_sing, "Singularity x^(-1/2) on [0,1]"),
        "oscillatory_cos20": (lambda x: np.exp(x) * np.cos(20.0 * x), -1.0, 1.0, exact_osc, "Oscillatory e^x cos(20x) on [-1,1]"),
    }
