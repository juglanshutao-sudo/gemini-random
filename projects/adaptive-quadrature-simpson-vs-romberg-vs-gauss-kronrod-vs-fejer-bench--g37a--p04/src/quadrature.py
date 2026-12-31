import heapq
import math
import numpy as np

_GK15_X = np.array([
    0.0,
    0.20778495500789847, 0.40584515137739717, 0.58608723546769113,
    0.74153118559939444, 0.86486442335976907, 0.94910791234275852, 0.99145537112081264,
])
_GK15_WK = np.array([
    0.20948214108472783,
    0.20443294007529889, 0.19035057806478541, 0.16900472663926790,
    0.14065325971552592, 0.10479001032225018, 0.06309209262997855, 0.02293532201052922,
])
_GK15_WG = np.array([
    0.41795918367346939,
    0.0, 0.38183005050511894, 0.0,
    0.27970539148927667, 0.0, 0.12948496616886969, 0.0,
])
_FEJER2_CACHE = {}


def _check_tol(tol: float):
    if not math.isfinite(tol) or tol <= 0.0:
        raise ValueError("tol must be finite and > 0")


def quad_adaptive_simpson(f, a: float, b: float, tol: float = 1e-10, max_depth: int = 24):
    _check_tol(tol)
    if a == b:
        return 0.0, 0
    evals = 0

    def ev(x):
        nonlocal evals
        evals += 1
        return float(f(x))

    fa, fb, fm = ev(a), ev(b), ev(0.5 * (a + b))
    whole = (b - a) / 6.0 * (fa + 4.0 * fm + fb)
    stack = [(a, b, fa, fm, fb, whole, tol, max_depth)]
    total = 0.0
    while stack:
        lo, hi, flo, fmid, fhi, S, t, d = stack.pop()
        mid = 0.5 * (lo + hi)
        lm = 0.5 * (lo + mid)
        rm = 0.5 * (mid + hi)
        flm, frm = ev(lm), ev(rm)
        left = (mid - lo) / 6.0 * (flo + 4.0 * flm + fmid)
        right = (hi - mid) / 6.0 * (fmid + 4.0 * frm + fhi)
        delta = left + right - S
        if d <= 0 or abs(delta) <= 15.0 * t:
            total += left + right + delta / 15.0
        else:
            stack.append((mid, hi, fmid, frm, fhi, right, 0.5 * t, d - 1))
            stack.append((lo, mid, flo, flm, fmid, left, 0.5 * t, d - 1))
    return total, evals


def quad_romberg(f, a: float, b: float, tol: float = 1e-10, max_level: int = 14):
    _check_tol(tol)
    if a == b:
        return 0.0, 0
    R = np.zeros((max_level + 1, max_level + 1), dtype=np.float64)
    h = b - a
    R[0, 0] = 0.5 * h * (float(f(a)) + float(f(b)))
    evals = 2
    for i in range(1, max_level + 1):
        h *= 0.5
        n_new = 1 << (i - 1)
        xs = a + (2 * np.arange(n_new) + 1) * h
        vals = np.array([float(f(x)) for x in xs])
        evals += n_new
        R[i, 0] = 0.5 * R[i - 1, 0] + h * float(np.sum(vals))
        p4 = 4.0
        for j in range(1, i + 1):
            R[i, j] = R[i, j - 1] + (R[i, j - 1] - R[i - 1, j - 1]) / (p4 - 1.0)
            p4 *= 4.0
        if i >= 2 and abs(R[i, i] - R[i - 1, i - 1]) <= tol:
            return float(R[i, i]), evals
    return float(R[max_level, max_level]), evals


def quad_gauss_kronrod(f, a: float, b: float, tol: float = 1e-10, max_sub: int = 512):
    _check_tol(tol)
    if a == b:
        return 0.0, 0
    evals = 0

    def gk15(lo, hi):
        nonlocal evals
        mid = 0.5 * (lo + hi)
        half = 0.5 * (hi - lo)
        f0 = float(f(mid))
        evals += 1
        res_k = _GK15_WK[0] * f0
        res_g = _GK15_WG[0] * f0
        for j in range(1, len(_GK15_X)):
            dx = half * _GK15_X[j]
            fsum = float(f(mid - dx)) + float(f(mid + dx))
            evals += 2
            res_k += _GK15_WK[j] * fsum
            if _GK15_WG[j] != 0.0:
                res_g += _GK15_WG[j] * fsum
        val_k = res_k * half
        val_g = res_g * half
        return val_k, abs(val_k - val_g)

    v0, e0 = gk15(a, b)
    # Max-heap via negative error
    heap = [(-e0, a, b, v0)]
    total_val = v0
    total_err = e0
    while total_err > tol and len(heap) < max_sub:
        neg_err, lo, hi, val = heapq.heappop(heap)
        err = -neg_err
        mid = 0.5 * (lo + hi)
        vl, el = gk15(lo, mid)
        vr, er = gk15(mid, hi)
        total_val += (vl + vr - val)
        total_err += (el + er - err)
        heapq.heappush(heap, (-el, lo, mid, vl))
        heapq.heappush(heap, (-er, mid, hi, vr))
    return float(total_val), evals


def _fejer2_weights(n: int):
    if n not in _FEJER2_CACHE:
        k = np.arange(1, n + 1)
        theta = k * np.pi / (n + 1)
        x = np.cos(theta)
        w = np.zeros(n, dtype=np.float64)
        m = (n + 1) // 2
        for j in range(1, m + 1):
            w += (2.0 / (2 * j - 1)) * np.sin((2 * j - 1) * theta)
        w *= (2.0 / (n + 1)) * np.sin(theta)
        _FEJER2_CACHE[n] = (x, w)
    return _FEJER2_CACHE[n]


def quad_fejer2(f, a: float, b: float, tol: float = 1e-10, max_order: int = 511):
    _check_tol(tol)
    if max_order < 7:
        raise ValueError("max_order must be >= 7")
    if a == b:
        return 0.0, 0
    mid = 0.5 * (a + b)
    half = 0.5 * (b - a)
    n = 7
    x, w = _fejer2_weights(n)
    vals = np.array([float(f(mid + half * p)) for p in x])
    evals = n
    prev = float(half * np.dot(w, vals))
    while 2 * n + 1 <= max_order:
        n_next = 2 * n + 1
        x_next, w_next = _fejer2_weights(n_next)
        # Nested Fejer-II reuse: previous n nodes sit at odd indices 1, 3, 5, ...
        new_vals = np.empty(n_next, dtype=np.float64)
        new_vals[1::2] = vals
        even_pts = mid + half * x_next[0::2]
        new_vals[0::2] = np.array([float(f(p)) for p in even_pts])
        evals += len(even_pts)
        cur = float(half * np.dot(w_next, new_vals))
        if abs(cur - prev) <= tol:
            return cur, evals
        prev = cur
        vals = new_vals
        n = n_next
    return float(prev), evals


def make_problem(family: str, seed: int = 11):
    rng = np.random.default_rng(seed)
    if family == "Runge Peak":
        c = float(rng.uniform(16.0, 36.0))
        sc = math.sqrt(c)
        return (lambda x, c=c: 1.0 / (1.0 + c * x * x)), -1.0, 1.0, 2.0 * math.atan(sc) / sc
    if family == "Oscillatory":
        w = float(rng.uniform(9.0, 15.0))
        d = 0.5
        exact = (d - math.exp(-2.0 * d) * (d * math.cos(2.0 * w) - w * math.sin(2.0 * w))) / (d * d + w * w)
        return (lambda x, w=w, d=d: math.exp(-d * x) * math.cos(w * x)), 0.0, 2.0, exact
    if family == "Endpoint Sqrt":
        # int_0^1 sqrt(x) * ln(1 + a*x) dx for a=1 (exact closed form) scaled by smooth factor
        scale = float(rng.uniform(0.8, 1.4))
        exact = scale * ((2.0 / 3.0) * math.log(2.0) + 8.0 / 9.0 - math.pi / 3.0)
        return (lambda x, s=scale: s * math.sqrt(x) * math.log(1.0 + x)), 0.0, 1.0, exact
    raise ValueError(f"Unknown problem family: {family}")


PROBLEMS = {
    "Runge Peak": make_problem("Runge Peak", seed=11),
    "Oscillatory": make_problem("Oscillatory", seed=11),
    "Endpoint Sqrt": make_problem("Endpoint Sqrt", seed=11),
}

SOLVERS = {
    "Adaptive Simpson": quad_adaptive_simpson,
    "Romberg": quad_romberg,
    "Gauss-Kronrod (G7/K15)": quad_gauss_kronrod,
    "Fejer Type-II": quad_fejer2,
}
