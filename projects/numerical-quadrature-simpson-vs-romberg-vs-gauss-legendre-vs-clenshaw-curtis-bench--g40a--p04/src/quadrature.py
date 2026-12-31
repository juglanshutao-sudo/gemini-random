"""High-Order 1D Numerical Quadrature: Composite Simpson, Romberg, Gauss-Legendre, Clenshaw-Curtis."""
from __future__ import annotations
import math
from typing import Callable
import numpy as np


def composite_simpson(f: Callable, a: float, b: float, n_pts: int) -> float:
    # Ensure odd number of nodes (even intervals) >= 3
    m = max(2, n_pts - 1)
    if m % 2 == 1:
        m += 1
    x = np.linspace(a, b, m + 1)
    y = f(x)
    h = (b - a) / m
    return float((h / 3.0) * (y[0] + y[-1] + 4.0 * np.sum(y[1:-1:2]) + 2.0 * np.sum(y[2:-2:2])))


def romberg_quad(f: Callable, a: float, b: float, n_pts: int) -> float:
    # Number of Romberg levels k such that 2^k + 1 <= n_pts
    k_max = max(1, int(math.floor(math.log2(max(2, n_pts - 1)))))
    R = np.zeros((k_max + 1, k_max + 1), dtype=np.float64)
    h = b - a
    R[0, 0] = 0.5 * h * float(f(np.array([a]))[0] + f(np.array([b]))[0])
    for i in range(1, k_max + 1):
        h *= 0.5
        pts = a + (2 * np.arange(1, 2 ** (i - 1) + 1) - 1) * h
        R[i, 0] = 0.5 * R[i - 1, 0] + h * float(np.sum(f(pts)))
        p4 = 4.0
        for j in range(1, i + 1):
            R[i, j] = R[i, j - 1] + (R[i, j - 1] - R[i - 1, j - 1]) / (p4 - 1.0)
            p4 *= 4.0
    return float(R[k_max, k_max])


def gauss_legendre_quad(f: Callable, a: float, b: float, n_pts: int) -> float:
    nodes, weights = np.polynomial.legendre.leggauss(max(2, n_pts))
    xm = 0.5 * (b + a)
    xr = 0.5 * (b - a)
    return float(xr * np.dot(weights, f(xm + xr * nodes)))


def clenshaw_curtis_quad(f: Callable, a: float, b: float, n_pts: int) -> float:
    # Waldvogel FFT-based Clenshaw-Curtis weights on n_pts = N + 1 Chebyshev extrema
    N = max(2, n_pts - 1)
    if N % 2 == 1:
        N += 1
    theta = np.pi * np.arange(N + 1) / N
    x = np.cos(theta)
    xm, xr = 0.5 * (b + a), 0.5 * (b - a)
    fx = f(xm + xr * x)
    # DCT-I via real FFT of mirrored sequence
    v = np.concatenate([fx, fx[-2:0:-1]])
    coeffs = np.real(np.fft.rfft(v)) / N
    coeffs[0] *= 0.5
    coeffs[-1] *= 0.5
    # Integral of T_k(x) on [-1, 1] is 2/(1 - k^2) for even k, 0 for odd k
    ks = np.arange(0, N + 1, 2)
    w_even = 2.0 / (1.0 - ks * ks)
    return float(xr * np.dot(coeffs[0::2], w_even))
