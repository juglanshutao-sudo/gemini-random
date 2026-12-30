import math
import numpy as np
from scipy.optimize import brentq


def _validate_sample(x):
    arr = np.asarray(x, dtype=float).ravel()
    if arr.size < 4 or not np.all(np.isfinite(arr)):
        raise ValueError("Sample must contain at least 4 finite numeric observations")
    return arr


def bw_silverman(x):
    arr = _validate_sample(x)
    n = arr.size
    std = float(np.std(arr, ddof=1))
    iqr = float(np.subtract(*np.percentile(arr, [75, 25])))
    scale = min(std, iqr / 1.349) if iqr > 0 else std
    return float(max(0.9 * scale * (n ** -0.2), 1e-6))


def bw_scott(x):
    arr = _validate_sample(x)
    n = arr.size
    std = float(np.std(arr, ddof=1))
    return float(max(1.059 * std * (n ** -0.2), 1e-6))


def _phi_deriv(u, order):
    phi = np.exp(-0.5 * u * u) / math.sqrt(2.0 * math.pi)
    if order == 4:
        return (u ** 4 - 6.0 * u ** 2 + 3.0) * phi
    if order == 6:
        return (u ** 6 - 15.0 * u ** 4 + 45.0 * u ** 2 - 15.0) * phi
    raise ValueError("Unsupported derivative order")


def bw_sheather_jones(x):
    """True Sheather-Jones Solve-the-Equation (STE) bandwidth selector (scale-equivariant)."""
    arr = _validate_sample(x)
    n = arr.size
    std = float(np.std(arr, ddof=1))
    iqr = float(np.subtract(*np.percentile(arr, [75, 25])))
    scale = min(std, iqr / 1.349) if iqr > 0 else std
    if scale <= 1e-12:
        return 1e-6
    # Standardize to unit scale for exact scale-equivariance and numerical conditioning
    z = (arr - float(np.mean(arr))) / scale
    diffs = z[:, None] - z[None, :]
    # Exact AMSE-optimal normal-reference pilots for psi_6 (n^-1/9) and psi_4 (n^-1/7)
    a = 0.920 * 1.349 * (n ** (-1.0 / 7.0))
    b = 0.912 * 1.349 * (n ** (-1.0 / 9.0))
    sd_b = float(np.mean(_phi_deriv(diffs / b, 6))) / (b ** 7)
    td_a = float(np.mean(_phi_deriv(diffs / a, 4))) / (a ** 5)
    sd_b = min(sd_b, -1e-6)
    td_a = max(td_a, 1e-6)
    r_k = 1.0 / (2.0 * math.sqrt(math.pi))
    c_alpha = 1.357 * ((abs(td_a / sd_b)) ** (1.0 / 7.0))

    def ste_residual(h):
        alpha = max(c_alpha * (h ** (5.0 / 7.0)), 1e-4)
        psi4_hat = float(np.mean(_phi_deriv(diffs / alpha, 4))) / (alpha ** 5)
        psi4_hat = max(psi4_hat, 1e-6)
        return (r_k / (n * psi4_hat)) ** 0.2 - h

    lo, hi = 0.02, 3.0
    f_lo, f_hi = ste_residual(lo), ste_residual(hi)
    if f_lo * f_hi < 0:
        h_std = float(brentq(ste_residual, lo, hi, xtol=1e-5, maxiter=40))
    else:
        h_std = float((r_k / (n * td_a)) ** 0.2)
    return float(max(h_std * scale, 1e-6))


def bw_loocv_lscv(x, n_grid=30):
    """Least-Squares Cross-Validation (LSCV) with golden-section continuous refinement."""
    arr = _validate_sample(x)
    n = arr.size
    std = float(np.std(arr, ddof=1))
    if std <= 1e-12:
        return 1e-6
    h_ref = bw_silverman(arr)
    diffs2 = (arr[:, None] - arr[None, :]) ** 2
    c1 = 1.0 / (n * n * math.sqrt(4.0 * math.pi))
    c2 = 2.0 / (n * (n - 1) * math.sqrt(2.0 * math.pi))

    def score(h):
        t1 = float(np.sum(np.exp(-diffs2 / (4.0 * h * h)))) * c1 / h
        e2 = np.exp(-diffs2 / (2.0 * h * h))
        np.fill_diagonal(e2, 0.0)
        t2 = float(np.sum(e2)) * c2 / h
        return t1 - t2

    grid = np.geomspace(max(0.08 * h_ref, 1e-5), 2.5 * h_ref, n_grid)
    vals = [score(float(h)) for h in grid]
    idx = int(np.argmin(vals))
    # Golden-section local refinement around best grid point
    a = float(grid[max(0, idx - 1)])
    b = float(grid[min(n_grid - 1, idx + 1)])
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    fc, fd = score(c), score(d)
    for _ in range(12):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - gr * (b - a)
            fc = score(c)
        else:
            a, c, fc = c, d, fd
            d = a + gr * (b - a)
            fd = score(d)
    best_h = 0.5 * (a + b)
    return float(max(best_h, 1e-6))


def evaluate_kde(samples, grid, h):
    arr = _validate_sample(samples)
    g = np.asarray(grid, dtype=float)
    if h <= 0 or not math.isfinite(h):
        raise ValueError("Bandwidth h must be positive and finite")
    u = (g[:, None] - arr[None, :]) / h
    return np.mean(np.exp(-0.5 * u * u), axis=1) / (h * math.sqrt(2.0 * math.pi))
