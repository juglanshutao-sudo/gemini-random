"""Numerical quadrature methods: Composite Simpson, Gauss-Legendre, Clenshaw-Curtis (FFT), Tanh-Sinh (DE)."""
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


def simpson_nodes_weights(n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Composite Simpson nodes and weights on [-1, 1] (uses odd m <= n)."""
    m = n if n % 2 == 1 else n - 1
    if m < 3:
        m = 3
    x = np.linspace(-1.0, 1.0, m)
    h = 2.0 / (m - 1)
    weights = np.ones(m, dtype=float)
    weights[1:-1:2] = 4.0
    weights[2:-2:2] = 2.0
    return x, (h / 3.0) * weights


def gauss_legendre_nodes_weights(n: int) -> Tuple[np.ndarray, np.ndarray]:
    return np.polynomial.legendre.leggauss(n)


def clenshaw_curtis_nodes_weights(n: int) -> Tuple[np.ndarray, np.ndarray]:
    """Exact n-point Clenshaw-Curtis nodes and weights on [-1, 1] via Waldvogel (2006) O(n log n) FFT."""
    if n < 2:
        raise ValueError("n must be >= 2")
    N = n - 1
    theta = np.pi * np.arange(n) / N
    x = np.cos(theta)
    # Waldvogel FFT formula for Chebyshev-Lobatto weights
    c = np.zeros(n, dtype=float)
    c[0::2] = 2.0 / (1.0 - np.arange(0, n, 2, dtype=float) ** 2)
    # Mirror to length 2*N for even real FFT
    v = np.concatenate([c, c[N - 1 : 0 : -1]])
    w_full = np.fft.irfft(v, n=2 * N)
    w = np.empty(n, dtype=float)
    w[0] = w_full[0]
    w[N] = w_full[N]
    w[1:N] = 2.0 * w_full[1:N]
    return x, w


def tanh_sinh_nodes_weights(n: int, t_max: float | None = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """n-point Tanh-Sinh (DE) nodes on (-1, 1), returning (one_plus_u, one_minus_u, w_t) for symmetric endpoint precision."""
    if n < 3:
        raise ValueError("n must be >= 3")
    if t_max is None:
        # Scale t_max smoothly with log(n) so tail truncation decreases with n (no plateau at n=33!)
        t_max = min(4.3, 2.55 + 0.36 * math.log2(n))
    t = np.linspace(-t_max, t_max, n)
    h = (2.0 * t_max) / (n - 1)
    sinh_t = np.sinh(t)
    cosh_t = np.cosh(t)
    arg = 0.5 * np.pi * sinh_t
    abs_arg = np.abs(arg)
    # Overflow-free 1/cosh^2(arg) = 4 * e^{-2|arg|} / (1 + e^{-2|arg|})^2
    em2 = np.exp(-2.0 * np.minimum(abs_arg, 350.0))
    sech2 = 4.0 * em2 / ((1.0 + em2) ** 2)
    w_t = h * (0.5 * np.pi * cosh_t) * sech2
    # Trapezoidal endpoint half-weights
    w_t[0] *= 0.5
    w_t[-1] *= 0.5
    # Symmetric cancellation-free distances from -1 and +1:
    # 1 + tanh(arg) = 2 / (1 + exp(-2*arg)); 1 - tanh(arg) = 2 / (1 + exp(2*arg))
    small = 2.0 * em2 / (1.0 + em2)
    large = 2.0 / (1.0 + em2)
    one_plus_u = np.where(arg < 0.0, small, large)
    one_minus_u = np.where(arg >= 0.0, small, large)
    return one_plus_u, one_minus_u, w_t


def eval_on_rule(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, nodes: np.ndarray, weights: np.ndarray) -> float:
    half = 0.5 * (b - a)
    mid = 0.5 * (a + b)
    x = mid + half * nodes
    with np.errstate(divide="ignore", invalid="ignore"):
        y = np.asarray(f(x), dtype=float)
    if not np.all(np.isfinite(y)):
        return float("inf")
    return float(half * np.dot(weights, y))


def eval_tanh_sinh_rule(
    f: Callable[[np.ndarray], np.ndarray],
    a: float,
    b: float,
    one_plus_u: np.ndarray,
    one_minus_u: np.ndarray,
    w_t: np.ndarray,
) -> float:
    half = 0.5 * (b - a)
    # Use a + half*(1+u) on left half and b - half*(1-u) on right half for symmetric cancellation immunity
    x = np.where(one_plus_u <= one_minus_u, a + half * one_plus_u, b - half * one_minus_u)
    x = np.clip(x, np.nextafter(a, b), np.nextafter(b, a))
    with np.errstate(divide="ignore", invalid="ignore"):
        y = np.asarray(f(x), dtype=float)
    mask = np.isfinite(y) & (w_t > 0.0)
    return float(half * np.dot(w_t[mask], y[mask]))


def composite_simpson(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    _validate_inputs(f, a, b, n)
    nodes, weights = simpson_nodes_weights(n)
    return eval_on_rule(f, a, b, nodes, weights)


def gauss_legendre(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    _validate_inputs(f, a, b, n)
    nodes, weights = gauss_legendre_nodes_weights(n)
    return eval_on_rule(f, a, b, nodes, weights)


def clenshaw_curtis(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int) -> float:
    _validate_inputs(f, a, b, n)
    nodes, weights = clenshaw_curtis_nodes_weights(n)
    return eval_on_rule(f, a, b, nodes, weights)


def tanh_sinh(f: Callable[[np.ndarray], np.ndarray], a: float, b: float, n: int, t_max: float | None = None) -> float:
    _validate_inputs(f, a, b, n)
    op, om, wt = tanh_sinh_nodes_weights(n, t_max=t_max)
    return eval_tanh_sinh_rule(f, a, b, op, om, wt)


def get_benchmarks():
    exact_runge = (2.0 / 5.0) * math.atan(5.0)
    exact_sing = 2.0
    e1, em1 = math.e, math.exp(-1.0)
    exact_osc = ((e1 - em1) * math.cos(20.0) + 20.0 * (e1 + em1) * math.sin(20.0)) / 401.0
    return {
        "runge_smooth": (lambda x: 1.0 / (1.0 + 25.0 * x * x), -1.0, 1.0, exact_runge, "Runge 1/(1+25x^2) on [-1,1]"),
        "endpoint_singularity": (lambda x: 1.0 / np.sqrt(x), 0.0, 1.0, exact_sing, "Singularity x^(-1/2) on [0,1]"),
        "oscillatory_cos20": (lambda x: np.exp(x) * np.cos(20.0 * x), -1.0, 1.0, exact_osc, "Oscillatory e^x cos(20x) on [-1,1]"),
    }
