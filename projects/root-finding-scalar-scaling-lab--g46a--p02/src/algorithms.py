"""Four 1D Root-Finding algorithms: Bisection, Secant, Newton-Raphson, Brent-Dekker."""

from __future__ import annotations

import math
from typing import Callable, Tuple

Fn = Callable[[float], float]


def root_bisection(f: Fn, a: float, b: float, tol: float = 1e-12, max_iter: int = 500) -> Tuple[float, int]:
    fa, fb = f(a), f(b)
    if fa == 0.0:
        return a, 0
    if fb == 0.0:
        return b, 0
    if fa * fb > 0.0:
        raise ValueError("Bisection requires f(a) and f(b) to have opposite signs")
    for it in range(1, max_iter + 1):
        mid = 0.5 * (a + b)
        fm = f(mid)
        if abs(fm) <= tol or 0.5 * abs(b - a) <= tol:
            return mid, it
        if fa * fm < 0.0:
            b, fb = mid, fm
        else:
            a, fa = mid, fm
    return 0.5 * (a + b), max_iter


def root_secant(f: Fn, x0: float, x1: float, tol: float = 1e-12, max_iter: int = 500) -> Tuple[float, int]:
    f0, f1 = f(x0), f(x1)
    for it in range(1, max_iter + 1):
        if abs(f1) <= tol:
            return x1, it
        denom = f1 - f0
        if abs(denom) < 1e-300:
            return x1, it
        x2 = x1 - f1 * (x1 - x0) / denom
        if abs(x2 - x1) <= tol:
            return x2, it
        x0, f0, x1, f1 = x1, f1, x2, f(x2)
    return x1, max_iter


def root_newton(f: Fn, df: Fn, x0: float, tol: float = 1e-12, max_iter: int = 500) -> Tuple[float, int]:
    x = x0
    for it in range(1, max_iter + 1):
        fx = f(x)
        if abs(fx) <= tol:
            return x, it
        dfx = df(x)
        if abs(dfx) < 1e-300:
            raise ValueError("Zero derivative encountered in Newton-Raphson")
        step = fx / dfx
        x -= step
        if abs(step) <= tol:
            return x, it
    return x, max_iter


def root_brent(f: Fn, a: float, b: float, tol: float = 1e-12, max_iter: int = 500) -> Tuple[float, int]:
    """Brent-Dekker hybrid (inverse quadratic interpolation + secant + bisection)."""
    fa, fb = f(a), f(b)
    if fa == 0.0:
        return a, 0
    if fb == 0.0:
        return b, 0
    if fa * fb > 0.0:
        raise ValueError("Brent requires a sign-changing bracket [a, b]")
    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa
    c, fc = a, fa
    d = b - a
    mflag = True
    for it in range(1, max_iter + 1):
        if abs(fb) <= tol or abs(b - a) <= tol:
            return b, it
        if fa != fc and fb != fc:
            s = (
                a * fb * fc / ((fa - fb) * (fa - fc))
                + b * fa * fc / ((fb - fa) * (fb - fc))
                + c * fa * fb / ((fc - fa) * (fc - fb))
            )
        else:
            s = b - fb * (b - a) / (fb - fa)
        cond1 = not ((3.0 * a + b) / 4.0 <= s <= b or b <= s <= (3.0 * a + b) / 4.0)
        cond2 = mflag and abs(s - b) >= 0.5 * abs(b - c)
        cond3 = (not mflag) and abs(s - b) >= 0.5 * abs(c - d)
        cond4 = mflag and abs(b - c) < tol
        cond5 = (not mflag) and abs(c - d) < tol
        if cond1 or cond2 or cond3 or cond4 or cond5:
            s = 0.5 * (a + b)
            mflag = True
        else:
            mflag = False
        fs = f(s)
        d, c, fc = c, b, fb
        if fa * fs < 0.0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa
    return b, max_iter
