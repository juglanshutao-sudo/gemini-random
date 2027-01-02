"""Four Scalar Root-Finding algorithms: Bisection, Secant, Newton-Raphson, Brent-Dekker.

All solvers validate finite inputs/outputs, avoid multiplication-underflow sign checks,
and support strict domain tolerance (xtol) independently of residual tolerance (ftol).
"""

from __future__ import annotations

import math
from typing import Callable

Fn = Callable[[float], float]


def _check_params(tol: float, max_iter: int) -> None:
    if not math.isfinite(tol) or tol <= 0.0:
        raise ValueError("tol must be a positive finite float")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < 1:
        raise ValueError("max_iter must be a positive integer")


def _same_sign(u: float, v: float) -> bool:
    return (u > 0.0 and v > 0.0) or (u < 0.0 and v < 0.0)


def root_bisection(f: Fn, a: float, b: float, tol: float = 1e-12, max_iter: int = 200, ftol: float = 0.0) -> tuple[float, int]:
    _check_params(tol, max_iter)
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ValueError("Bracket endpoints must be finite")
    fa, fb = f(a), f(b)
    if not (math.isfinite(fa) and math.isfinite(fb)):
        raise ValueError("Function returned non-finite value at bracket endpoints")
    if fa == 0.0 or (ftol > 0.0 and abs(fa) <= ftol):
        return a, 0
    if fb == 0.0 or (ftol > 0.0 and abs(fb) <= ftol):
        return b, 0
    if _same_sign(fa, fb):
        raise ValueError("Bracket endpoints must have opposite signs")
    for it in range(1, max_iter + 1):
        mid = a + 0.5 * (b - a)
        fm = f(mid)
        if not math.isfinite(fm):
            raise ValueError("Function returned non-finite value")
        if fm == 0.0 or (ftol > 0.0 and abs(fm) <= ftol) or 0.5 * abs(b - a) <= tol:
            return mid, it
        if _same_sign(fa, fm):
            a, fa = mid, fm
        else:
            b, fb = mid, fm
    return a + 0.5 * (b - a), max_iter


def root_secant(f: Fn, x0: float, x1: float, tol: float = 1e-12, max_iter: int = 200, ftol: float = 0.0) -> tuple[float, int]:
    _check_params(tol, max_iter)
    if not (math.isfinite(x0) and math.isfinite(x1)):
        raise ValueError("Starting points must be finite")
    f0, f1 = f(x0), f(x1)
    if not (math.isfinite(f0) and math.isfinite(f1)):
        raise ValueError("Function returned non-finite value")
    if f0 == 0.0 or (ftol > 0.0 and abs(f0) <= ftol):
        return x0, 0
    if f1 == 0.0 or (ftol > 0.0 and abs(f1) <= ftol):
        return x1, 0
    for it in range(1, max_iter + 1):
        denom = f1 - f0
        if abs(denom) < 1e-300:
            raise ValueError("Zero slope encountered in Secant method")
        x2 = x1 - f1 * (x1 - x0) / denom
        if not math.isfinite(x2):
            raise ValueError("Secant iterate became non-finite")
        f2 = f(x2)
        if not math.isfinite(f2):
            raise ValueError("Function returned non-finite value")
        if f2 == 0.0 or (ftol > 0.0 and abs(f2) <= ftol) or abs(x2 - x1) <= tol:
            return x2, it
        x0, f0, x1, f1 = x1, f1, x2, f2
    return x1, max_iter


def root_newton(f: Fn, df: Fn, x0: float, tol: float = 1e-12, max_iter: int = 200, ftol: float = 0.0) -> tuple[float, int]:
    _check_params(tol, max_iter)
    if not math.isfinite(x0):
        raise ValueError("Starting point must be finite")
    x = x0
    for it in range(1, max_iter + 1):
        fx = f(x)
        if not math.isfinite(fx):
            raise ValueError("Function returned non-finite value")
        if fx == 0.0 or (ftol > 0.0 and abs(fx) <= ftol):
            return x, it - 1
        dfx = df(x)
        if not math.isfinite(dfx) or abs(dfx) < 1e-300:
            raise ValueError("Derivative near zero or non-finite in Newton-Raphson")
        step = fx / dfx
        x_next = x - step
        if not math.isfinite(x_next):
            raise ValueError("Newton iterate became non-finite")
        if abs(step) <= tol:
            return x_next, it
        x = x_next
    return x, max_iter


def root_brent(f: Fn, a: float, b: float, tol: float = 1e-12, max_iter: int = 200, ftol: float = 0.0) -> tuple[float, int]:
    """Brent-Dekker hybrid (inverse quadratic interpolation + secant + bisection safeguard)."""
    _check_params(tol, max_iter)
    if not (math.isfinite(a) and math.isfinite(b)):
        raise ValueError("Bracket endpoints must be finite")
    fa, fb = f(a), f(b)
    if not (math.isfinite(fa) and math.isfinite(fb)):
        raise ValueError("Function returned non-finite value at bracket endpoints")
    if fa == 0.0 or (ftol > 0.0 and abs(fa) <= ftol):
        return a, 0
    if fb == 0.0 or (ftol > 0.0 and abs(fb) <= ftol):
        return b, 0
    if _same_sign(fa, fb):
        raise ValueError("Bracket endpoints must have opposite signs")
    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    d = b - a
    mflag = True
    for it in range(1, max_iter + 1):
        if fb == 0.0 or (ftol > 0.0 and abs(fb) <= ftol) or abs(b - a) <= tol:
            return b, it - 1
        if fa != fc and fb != fc:
            s = (
                a * fb * fc / ((fa - fb) * (fa - fc))
                + b * fa * fc / ((fb - fa) * (fb - fc))
                + c * fa * fb / ((fc - fa) * (fc - fb))
            )
        else:
            s = b - fb * (b - a) / (fb - fa)
        cond1 = not ((3.0 * a + b) / 4.0 < s < b or b < s < (3.0 * a + b) / 4.0)
        cond2 = mflag and abs(s - b) >= 0.5 * abs(b - c)
        cond3 = (not mflag) and abs(s - b) >= 0.5 * abs(c - d)
        cond4 = mflag and abs(b - c) < tol
        cond5 = (not mflag) and abs(c - d) < tol
        if cond1 or cond2 or cond3 or cond4 or cond5:
            s = a + 0.5 * (b - a)
            mflag = True
        else:
            mflag = False
        fs = f(s)
        if not math.isfinite(fs):
            raise ValueError("Function returned non-finite value")
        d = c
        c, fc = b, fb
        if not _same_sign(fa, fs):
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa
    return b, max_iter
