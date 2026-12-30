"""From-scratch 1D interpolation: Equispaced Lagrange, Chebyshev Barycentric, Cubic Spline, and PCHIP."""

from typing import Callable, Tuple
import numpy as np


def equispaced_nodes(n: int) -> np.ndarray:
    return np.linspace(-1.0, 1.0, n)


def chebyshev_second_kind_nodes(n: int) -> np.ndarray:
    j = np.arange(n, dtype=np.float64)
    return np.cos(j * np.pi / (n - 1))[::-1]


def barycentric_weights_general(x: np.ndarray) -> np.ndarray:
    """Compute barycentric weights w_j = 1 / prod_{k != j} (x_j - x_k) in log-scaled stable form."""
    n = len(x)
    w = np.ones(n, dtype=np.float64)
    for j in range(n):
        diff = x[j] - np.delete(x, j)
        w[j] = 1.0 / np.prod(diff)
    # Normalize to avoid overflow/underflow
    w /= np.max(np.abs(w))
    return w


def barycentric_weights_chebyshev2(n: int) -> np.ndarray:
    """Exact analytic weights for Chebyshev points of the second kind (Berrut & Trefethen 2004)."""
    j = np.arange(n, dtype=np.float64)
    w = (-1.0) ** j
    w[0] *= 0.5
    w[-1] *= 0.5
    return w[::-1]


def barycentric_eval(x_nodes: np.ndarray, y_nodes: np.ndarray, w: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """Evaluate barycentric Lagrange interpolant at x_eval with exact node matching."""
    x_eval = np.asarray(x_eval, dtype=np.float64)
    diff = x_eval[:, None] - x_nodes[None, :]
    exact = np.abs(diff) < 1e-15
    safe_diff = np.where(exact, 1.0, diff)
    terms = w[None, :] / safe_diff
    num = terms @ y_nodes
    den = np.sum(terms, axis=1)
    out = num / den
    hit_rows = np.any(exact, axis=1)
    if np.any(hit_rows):
        idx = np.argmax(exact[hit_rows], axis=1)
        out[hit_rows] = y_nodes[idx]
    return out


def lagrange_equispaced(f: Callable[[np.ndarray], np.ndarray], n: int, x_eval: np.ndarray) -> np.ndarray:
    x = equispaced_nodes(n)
    y = f(x)
    w = barycentric_weights_general(x)
    return barycentric_eval(x, y, w, x_eval)


def chebyshev_barycentric(f: Callable[[np.ndarray], np.ndarray], n: int, x_eval: np.ndarray) -> np.ndarray:
    x = chebyshev_second_kind_nodes(n)
    y = f(x)
    w = barycentric_weights_chebyshev2(n)
    return barycentric_eval(x, y, w, x_eval)


def cubic_spline_not_a_knot(x: np.ndarray, y: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """From-scratch C2 not-a-knot cubic spline via tridiagonal linear solve."""
    n = len(x)
    h = np.diff(x)
    if n < 4:
        return np.interp(x_eval, x, y)

    A = np.zeros((n, n), dtype=np.float64)
    rhs = np.zeros(n, dtype=np.float64)

    for i in range(1, n - 1):
        A[i, i - 1] = h[i - 1]
        A[i, i] = 2.0 * (h[i - 1] + h[i])
        A[i, i + 1] = h[i]
        rhs[i] = 3.0 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])

    # Not-a-knot boundary conditions: third derivative continuous at x[1] and x[n-2]
    A[0, 0] = h[1]
    A[0, 1] = -(h[0] + h[1])
    A[0, 2] = h[0]
    rhs[0] = 0.0

    A[n - 1, n - 3] = h[n - 2]
    A[n - 1, n - 2] = -(h[n - 3] + h[n - 2])
    A[n - 1, n - 1] = h[n - 3]
    rhs[n - 1] = 0.0

    c = np.linalg.solve(A, rhs)
    b = (y[1:] - y[:-1]) / h - h * (2.0 * c[:-1] + c[1:]) / 3.0
    d = (c[1:] - c[:-1]) / (3.0 * h)

    idx = np.clip(np.searchsorted(x, x_eval, side="right") - 1, 0, n - 2)
    dx = x_eval - x[idx]
    return y[idx] + b[idx] * dx + c[idx] * dx * dx + d[idx] * dx * dx * dx


def pchip_monotone(x: np.ndarray, y: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """From-scratch Fritsch-Carlson (1980) monotone piecewise cubic Hermite interpolant."""
    n = len(x)
    h = np.diff(x)
    delta = np.diff(y) / h
    d = np.zeros(n, dtype=np.float64)

    for k in range(1, n - 1):
        if delta[k - 1] * delta[k] > 0.0:
            w1 = 2.0 * h[k] + h[k - 1]
            w2 = h[k] + 2.0 * h[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
        else:
            d[k] = 0.0

    # One-sided shape-preserving endpoints
    d0 = ((2.0 * h[0] + h[1]) * delta[0] - h[0] * delta[1]) / (h[0] + h[1])
    if np.sign(d0) != np.sign(delta[0]):
        d0 = 0.0
    elif np.sign(delta[0]) != np.sign(delta[1]) and abs(d0) > 3.0 * abs(delta[0]):
        d0 = 3.0 * delta[0]
    d[0] = d0

    dn = ((2.0 * h[-1] + h[-2]) * delta[-1] - h[-1] * delta[-2]) / (h[-1] + h[-2])
    if np.sign(dn) != np.sign(delta[-1]):
        dn = 0.0
    elif np.sign(delta[-1]) != np.sign(delta[-2]) and abs(dn) > 3.0 * abs(delta[-1]):
        dn = 3.0 * delta[-1]
    d[-1] = dn

    idx = np.clip(np.searchsorted(x, x_eval, side="right") - 1, 0, n - 2)
    t = (x_eval - x[idx]) / h[idx]
    h00 = (2.0 * t - 3.0) * t * t + 1.0
    h10 = ((t - 2.0) * t + 1.0) * t
    h01 = (-2.0 * t + 3.0) * t * t
    h11 = (t - 1.0) * t * t
    return h00 * y[idx] + h10 * h[idx] * d[idx] + h01 * y[idx + 1] + h11 * h[idx] * d[idx + 1]


def get_regimes():
    return {
        "runge": ("Runge 1/(1+25x^2)", lambda x: 1.0 / (1.0 + 25.0 * x * x)),
        "smooth_analytic": ("Smooth exp(sin(3x))", lambda x: np.exp(np.sin(3.0 * x))),
        "abs_kink": ("C0 Kink |x - 0.2|", lambda x: np.abs(x - 0.2)),
        "step_sigmoid": ("Steep Sigmoid", lambda x: 1.0 / (1.0 + np.exp(-20.0 * (x - 0.1)))),
    }
