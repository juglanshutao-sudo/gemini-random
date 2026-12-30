import math

def dtw_distance(s1, s2, window=None):
    if not s1 or not s2:
        raise ValueError("Series must be non-empty")
    a = [float(x) for x in s1]
    b = [float(x) for x in s2]
    if not all(math.isfinite(x) for x in a) or not all(math.isfinite(x) for x in b):
        raise ValueError("Series must contain finite values")
    n, m = len(a), len(b)
    w = max(n, m) if window is None else max(int(window), abs(n - m))
    if window is not None and (isinstance(window, bool) or int(window) < 0):
        raise ValueError("window must be non-negative integer")
    INF = float("inf")
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for i in range(1, n + 1):
        j_lo = max(1, i - w)
        j_hi = min(m, i + w)
        for j in range(j_lo, j_hi + 1):
            cost = (a[i - 1] - b[j - 1]) ** 2
            dp[i][j] = cost + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])
    # Backtrack optimal warping path
    path = []
    i, j = n, m
    while i > 0 or j > 0:
        path.append((i - 1, j - 1))
        cands = []
        if i > 0 and j > 0: cands.append((dp[i - 1][j - 1], i - 1, j - 1))
        if i > 0: cands.append((dp[i - 1][j], i - 1, j))
        if j > 0: cands.append((dp[i][j - 1], i, j - 1))
        _, i, j = min(cands, key=lambda t: t[0])
    path.reverse()
    return math.sqrt(dp[n][m]), path

def lb_keogh(s1, s2, radius):
    if len(s1) != len(s2) or not s1:
        raise ValueError("LB_Keogh requires equal-length non-empty series")
    r = int(radius)
    if isinstance(radius, bool) or r < 0:
        raise ValueError("radius must be non-negative integer")
    n = len(s1)
    acc = 0.0
    for i in range(n):
        lo = min(s2[max(0, i - r):min(n, i + r + 1)])
        hi = max(s2[max(0, i - r):min(n, i + r + 1)])
        v = s1[i]
        if v > hi: acc += (v - hi) ** 2
        elif v < lo: acc += (lo - v) ** 2
    return math.sqrt(acc)
