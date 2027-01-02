"""Superellipse (Lame curve) exact Gamma-function area, parametric sampling, and curvature extrema."""
from __future__ import annotations

import math


def _check_pos_finite(v: float, name: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise TypeError(f"{name} must be numeric")
    fv = float(v)
    if not math.isfinite(fv) or fv <= 0.0:
        raise ValueError(f"{name} must be finite and > 0")
    return fv


def exact_area(a: float, b: float, n: float) -> float:
    """Exact area of |x/a|^n + |y/b|^n = 1 via Euler's Gamma function."""
    a = _check_pos_finite(a, "a")
    b = _check_pos_finite(b, "b")
    n = _check_pos_finite(n, "n")
    return 4.0 * a * b * math.exp(2.0 * math.lgamma(1.0 + 1.0 / n) - math.lgamma(1.0 + 2.0 / n))


def sample_curve(a: float, b: float, n: float, num_points: int = 360) -> list[tuple[float, float]]:
    """Sample closed superellipse parametrically with sign-preserving fractional powers."""
    a = _check_pos_finite(a, "a")
    b = _check_pos_finite(b, "b")
    n = _check_pos_finite(n, "n")
    if isinstance(num_points, bool) or not isinstance(num_points, int) or num_points < 8:
        raise ValueError("num_points must be an int >= 8")
    exp = 2.0 / n
    pts: list[tuple[float, float]] = []
    for k in range(num_points):
        t = 2.0 * math.pi * k / num_points
        ct, st = math.cos(t), math.sin(t)
        x = a * math.copysign(abs(ct) ** exp, ct)
        y = b * math.copysign(abs(st) ** exp, st)
        pts.append((x, y))
    return pts


def shoelace_area(pts: list[tuple[float, float]]) -> float:
    """Compute polygon area via the shoelace formula for numerical verification."""
    if len(pts) < 3:
        return 0.0
    acc = 0.0
    m = len(pts)
    for i in range(m):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % m]
        acc += x1 * y2 - x2 * y1
    return 0.5 * abs(acc)


def perimeter_approx(a: float, b: float, n: float, num_points: int = 720) -> float:
    """Arc-length approximation via dense parametric polyline."""
    pts = sample_curve(a, b, n, num_points=num_points)
    total = 0.0
    m = len(pts)
    for i in range(m):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % m]
        total += math.hypot(x2 - x1, y2 - y1)
    return total


def curvature_at_diagonal(a: float, b: float, n: float) -> float:
    """Exact signed curvature magnitude at the symmetric diagonal point (t = pi/4) for general semi-axes a, b > 0."""
    a = _check_pos_finite(a, "a")
    b = _check_pos_finite(b, "b")
    n = _check_pos_finite(n, "n")
    # For |x/a|^n + |y/b|^n = 1 at x = a*2^(-1/n), y = b*2^(-1/n):
    # Implicit curvature: kappa = (n-1) * a*b * 2^(1/n) / (a^2 + b^2)^(3/2) * sqrt(2)
    # Derived cleanly via F(x,y) = (x/a)^n + (y/b)^n - 1
    x = a * (0.5 ** (1.0 / n))
    y = b * (0.5 ** (1.0 / n))
    fx = (n / a) * ((x / a) ** (n - 1.0))
    fy = (n / b) * ((y / b) ** (n - 1.0))
    fxx = (n * (n - 1.0) / (a * a)) * ((x / a) ** (n - 2.0))
    fyy = (n * (n - 1.0) / (b * b)) * ((y / b) ** (n - 2.0))
    num = abs(fxx * fy * fy + fyy * fx * fx)
    den = (fx * fx + fy * fy) ** 1.5
    return num / den if den > 0 else 0.0
