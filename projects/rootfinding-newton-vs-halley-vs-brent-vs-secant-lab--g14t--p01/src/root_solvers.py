"""From-scratch 1D nonlinear root-finding solvers with exact evaluation accounting."""

from dataclasses import dataclass
import math
from typing import Callable, List, Optional, Tuple


@dataclass
class RootResult:
    root: float
    converged: bool
    iterations: int
    f_evals: int
    df_evals: int
    d2f_evals: int
    residual: float
    history: List[float]

    @property
    def total_evals(self) -> int:
        return self.f_evals + self.df_evals + self.d2f_evals


def bisection(
    f: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> RootResult:
    fa, fb = f(a), f(b)
    fev = 2
    if fa == 0.0:
        return RootResult(a, True, 0, fev, 0, 0, 0.0, [a])
    if fb == 0.0:
        return RootResult(b, True, 0, fev, 0, 0, 0.0, [b])
    if fa * fb > 0:
        return RootResult(0.5 * (a + b), False, 0, fev, 0, 0, abs(fa), [0.5 * (a + b)])

    hist = []
    m = 0.5 * (a + b)
    fm = fa
    for it in range(1, max_iter + 1):
        m = a + 0.5 * (b - a)
        fm = f(m)
        fev += 1
        hist.append(m)
        if abs(fm) <= tol or 0.5 * abs(b - a) <= tol:
            return RootResult(m, True, it, fev, 0, 0, abs(fm), hist)
        if fa * fm < 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
    return RootResult(m, False, max_iter, fev, 0, 0, abs(fm), hist)


def secant(
    f: Callable[[float], float],
    x0: float,
    x1: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> RootResult:
    f0, f1 = f(x0), f(x1)
    fev = 2
    hist = [x0, x1]
    for it in range(1, max_iter + 1):
        if abs(f1) <= tol:
            return RootResult(x1, True, it - 1, fev, 0, 0, abs(f1), hist)
        denom = f1 - f0
        if abs(denom) < 1e-300:
            return RootResult(x1, False, it, fev, 0, 0, abs(f1), hist)
        x2 = x1 - f1 * (x1 - x0) / denom
        if not math.isfinite(x2) or abs(x2) > 1e12:
            return RootResult(x1, False, it, fev, 0, 0, abs(f1), hist)
        f2 = f(x2)
        fev += 1
        hist.append(x2)
        if abs(f2) <= tol or abs(x2 - x1) <= tol:
            return RootResult(x2, True, it, fev, 0, 0, abs(f2), hist)
        x0, f0, x1, f1 = x1, f1, x2, f2
    return RootResult(x1, False, max_iter, fev, 0, 0, abs(f1), hist)


def brent(
    f: Callable[[float], float],
    a: float,
    b: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> RootResult:
    """Dekker-Brent method combining inverse quadratic interpolation, secant, and bisection."""
    fa, fb = f(a), f(b)
    fev = 2
    if fa == 0.0:
        return RootResult(a, True, 0, fev, 0, 0, 0.0, [a])
    if fb == 0.0:
        return RootResult(b, True, 0, fev, 0, 0, 0.0, [b])
    if fa * fb > 0:
        return RootResult(0.5 * (a + b), False, 0, fev, 0, 0, abs(fb), [0.5 * (a + b)])

    if abs(fa) < abs(fb):
        a, b = b, a
        fa, fb = fb, fa

    c, fc = a, fa
    d = b - a
    mflag = True
    hist = [b]

    for it in range(1, max_iter + 1):
        if abs(fb) <= tol or abs(b - a) <= tol:
            return RootResult(b, True, it - 1, fev, 0, 0, abs(fb), hist)

        if fa != fc and fb != fc:
            # Inverse quadratic interpolation
            s = (
                a * fb * fc / ((fa - fb) * (fa - fc))
                + b * fa * fc / ((fb - fa) * (fb - fc))
                + c * fa * fb / ((fc - fa) * (fc - fb))
            )
        else:
            # Secant step
            s = b - fb * (b - a) / (fb - fa)

        lo, hi = (0.25 * (3.0 * a + b), b) if (0.25 * (3.0 * a + b)) < b else (b, 0.25 * (3.0 * a + b))
        cond1 = not (lo < s < hi)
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
        fev += 1
        hist.append(s)
        d = c
        c, fc = b, fb
        if fa * fs < 0:
            b, fb = s, fs
        else:
            a, fa = s, fs
        if abs(fa) < abs(fb):
            a, b = b, a
            fa, fb = fb, fa

        if abs(fb) <= tol or abs(b - a) <= tol:
            return RootResult(b, True, it, fev, 0, 0, abs(fb), hist)

    return RootResult(b, False, max_iter, fev, 0, 0, abs(fb), hist)


def newton(
    f: Callable[[float], float],
    df: Callable[[float], float],
    x0: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> RootResult:
    x = x0
    fev = dfev = 0
    hist = [x]
    fx = f(x)
    fev += 1
    for it in range(1, max_iter + 1):
        if abs(fx) <= tol:
            return RootResult(x, True, it - 1, fev, dfev, 0, abs(fx), hist)
        dfx = df(x)
        dfev += 1
        if abs(dfx) < 1e-300:
            return RootResult(x, False, it, fev, dfev, 0, abs(fx), hist)
        step = fx / dfx
        x_next = x - step
        if not math.isfinite(x_next) or abs(x_next) > 1e12:
            return RootResult(x, False, it, fev, dfev, 0, abs(fx), hist)
        x = x_next
        fx = f(x)
        fev += 1
        hist.append(x)
        if abs(fx) <= tol or abs(step) <= tol:
            return RootResult(x, True, it, fev, dfev, 0, abs(fx), hist)
    return RootResult(x, False, max_iter, fev, dfev, 0, abs(fx), hist)


def halley(
    f: Callable[[float], float],
    df: Callable[[float], float],
    d2f: Callable[[float], float],
    x0: float,
    tol: float = 1e-12,
    max_iter: int = 200,
) -> RootResult:
    x = x0
    fev = dfev = d2fev = 0
    hist = [x]
    fx = f(x)
    fev += 1
    for it in range(1, max_iter + 1):
        if abs(fx) <= tol:
            return RootResult(x, True, it - 1, fev, dfev, d2fev, abs(fx), hist)
        dfx = df(x)
        d2fx = d2f(x)
        dfev += 1
        d2fev += 1
        denom = 2.0 * dfx * dfx - fx * d2fx
        if abs(denom) < 1e-300:
            return RootResult(x, False, it, fev, dfev, d2fev, abs(fx), hist)
        step = (2.0 * fx * dfx) / denom
        x_next = x - step
        if not math.isfinite(x_next) or abs(x_next) > 1e12:
            return RootResult(x, False, it, fev, dfev, d2fev, abs(fx), hist)
        x = x_next
        fx = f(x)
        fev += 1
        hist.append(x)
        if abs(fx) <= tol or abs(step) <= tol:
            return RootResult(x, True, it, fev, dfev, d2fev, abs(fx), hist)
    return RootResult(x, False, max_iter, fev, dfev, d2fev, abs(fx), hist)


def estimate_convergence_order(history: List[float], exact_root: float) -> Optional[float]:
    """Estimate empirical order p = log(|e_{k+1}|/|e_k|) / log(|e_k|/|e_{k-1}|)."""
    errs = [abs(x - exact_root) for x in history if abs(x - exact_root) > 1e-15]
    if len(errs) < 4:
        return None
    orders = []
    for k in range(1, len(errs) - 1):
        r1 = errs[k + 1] / errs[k]
        r0 = errs[k] / errs[k - 1]
        if r1 > 0 and r0 > 0 and abs(math.log(r0)) > 1e-6:
            p = math.log(r1) / math.log(r0)
            if 0.2 < p < 5.0:
                orders.append(p)
    if not orders:
        return None
    orders.sort()
    return orders[len(orders) // 2]
