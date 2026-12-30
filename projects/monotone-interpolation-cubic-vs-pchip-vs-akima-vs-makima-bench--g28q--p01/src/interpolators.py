import numpy as np

def _eval_hermite(x, y, m, xq):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    m = np.asarray(m, dtype=float)
    xq = np.asarray(xq, dtype=float)
    idx = np.clip(np.searchsorted(x, xq, side="right") - 1, 0, len(x) - 2)
    h = x[idx + 1] - x[idx]
    t = (xq - x[idx]) / h
    t2 = t * t
    t3 = t2 * t
    h00 = 2 * t3 - 3 * t2 + 1
    h10 = t3 - 2 * t2 + t
    h01 = -2 * t3 + 3 * t2
    h11 = t3 - t2
    return h00 * y[idx] + h10 * h * m[idx] + h01 * y[idx + 1] + h11 * h * m[idx + 1]

def natural_cubic_spline(x, y, xq):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    A = np.zeros((n, n), dtype=float)
    b = np.zeros(n, dtype=float)
    A[0, 0] = 2.0
    A[0, 1] = 1.0
    b[0] = 3.0 * d[0]
    A[n - 1, n - 2] = 1.0
    A[n - 1, n - 1] = 2.0
    b[n - 1] = 3.0 * d[-1]
    for i in range(1, n - 1):
        A[i, i - 1] = h[i]
        A[i, i] = 2.0 * (h[i - 1] + h[i])
        A[i, i + 1] = h[i - 1]
        b[i] = 3.0 * (h[i] * d[i - 1] + h[i - 1] * d[i])
    m = np.linalg.solve(A, b)
    return _eval_hermite(x, y, m, xq)

def pchip_interpolate(x, y, xq):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros(n, dtype=float)
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1 = 2 * h[i] + h[i - 1]
            w2 = h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        else:
            m[i] = 0.0
    # Endpoint slopes (Fritsch-Butland / SciPy one-sided 3-point formula)
    def _edge(h0, h1, d0, d1):
        s = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if np.sign(s) != np.sign(d0):
            return 0.0
        if np.sign(d0) != np.sign(d1) and abs(s) > abs(3 * d0):
            return 3.0 * d0
        return s
    m[0] = _edge(h[0], h[1], d[0], d[1]) if n > 2 else d[0]
    m[-1] = _edge(h[-1], h[-2], d[-1], d[-2]) if n > 2 else d[-1]
    return _eval_hermite(x, y, m, xq)

def _akima_core(x, y, xq, modified=False):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    h = np.diff(x)
    d = np.diff(y) / h
    # Pad slopes by 2 on each side
    dp = np.empty(len(d) + 4, dtype=float)
    dp[2:-2] = d
    dp[1] = 2 * d[0] - d[1] if len(d) > 1 else d[0]
    dp[0] = 2 * dp[1] - d[0]
    dp[-2] = 2 * d[-1] - d[-2] if len(d) > 1 else d[-1]
    dp[-1] = 2 * dp[-2] - d[-1]
    m = np.zeros(n, dtype=float)
    for i in range(n):
        dm2, dm1, d0, d1 = dp[i], dp[i + 1], dp[i + 2], dp[i + 3]
        if modified:
            w1 = abs(d1 - d0) + abs(d1 + d0) / 2.0
            w2 = abs(dm1 - dm2) + abs(dm1 + dm2) / 2.0
        else:
            w1 = abs(d1 - d0)
            w2 = abs(dm1 - dm2)
        if w1 + w2 == 0.0:
            m[i] = 0.5 * (dm1 + d0)
        else:
            m[i] = (w1 * dm1 + w2 * d0) / (w1 + w2)
    return _eval_hermite(x, y, m, xq)

def akima_interpolate(x, y, xq):
    return _akima_core(x, y, xq, modified=False)

def makima_interpolate(x, y, xq):
    return _akima_core(x, y, xq, modified=True)
