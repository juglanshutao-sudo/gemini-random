"""Numerical interpolation methods: Lagrange, Chebyshev Barycentric, Cubic Spline (Thomas O(n)), PCHIP."""
from __future__ import annotations
import numpy as np


def equispaced_nodes(n: int, a: float = -1.0, b: float = 1.0) -> np.ndarray:
    if n < 1:
        raise ValueError("n must be >= 1")
    if n == 1:
        return np.array([0.5 * (a + b)], dtype=float)
    return np.linspace(a, b, n, dtype=float)


def chebyshev_second_kind_nodes(n: int, a: float = -1.0, b: float = 1.0) -> np.ndarray:
    if n < 1:
        raise ValueError("n must be >= 1")
    if n == 1:
        return np.array([0.5 * (a + b)], dtype=float)
    k = np.arange(n, dtype=float)
    t = np.cos(np.pi * k / (n - 1))
    return 0.5 * (a + b) + 0.5 * (b - a) * t[::-1]


def barycentric_weights_general(x: np.ndarray) -> np.ndarray:
    """Compute general barycentric weights in true log-scaled stable form."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n == 1:
        return np.array([1.0], dtype=float)
    diff = x[:, None] - x[None, :]
    np.fill_diagonal(diff, 1.0)
    if np.any(diff == 0.0):
        raise ValueError("Interpolation nodes must be distinct.")
    log_abs = -np.sum(np.log(np.abs(diff)), axis=1)
    signs = np.prod(np.sign(diff), axis=1)
    w = signs * np.exp(log_abs - np.max(log_abs))
    return w / np.max(np.abs(w))


def chebyshev_barycentric_weights(n: int) -> np.ndarray:
    if n < 1:
        raise ValueError("n must be >= 1")
    w = np.ones(n, dtype=float)
    w[1::2] = -1.0
    if n > 1:
        w[0] *= 0.5
        w[-1] *= 0.5
    return w


def barycentric_eval(x_nodes: np.ndarray, y_nodes: np.ndarray, w: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    x_eval_arr = np.atleast_1d(np.asarray(x_eval, dtype=float))
    diff = x_eval_arr[:, None] - x_nodes[None, :]
    tol = 1e-15 * np.maximum(1.0, np.abs(x_nodes)[None, :])
    exact_mask = np.abs(diff) < tol
    safe_diff = np.where(exact_mask, 1.0, diff)
    terms = w[None, :] / safe_diff
    num = np.sum(terms * y_nodes[None, :], axis=1)
    den = np.sum(terms, axis=1)
    out = num / den
    hit_rows = np.any(exact_mask, axis=1)
    if np.any(hit_rows):
        hit_cols = np.argmax(exact_mask[hit_rows], axis=1)
        out[hit_rows] = y_nodes[hit_cols]
    return out


def lagrange_equispaced(f, n: int, x_eval: np.ndarray, x_nodes: np.ndarray | None = None, y_nodes: np.ndarray | None = None) -> np.ndarray:
    x = equispaced_nodes(n) if x_nodes is None else x_nodes
    y = f(x) if y_nodes is None else y_nodes
    w = barycentric_weights_general(x)
    return barycentric_eval(x, y, w, x_eval)


def chebyshev_barycentric(f, n: int, x_eval: np.ndarray, x_nodes: np.ndarray | None = None, y_nodes: np.ndarray | None = None) -> np.ndarray:
    x = chebyshev_second_kind_nodes(n) if x_nodes is None else x_nodes
    y = f(x) if y_nodes is None else y_nodes
    w = chebyshev_barycentric_weights(n)
    return barycentric_eval(x, y, w, x_eval)


def _solve_tridiagonal_thomas(a: np.ndarray, b: np.ndarray, c: np.ndarray, d: np.ndarray) -> np.ndarray:
    """O(n) Thomas algorithm for tridiagonal linear system."""
    n = len(d)
    c_p = np.zeros(n, dtype=float)
    d_p = np.zeros(n, dtype=float)
    c_p[0] = c[0] / b[0]
    d_p[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * c_p[i - 1]
        c_p[i] = c[i] / denom if i < n - 1 else 0.0
        d_p[i] = (d[i] - a[i] * d_p[i - 1]) / denom
    x = np.zeros(n, dtype=float)
    x[-1] = d_p[-1]
    for i in range(n - 2, -1, -1):
        x[i] = d_p[i] - c_p[i] * x[i + 1]
    return x


def cubic_spline_not_a_knot(x_nodes: np.ndarray, y_nodes: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """Not-a-knot cubic spline via O(n) tridiagonal Thomas solve."""
    x = np.asarray(x_nodes, dtype=float)
    y = np.asarray(y_nodes, dtype=float)
    x_eval_arr = np.atleast_1d(np.asarray(x_eval, dtype=float))
    n = len(x)
    if n < 2:
        raise ValueError("Need at least 2 nodes.")
    if not np.all(np.diff(x) > 0):
        raise ValueError("x_nodes must be strictly increasing.")
    if n == 2:
        return np.interp(x_eval_arr, x, y)
    if n == 3:
        w = barycentric_weights_general(x)
        return barycentric_eval(x, y, w, x_eval_arr)

    h = np.diff(x)
    # Build interior tridiagonal equations for c[1..n-2] by eliminating c[0] and c[n-1]
    # Not-a-knot left: h[1]*c[0] - (h[0]+h[1])*c[1] + h[0]*c[2] = 0
    # => c[0] = ((h[0]+h[1])/h[1])*c[1] - (h[0]/h[1])*c[2]
    # Not-a-knot right: h[-1]*c[-3] - (h[-2]+h[-1])*c[-2] + h[-2]*c[-1] = 0
    # => c[-1] = ((h[-2]+h[-1])/h[-2])*c[-2] - (h[-1]/h[-2])*c[-3]
    m = n - 2
    a = np.zeros(m, dtype=float)
    b = np.zeros(m, dtype=float)
    c_sup = np.zeros(m, dtype=float)
    rhs = np.zeros(m, dtype=float)
    for k in range(m):
        i = k + 1
        a[k] = h[i - 1]
        b[k] = 2.0 * (h[i - 1] + h[i])
        c_sup[k] = h[i]
        rhs[k] = 3.0 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])

    # Substitute c[0] into k=0 (i=1)
    b[0] += h[0] * (h[0] + h[1]) / h[1]
    c_sup[0] -= h[0] * h[0] / h[1]
    a[0] = 0.0

    # Substitute c[n-1] into k=m-1 (i=n-2)
    b[-1] += h[-1] * (h[-2] + h[-1]) / h[-2]
    a[-1] -= h[-1] * h[-1] / h[-2]
    c_sup[-1] = 0.0

    c_inner = _solve_tridiagonal_thomas(a, b, c_sup, rhs)
    c = np.zeros(n, dtype=float)
    c[1:-1] = c_inner
    c[0] = ((h[0] + h[1]) * c[1] - h[0] * c[2]) / h[1]
    c[-1] = ((h[-2] + h[-1]) * c[-2] - h[-1] * c[-3]) / h[-2]

    b_coef = (y[1:] - y[:-1]) / h - h * (2.0 * c[:-1] + c[1:]) / 3.0
    d_coef = (c[1:] - c[:-1]) / (3.0 * h)

    idx = np.clip(np.searchsorted(x, x_eval_arr, side="right") - 1, 0, n - 2)
    dx = x_eval_arr - x[idx]
    return y[idx] + b_coef[idx] * dx + c[idx] * dx**2 + d_coef[idx] * dx**3


def pchip_monotone(x_nodes: np.ndarray, y_nodes: np.ndarray, x_eval: np.ndarray) -> np.ndarray:
    """Fritsch-Carlson monotone piecewise cubic Hermite interpolation."""
    x = np.asarray(x_nodes, dtype=float)
    y = np.asarray(y_nodes, dtype=float)
    x_eval_arr = np.atleast_1d(np.asarray(x_eval, dtype=float))
    n = len(x)
    if n < 2:
        raise ValueError("Need at least 2 nodes.")
    if not np.all(np.diff(x) > 0):
        raise ValueError("x_nodes must be strictly increasing.")
    if n == 2:
        return np.interp(x_eval_arr, x, y)

    h = np.diff(x)
    delta = np.diff(y) / h
    d = np.zeros(n, dtype=float)
    for k in range(1, n - 1):
        if delta[k - 1] * delta[k] > 0.0:
            w1 = 2.0 * h[k] + h[k - 1]
            w2 = h[k] + 2.0 * h[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])

    def _end_slope(h0, h1, del0, del1):
        s = ((2.0 * h0 + h1) * del0 - h0 * del1) / (h0 + h1)
        if np.sign(s) != np.sign(del0):
            return 0.0
        if np.sign(del0) != np.sign(del1) and abs(s) > abs(3.0 * del0):
            return 3.0 * del0
        return s

    d[0] = _end_slope(h[0], h[1], delta[0], delta[1])
    d[-1] = _end_slope(h[-1], h[-2], delta[-1], delta[-2])

    idx = np.clip(np.searchsorted(x, x_eval_arr, side="right") - 1, 0, n - 2)
    hk = h[idx]
    t = (x_eval_arr - x[idx]) / hk
    h00 = 2.0 * t**3 - 3.0 * t**2 + 1.0
    h10 = t**3 - 2.0 * t**2 + t
    h01 = -2.0 * t**3 + 3.0 * t**2
    h11 = t**3 - t**2
    return h00 * y[idx] + h10 * hk * d[idx] + h01 * y[idx + 1] + h11 * hk * d[idx + 1]


def get_regimes():
    return {
        "runge": ("Runge 1/(1+25x^2)", lambda x: 1.0 / (1.0 + 25.0 * x**2)),
        "abs_kink": ("Non-smooth |x|", lambda x: np.abs(x)),
        "step_sigmoid": ("Sharp Sigmoid", lambda x: 1.0 / (1.0 + np.exp(np.clip(-20.0 * (x - 0.1), -500.0, 500.0)))),
        "smooth_analytic": ("Smooth exp(sin 3x)", lambda x: np.exp(np.sin(3.0 * x))),
    }
