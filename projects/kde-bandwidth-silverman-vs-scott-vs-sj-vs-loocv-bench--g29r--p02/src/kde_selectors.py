import numpy as np

def _validate_samples(x):
    arr = np.asarray(x, dtype=float).ravel()
    if arr.size < 4 or not np.all(np.isfinite(arr)):
        raise ValueError("Samples must be finite with n >= 4")
    return arr

def bw_silverman(x):
    arr = _validate_samples(x)
    n = arr.size
    sd = float(np.std(arr, ddof=1))
    iqr = float(np.percentile(arr, 75) - np.percentile(arr, 25))
    sigma = min(sd, iqr / 1.349) if iqr > 0 else sd
    return max(1e-6, 0.9 * sigma * (n ** -0.2))

def bw_scott(x):
    arr = _validate_samples(x)
    n = arr.size
    sd = float(np.std(arr, ddof=1))
    return max(1e-6, 1.059 * sd * (n ** -0.2))

def _phi_deriv(u, order):
    g = np.exp(-0.5 * u * u) / np.sqrt(2.0 * np.pi)
    if order == 4:
        return (u ** 4 - 6.0 * u ** 2 + 3.0) * g
    if order == 6:
        return (u ** 6 - 15.0 * u ** 4 + 45.0 * u ** 2 - 15.0) * g
    raise ValueError("Unsupported order")

def bw_sheather_jones(x):
    # Two-stage Sheather-Jones solve-the-equation plug-in selector
    arr = _validate_samples(x)
    n = arr.size
    sd = float(np.std(arr, ddof=1))
    iqr = float(np.percentile(arr, 75) - np.percentile(arr, 25))
    scale = min(sd, iqr / 1.349) if iqr > 0 else sd
    if scale < 1e-9:
        return 1e-6
    diffs = arr[:, None] - arr[None, :]
    # Pilot estimates for psi_6 and psi_4 using normal reference scale
    g2 = 1.241 * scale * (n ** (-1.0 / 7.0))
    psi6 = float(np.mean(_phi_deriv(diffs / g2, 6))) / (g2 ** 7)
    g1 = (-6.0 / (np.sqrt(2.0 * np.pi) * min(psi6, -1e-9) * n)) ** (1.0 / 7.0)
    psi4 = float(np.mean(_phi_deriv(diffs / g1, 4))) / (g1 ** 5)
    psi4 = max(psi4, 1e-9)
    rk = 1.0 / (2.0 * np.sqrt(np.pi))
    return max(1e-6, float((rk / (n * psi4)) ** 0.2))

def bw_loocv_lscv(x, grid_size=25):
    # Least-Squares Cross-Validation (unbiased ISE minimizer)
    arr = _validate_samples(x)
    n = arr.size
    h_ref = bw_silverman(arr)
    hs = np.geomspace(0.15 * h_ref, 2.5 * h_ref, grid_size)
    d2 = (arr[:, None] - arr[None, :]) ** 2
    best_h, best_score = h_ref, float("inf")
    inv_sqrt_4pi = 1.0 / np.sqrt(4.0 * np.pi)
    inv_sqrt_2pi = 1.0 / np.sqrt(2.0 * np.pi)
    for h in hs:
        # Term 1: integral f_hat^2 = (1 / (n^2 h sqrt(4pi))) sum exp(-d^2 / (4 h^2))
        t1 = float(np.sum(np.exp(-d2 / (4.0 * h * h)))) * inv_sqrt_4pi / (n * n * h)
        # Term 2: -(2 / (n (n-1) h sqrt(2pi))) sum_{i != j} exp(-d^2 / (2 h^2))
        K = np.exp(-d2 / (2.0 * h * h))
        np.fill_diagonal(K, 0.0)
        t2 = -2.0 * float(np.sum(K)) * inv_sqrt_2pi / (n * (n - 1) * h)
        score = t1 + t2
        if score < best_score:
            best_score, best_h = score, float(h)
    return best_h

def kde_evaluate(x, grid, h):
    arr = _validate_samples(x)
    g = np.asarray(grid, dtype=float)
    if not np.isfinite(h) or h <= 0:
        raise ValueError("Bandwidth must be finite > 0")
    u = (g[:, None] - arr[None, :]) / h
    return np.mean(np.exp(-0.5 * u * u), axis=1) / (h * np.sqrt(2.0 * np.pi))
