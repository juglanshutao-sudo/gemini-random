import math


def _check_nonneg_int(val, name):
    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return val


def _check_series(seq, name):
    if not seq:
        raise ValueError(f"{name} must be non-empty")
    out = []
    for v in seq:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"{name} must contain only finite numbers")
        out.append(float(v))
    return out


def dtw_distance(s1, s2, window=None, strict_window=True):
    a = _check_series(s1, "s1")
    b = _check_series(s2, "s2")
    n, m = len(a), len(b)
    if window is None:
        w = max(n, m)
    else:
        w_in = _check_nonneg_int(window, "window")
        if strict_window and w_in < abs(n - m):
            raise ValueError(f"Sakoe-Chiba window={w_in} is infeasible for |len(s1)-len(s2)|={abs(n-m)}")
        w = max(w_in, abs(n - m))
    inf = float("inf")
    dp = [[inf] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(1, n + 1):
        j_lo = max(1, i - w)
        j_hi = min(m, i + w)
        for j in range(j_lo, j_hi + 1):
            cost = (a[i - 1] - b[j - 1]) ** 2
            dp[i][j] = cost + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
    path = []
    i, j = n, m
    while i > 0 and j > 0:
        path.append((i - 1, j - 1))
        choices = [(dp[i - 1][j - 1], i - 1, j - 1), (dp[i - 1][j], i - 1, j), (dp[i][j - 1], i, j - 1)]
        _, i, j = min(choices, key=lambda t: t[0])
    path.reverse()
    return math.sqrt(dp[n][m]), path


def lb_keogh(s1, s2, radius):
    a = _check_series(s1, "s1")
    b = _check_series(s2, "s2")
    r = _check_nonneg_int(radius, "radius")
    if len(a) != len(b):
        raise ValueError("LB_Keogh requires equal-length series")
    n = len(a)
    acc = 0.0
    for i, val in enumerate(a):
        lo = min(b[max(0, i - r): min(n, i + r + 1)])
        hi = max(b[max(0, i - r): min(n, i + r + 1)])
        if val > hi:
            acc += (val - hi) ** 2
        elif val < lo:
            acc += (lo - val) ** 2
    return math.sqrt(acc)
