from dataclasses import dataclass
from typing import Callable, Tuple
import math
import time


@dataclass
class Opt1DResult:
    method: str
    x_best: float
    f_best: float
    fevals: int
    wall_ms: float


def _validate_bounds(a: float, b: float, tol: float) -> None:
    if not (math.isfinite(a) and math.isfinite(b) and a < b):
        raise ValueError("Require finite bounds with a < b.")
    if not (math.isfinite(tol) and tol > 0.0):
        raise ValueError("Require finite tol > 0.")


def golden_section(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8, max_evals: int = 300) -> Opt1DResult:
    _validate_bounds(a, b, tol)
    t0 = time.perf_counter()
    invphi = (math.sqrt(5.0) - 1.0) / 2.0
    invphi2 = (3.0 - math.sqrt(5.0)) / 2.0
    h = b - a
    if h <= tol:
        xm = 0.5 * (a + b)
        return Opt1DResult("GoldenSection", xm, f(xm), 1, (time.perf_counter() - t0) * 1000.0)
    c = a + invphi2 * h
    d = a + invphi * h
    fc = f(c)
    fd = f(d)
    fevals = 2
    while h > tol and fevals < max_evals:
        if fc < fd:
            b, d, fd = d, c, fc
            h = b - a
            c = a + invphi2 * h
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            h = b - a
            d = a + invphi * h
            fd = f(d)
        fevals += 1
    xm = 0.5 * (a + b)
    fm = f(xm)
    fevals += 1
    return Opt1DResult("GoldenSection", xm, fm, fevals, (time.perf_counter() - t0) * 1000.0)


def fibonacci_search(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8) -> Opt1DResult:
    _validate_bounds(a, b, tol)
    t0 = time.perf_counter()
    if b - a <= tol:
        xm = 0.5 * (a + b)
        return Opt1DResult("Fibonacci", xm, f(xm), 1, (time.perf_counter() - t0) * 1000.0)
    eff_tol = max(tol, 1e-15 * max(abs(a), abs(b), 1.0))
    target = (b - a) / eff_tol
    fibs = [1, 1]
    while fibs[-1] < target and len(fibs) < 95:
        fibs.append(fibs[-1] + fibs[-2])
    n = len(fibs) - 1
    c = a + (fibs[n - 2] / fibs[n]) * (b - a)
    d = a + (fibs[n - 1] / fibs[n]) * (b - a)
    fc = f(c)
    fd = f(d)
    fevals = 2
    for k in range(1, n - 1):
        if fc < fd:
            b, d, fd = d, c, fc
            c = a + (fibs[n - k - 2] / fibs[n - k]) * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + (fibs[n - k - 1] / fibs[n - k]) * (b - a)
            fd = f(d)
        fevals += 1
    xm = 0.5 * (a + b)
    fm = f(xm)
    fevals += 1
    return Opt1DResult("Fibonacci", xm, fm, fevals, (time.perf_counter() - t0) * 1000.0)


def brent_minimize(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8, max_evals: int = 300) -> Opt1DResult:
    _validate_bounds(a, b, tol)
    t0 = time.perf_counter()
    if b - a <= tol:
        xm = 0.5 * (a + b)
        return Opt1DResult("BrentParabolic", xm, f(xm), 1, (time.perf_counter() - t0) * 1000.0)
    cg = 0.5 * (3.0 - math.sqrt(5.0))
    abs_floor = min(1e-11, 0.1 * tol)
    x = w = v = a + cg * (b - a)
    fx = fw = fv = f(x)
    fevals = 1
    d = 0.0
    e = 0.0
    while fevals < max_evals:
        xm = 0.5 * (a + b)
        tol1 = tol * abs(x) + abs_floor
        tol2 = 2.0 * tol1
        if abs(x - xm) <= tol2 - 0.5 * (b - a):
            break
        use_golden = True
        if abs(e) > tol1:
            r = (x - w) * (fx - fv)
            q = (x - v) * (fx - fw)
            p = (x - v) * q - (x - w) * r
            q = 2.0 * (q - r)
            if q > 0.0:
                p = -p
            q = abs(q)
            etemp = e
            e = d
            if abs(p) < abs(0.5 * q * etemp) and p > q * (a - x) and p < q * (b - x):
                d = p / q
                u = x + d
                if (u - a) < tol2 or (b - u) < tol2:
                    d = tol1 if xm >= x else -tol1
                use_golden = False
        if use_golden:
            e = (a - x) if x >= xm else (b - x)
            d = cg * e
        u = (x + d) if abs(d) >= tol1 else (x + (tol1 if d > 0 else -tol1))
        fu = f(u)
        fevals += 1
        if fu <= fx:
            if u >= x:
                a = x
            else:
                b = x
            v, fv = w, fw
            w, fw = x, fx
            x, fx = u, fu
        else:
            if u < x:
                a = u
            else:
                b = u
            if fu <= fw or w == x:
                v, fv = w, fw
                w, fw = u, fu
            elif fu <= fv or v == x or v == w:
                v, fv = u, fu
    return Opt1DResult("BrentParabolic", x, fx, fevals, (time.perf_counter() - t0) * 1000.0)


def nelder_mead_1d(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8, max_evals: int = 300) -> Opt1DResult:
    _validate_bounds(a, b, tol)
    t0 = time.perf_counter()
    if b - a <= tol:
        xm = 0.5 * (a + b)
        return Opt1DResult("NelderMead_1D", xm, f(xm), 1, (time.perf_counter() - t0) * 1000.0)
    x0 = a + 0.35 * (b - a)
    x1 = a + 0.65 * (b - a)
    f0 = f(x0)
    f1 = f(x1)
    fevals = 2
    while abs(x1 - x0) > tol and fevals < max_evals:
        if f1 < f0:
            x0, x1 = x1, x0
            f0, f1 = f1, f0
        xr = x0 + (x0 - x1)
        # Avoid collapsing onto boundary x0 when reflection exits [a, b]
        if xr < a or xr > b:
            xr = a + 0.5 * (x0 - a) if xr < a else b - 0.5 * (b - x0)
        if abs(xr - x0) < 0.25 * tol:
            # Shrink toward best point instead of collapsing prematurely
            x1 = 0.5 * (x0 + x1)
            f1 = f(x1)
            fevals += 1
            continue
        fr = f(xr)
        fevals += 1
        if fr < f0:
            xe = x0 + 2.0 * (xr - x0)
            if a <= xe <= b and abs(xe - xr) > 0.25 * tol:
                fe = f(xe)
                fevals += 1
                if fe < fr:
                    x1, f1 = xe, fe
                else:
                    x1, f1 = xr, fr
            else:
                x1, f1 = xr, fr
        elif fr < f1:
            x1, f1 = xr, fr
        else:
            xc = x0 + 0.5 * (x1 - x0)
            fc = f(xc)
            fevals += 1
            if fc < f1:
                x1, f1 = xc, fc
            else:
                # Shrink both sides safely around x0
                x_alt = x0 - 0.25 * (x1 - x0)
                if a <= x_alt <= b:
                    f_alt = f(x_alt)
                    fevals += 1
                    if f_alt < f0:
                        x1, f1 = x0, f0
                        x0, f0 = x_alt, f_alt
                    else:
                        x1, f1 = xc, fc
                else:
                    x1, f1 = xc, fc
    best_x, best_f = (x0, f0) if f0 <= f1 else (x1, f1)
    return Opt1DResult("NelderMead_1D", best_x, best_f, fevals, (time.perf_counter() - t0) * 1000.0)


def make_objective(regime: str, x_star: float) -> Tuple[Callable[[float], float], float, float, float]:
    if regime == "Smooth_Quadratic":
        return (lambda x: (x - x_star) ** 2 + 0.1 * (x - x_star) ** 4, -3.0, 3.0, x_star)
    if regime == "Kinked_Abs":
        # Non-smooth C0 objective where parabolic interpolation cannot rely on C2 smoothness
        return (lambda x: abs(x - x_star) + 0.25 * (x - x_star) ** 2, -3.0, 3.0, x_star)
    if regime == "Boundary_Near":
        # Optimum very close to left boundary a=-3.0
        xb = -2.92 + 0.04 * (x_star / 1.5)
        return (lambda x: (x - xb) ** 2 + 0.15 * (x - xb) ** 4, -3.0, 3.0, xb)
    if regime == "Skewed_Exp":
        return (lambda x: math.exp(0.7 * (x - x_star)) + math.exp(-1.4 * (x - x_star)), -3.0, 3.0, x_star + math.log(2.0) / 2.1)
    raise ValueError(f"Unknown regime: {regime}")
