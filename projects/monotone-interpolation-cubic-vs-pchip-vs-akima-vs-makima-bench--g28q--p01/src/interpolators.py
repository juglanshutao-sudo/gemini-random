import numpy as np

def _validate_knots(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 1 or y.ndim != 1 or len(x) != len(y) or len(x) < 2:
        raise ValueError("x and y must be 1D arrays of equal length >= 2")
    if not (np.all(np.isfinite(x)) and np.all(np.isfinite(y))):
        raise ValueError("x and y must be finite")
    if np.any(np.diff(x) <= 0.0):
        raise ValueError("x must be strictly increasing")
    return x, y

def _thomas_solve(lower, diag, upper, rhs):
    n = len(diag)
    c = np.empty(n, dtype=float)
    d = np.empty(n, dtype=float)
    c[0] = upper[0] / diag[0]
    d[0] = rhs[0] / diag[0]
    for i in range(1, n):
        denom = diag[i] - lower[i - 1] * c[i - 1]
        c[i] = upper[i] / denom if i < n - 1 else 0.0
        d[i] = (rhs[i] - lower[i - 1] * d[i - 1]) / denom
    out = np.empty(n, dtype=float)
    out[-1] = d[-1]
    for i in range(n - 2, -1, -1):
        out[i] = d[i] - c[i] * out[i + 1]
    return out

def _eval_hermite(x, y, m, xq):
    xq = np.asarray(xq, dtype=float)
    idx = np.clip(np.searchsorted(x, xq, side="right") - 1, 0, len(x) - 2)
    h = x[idx + 1] - x[idx]
    t = (xq - x[idx]) / h
    t2 = t * t
    t3 = t2 * t
    return ((2 * t3 - 3 * t2 + 1) * y[idx] + (t3 - 2 * t2 + t) * h * m[idx]
            + (-2 * t3 + 3 * t2) * y[idx + 1] + (t3 - t2) * h * m[idx + 1])

def natural_cubic_spline(x, y, xq):
    x, y = _validate_knots(x, y)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    if n == 2:
        m = np.array([d[0], d[0]], dtype=float)
        return _eval_hermite(x, y, m, xq)
    lower = np.zeros(n - 1, dtype=float)
    diag = np.zeros(n, dtype=float)
    upper = np.zeros(n - 1, dtype=float)
    rhs = np.zeros(n, dtype=float)
    diag[0] = 2.0; upper[0] = 1.0; rhs[0] = 3.0 * d[0]
    lower[-1] = 1.0; diag[-1] = 2.0; rhs[-1] = 3.0 * d[-1]
    for i in range(1, n - 1):
        lower[i - 1] = h[i]
        diag[i] = 2.0 * (h[i - 1] + h[i])
        upper[i] = h[i - 1]
        rhs[i] = 3.0 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = _thomas_solve(lower, diag, upper, rhs)
    return _eval_hermite(x, y, m, xq)

def pchip_interpolate(x, y, xq):
    x, y = _validate_knots(x, y)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    if n == 2:
        m = np.array([d[0], d[0]], dtype=float)
        return _eval_hermite(x, y, m, xq)
    m = np.zeros(n, dtype=float)
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0.0:
            w1 = 2.0 * h[i] + h[i - 1]
            w2 = h[i] + 2.0 * h[i - 1]
            # Overflow-safe scaled harmonic mean
            s_max = max(abs(d[i - 1]), abs(d[i]))
            r0 = d[i - 1] / s_max
            r1 = d[i] / s_max
            m[i] = s_max * (w1 + w2) * r0 * r1 / (w1 * r1 + w2 * r0)
        else:
            m[i] = 0.0
    def _edge(h0, h1, d0, d1):
        s = ((2.0 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if np.sign(s) != np.sign(d0):
            return 0.0
        if np.sign(d0) != np.sign(d1) and abs(s) > abs(3.0 * d0):
            return 3.0 * d0
        return s
    m[0] = _edge(h[0], h[1], d[0], d[1])
    m[-1] = _edge(h[-1], h[-2], d[-1], d[-2])
    return _eval_hermite(x, y, m, xq)

def _akima_core(x, y, xq, modified=False):
    x, y = _validate_knots(x, y)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    if n == 2:
        m = np.array([d[0], d[0]], dtype=float)
        return _eval_hermite(x, y, m, xq)
    dp = np.empty(len(d) + 4, dtype=float)
    dp[2:-2] = d
    dp[1] = 2.0 * d[0] - d[1]
    dp[0] = 2.0 * dp[1] - d[0]
    dp[-2] = 2.0 * d[-1] - d[-2]
    dp[-1] = 2.0 * dp[-2] - d[-1]
    scale = max(float(np.max(np.abs(dp))), 1.0)
    tol = 1e-12 * scale
    m = np.zeros(n, dtype=float)
    for i in range(n):
        dm2, dm1, d0, d1 = dp[i], dp[i + 1], dp[i + 2], dp[i + 3]
        if modified:
            w1 = abs(d1 - d0) + abs(d1 + d0) / 2.0
            w2 = abs(dm1 - dm2) + abs(dm1 + dm2) / 2.0
        else:
            w1 = abs(d1 - d0)
            w2 = abs(dm1 - dm2)
        if w1 + w2 <= tol:
            m[i] = 0.5 * (dm1 + d0)
        else:
            m[i] = (w1 * dm1 + w2 * d0) / (w1 + w2)
    return _eval_hermite(x, y, m, xq)

def akima_interpolate(x, y, xq):
    return _akima_core(x, y, xq, modified=False)

def makima_interpolate(x, y, xq):
    return _akima_core(x, y, xq, modified=True)
