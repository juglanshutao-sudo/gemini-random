"""1D derivative-free optimization: Golden-Section, Fibonacci, Brent Parabolic, Nelder-Mead 1D."""
from __future__ import annotations
import math
import time
from dataclasses import dataclass
from typing import Callable


@dataclass
class Opt1DResult:
    x_best: float
    f_best: float
    fevals: int
    wall_ms: float


def golden_section(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8) -> Opt1DResult:
    t0 = time.perf_counter()
    invphi = (math.sqrt(5.0) - 1.0) / 2.0
    invphi2 = (3.0 - math.sqrt(5.0)) / 2.0
    h = b - a
    c = a + invphi2 * h
    d = a + invphi * h
    fc, fd = f(c), f(d)
    fevals = 2
    while h > tol and fevals < 500:
        if fc < fd:
            b, d, fd = d, c, fc
            h = invphi * h
            c = a + invphi2 * h
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            h = invphi * h
            d = a + invphi * h
            fd = f(d)
        fevals += 1
    xb = 0.5 * (a + b)
    return Opt1DResult(xb, f(xb), fevals + 1, (time.perf_counter() - t0) * 1000.0)


def fibonacci_search(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8) -> Opt1DResult:
    t0 = time.perf_counter()
    fibs = [1, 1]
    target = (b - a) / tol
    while fibs[-1] < target:
        fibs.append(fibs[-1] + fibs[-2])
    n = len(fibs) - 1
    c = a + (fibs[n - 2] / fibs[n]) * (b - a)
    d = a + (fibs[n - 1] / fibs[n]) * (b - a)
    fc, fd = f(c), f(d)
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
    xb = 0.5 * (a + b)
    return Opt1DResult(xb, f(xb), fevals + 1, (time.perf_counter() - t0) * 1000.0)


def brent_minimize(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8, max_iter: int = 200) -> Opt1DResult:
    """Richard Brent (1973) parabolic interpolation + golden-section safeguard."""
    t0 = time.perf_counter()
    cg = 0.5 * (3.0 - math.sqrt(5.0))
    x = w = v = a + cg * (b - a)
    fx = fw = fv = f(x)
    fevals = 1
    d = e = 0.0
    for _ in range(max_iter):
        xm = 0.5 * (a + b)
        tol1 = tol * abs(x) + 1e-11
        tol2 = 2.0 * tol1
        if abs(x - xm) <= (tol2 - 0.5 * (b - a)):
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
                    d = tol1 if x < xm else -tol1
                use_golden = False
        if use_golden:
            e = (b - x) if x < xm else (a - x)
            d = cg * e
        u = x + (d if abs(d) >= tol1 else (tol1 if d > 0 else -tol1))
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
    return Opt1DResult(x, fx, fevals, (time.perf_counter() - t0) * 1000.0)


def nelder_mead_1d(f: Callable[[float], float], a: float, b: float, tol: float = 1e-8, max_iter: int = 300) -> Opt1DResult:
    t0 = time.perf_counter()
    x0 = a + 0.35 * (b - a)
    x1 = a + 0.65 * (b - a)
    f0, f1 = f(x0), f(x1)
    fevals = 2
    for _ in range(max_iter):
        if f1 < f0:
            x0, x1 = x1, x0
            f0, f1 = f1, f0
        if abs(x1 - x0) < tol:
            break
        xr = max(a, min(b, 2.0 * x0 - x1))
        fr = f(xr)
        fevals += 1
        if fr < f0:
            xe = max(a, min(b, x0 + 2.0 * (xr - x0)))
            fe = f(xe)
            fevals += 1
            if fe < fr:
                x1, f1 = xe, fe
            else:
                x1, f1 = xr, fr
        elif fr < f1:
            x1, f1 = xr, fr
        else:
            xc = 0.5 * (x0 + x1)
            fc = f(xc)
            fevals += 1
            x1, f1 = xc, fc
    return Opt1DResult(x0, f0, fevals, (time.perf_counter() - t0) * 1000.0)


def make_1d_problem(regime: str, seed: int = 0):
    import random
    rng = random.Random(seed)
    x_star = rng.uniform(-1.5, 1.5)
    a, b = -3.0, 3.0
    if regime == "Smooth_Quadratic":
        c = rng.uniform(0.5, 3.0)
        return (lambda x: c * (x - x_star) ** 2 + 1.0), a, b, x_star
    if regime == "Flat_Quartic_x4":
        return (lambda x: (x - x_star) ** 4 + 0.05 * (x - x_star) ** 2), a, b, x_star
    if regime == "Skewed_Exp":
        k = rng.uniform(1.2, 2.0)
        return (lambda x: math.exp(k * (x - x_star)) - k * (x - x_star)), a, b, x_star
    if regime == "Narrow_Valley_Cosh":
        return (lambda x: math.cosh(3.0 * (x - x_star)) + 0.5 * (x - x_star) ** 2), a, b, x_star
    raise ValueError(f"Unknown regime: {regime}")
