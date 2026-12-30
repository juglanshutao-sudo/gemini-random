import math


def _check_xh(x, h):
    if isinstance(x, bool) or isinstance(h, bool):
        raise ValueError("x and h must be numeric, not bool")
    if not (math.isfinite(x) and math.isfinite(h) and h > 0.0):
        raise ValueError("x must be finite and h must be positive finite")


def forward_diff(f, x, h):
    """First-order forward difference O(h): 2 real evals (1 extra if f(x) cached)."""
    _check_xh(x, h)
    return float((f(x + h) - f(x)) / h)


def central_diff_2(f, x, h):
    """Second-order central difference O(h^2): 2 real evals."""
    _check_xh(x, h)
    return float((f(x + h) - f(x - h)) / (2.0 * h))


def central_diff_4(f, x, h):
    """Fourth-order central difference O(h^4): 4 real evals."""
    _check_xh(x, h)
    return float((-f(x + 2.0 * h) + 8.0 * f(x + h) - 8.0 * f(x - h) + f(x - 2.0 * h)) / (12.0 * h))


def complex_step_diff(f, x, h):
    """Complex-step derivative O(h^2) without subtractive cancellation.
    Requires f to be holomorphic (real-analytic) and complex-safe (no abs/max/min/.real).
    """
    _check_xh(x, h)
    val = f(complex(x, h))
    if not isinstance(val, complex):
        raise TypeError("complex_step_diff requires f(x + ih) to return a complex number (holomorphic function)")
    res = float(val.imag / h)
    if not math.isfinite(res):
        raise ValueError("complex_step_diff produced a non-finite derivative")
    return res
