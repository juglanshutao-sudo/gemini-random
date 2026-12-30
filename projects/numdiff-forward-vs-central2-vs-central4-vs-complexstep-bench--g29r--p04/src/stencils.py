import math

def _check_h(x, h):
    if not (math.isfinite(x) and math.isfinite(h) and h > 0):
        raise ValueError("x must be finite and h must be positive finite")

def forward_diff(f, x, h):
    _check_h(x, h)
    return (f(x + h) - f(x)) / h

def central_diff_2(f, x, h):
    _check_h(x, h)
    return (f(x + h) - f(x - h)) / (2.0 * h)

def central_diff_4(f, x, h):
    _check_h(x, h)
    return (-f(x + 2.0 * h) + 8.0 * f(x + h) - 8.0 * f(x - h) + f(x - 2.0 * h)) / (12.0 * h)

def complex_step_diff(f, x, h):
    _check_h(x, h)
    val = f(complex(x, h))
    return val.imag / h
