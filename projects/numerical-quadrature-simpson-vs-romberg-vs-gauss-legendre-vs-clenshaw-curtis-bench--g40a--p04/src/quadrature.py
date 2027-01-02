import functools
import math
import numpy as np


def _validate_n_pts(n_pts):
    if isinstance(n_pts, bool) or not isinstance(n_pts, int) or n_pts < 2:
        raise ValueError("n_pts must be an integer >= 2")


def _eval_vec(f, x):
    return np.broadcast_to(np.asarray(f(x), dtype=np.float64), x.shape)


@functools.lru_cache(maxsize=64)
def _cached_leggauss(n):
    return np.polynomial.legendre.leggauss(n)


def composite_simpson(f, a, b, n_pts):
    _validate_n_pts(n_pts)
    n = max(2, n_pts - 1)
    if n % 2 == 1:
        n += 1
    x = np.linspace(a, b, n + 1)
    y = _eval_vec(f, x)
    h = (b - a) / n
    return float((h / 3.0) * (y[0] + y[-1] + 4.0 * np.sum(y[1:-1:2]) + 2.0 * np.sum(y[2:-2:2])))


def romberg_quad(f, a, b, n_pts):
    _validate_n_pts(n_pts)
    # Single vectorized evaluation on 2^k + 1 grid for fair wall-clock parity
    k_max = max(1, int(math.floor(math.log2(max(2, n_pts - 1)))))
    m = 1 << k_max
    x_all = np.linspace(a, b, m + 1)
    y_all = _eval_vec(f, x_all)
    R = np.zeros((k_max + 1, k_max + 1), dtype=np.float64)
    h = b - a
    R[0, 0] = 0.5 * h * (y_all[0] + y_all[-1])
    for i in range(1, k_max + 1):
        h *= 0.5
        step = m >> i
        odd_sum = float(np.sum(y_all[step:m:2 * step]))
        R[i, 0] = 0.5 * R[i - 1, 0] + h * odd_sum
        p4 = 4.0
        for j in range(1, i + 1):
            R[i, j] = R[i, j - 1] + (R[i, j - 1] - R[i - 1, j - 1]) / (p4 - 1.0)
            p4 *= 4.0
    return float(R[k_max, k_max])


def gauss_legendre_quad(f, a, b, n_pts, use_cache=True):
    _validate_n_pts(n_pts)
    nodes, weights = _cached_leggauss(n_pts) if use_cache else np.polynomial.legendre.leggauss(n_pts)
    t = 0.5 * (b - a) * nodes + 0.5 * (b + a)
    y = _eval_vec(f, t)
    return float(0.5 * (b - a) * np.dot(weights, y))


def clenshaw_curtis_quad(f, a, b, n_pts):
    _validate_n_pts(n_pts)
    n = max(2, n_pts - 1)
    if n % 2 == 1:
        n += 1
    k = np.arange(n + 1, dtype=np.float64)
    theta = k * np.pi / n
    x_cheb = np.cos(theta)
    t = 0.5 * (b - a) * x_cheb + 0.5 * (b + a)
    y = _eval_vec(f, t)
    v = np.concatenate([y, y[n - 1:0:-1]])
    c = np.fft.rfft(v).real / n
    c[0] *= 0.5
    c[-1] *= 0.5
    idx = np.arange(0, n + 1, 2, dtype=np.float64)
    w = 2.0 / (1.0 - idx * idx)
    val = float(np.dot(c[0::2], w))
    return 0.5 * (b - a) * val
