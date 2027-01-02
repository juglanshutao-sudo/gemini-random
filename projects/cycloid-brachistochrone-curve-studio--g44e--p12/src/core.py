"""Cycloid Brachistochrone solver (Bisection) & descent time comparison across curve families."""
from __future__ import annotations

import math

G_DEFAULT = 9.80665


def _check_pos_finite(v: float, name: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise TypeError(f"{name} must be numeric")
    fv = float(v)
    if not math.isfinite(fv) or fv <= 0.0:
        raise ValueError(f"{name} must be finite and > 0")
    return fv


def solve_cycloid_params(dx: float, dy: float, tol: float = 1e-12) -> tuple[float, float]:
    """Solve inverted cycloid x=R(t-sin t), y=R(1-cos t) passing through (0,0) and (dx, dy) downward."""
    dx = _check_pos_finite(dx, "dx")
    dy = _check_pos_finite(dy, "dy")
    ratio = dx / dy
    # Solve f(t) = (t - sin t) / (1 - cos t) - ratio = 0 for t in (0, 2*pi)
    lo, hi = 1e-7, 2.0 * math.pi - 1e-7
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        val = (mid - math.sin(mid)) / (1.0 - math.cos(mid)) - ratio
        if abs(val) < tol:
            lo = hi = mid
            break
        if val < 0.0:
            lo = mid
        else:
            hi = mid
    theta_end = 0.5 * (lo + hi)
    radius = dy / (1.0 - math.cos(theta_end))
    return radius, theta_end


def brachistochrone_time(dx: float, dy: float, g: float = G_DEFAULT) -> float:
    """Exact minimum descent time along the cycloid brachistochrone."""
    g = _check_pos_finite(g, "g")
    radius, theta_end = solve_cycloid_params(dx, dy)
    return theta_end * math.sqrt(radius / g)


def straight_line_time(dx: float, dy: float, g: float = G_DEFAULT) -> float:
    """Exact frictionless descent time along a straight ramp from (0,0) to (dx, dy)."""
    dx = _check_pos_finite(dx, "dx")
    dy = _check_pos_finite(dy, "dy")
    g = _check_pos_finite(g, "g")
    length = math.hypot(dx, dy)
    return math.sqrt(2.0 * length * length / (g * dy))


def numerical_curve_time(points: list[tuple[float, float]], g: float = G_DEFAULT) -> float:
    """Compute frictionless descent time along a piecewise-linear curve starting at (0, 0) with y > 0 downward."""
    g = _check_pos_finite(g, "g")
    if len(points) < 2:
        raise ValueError("points must contain at least 2 vertices")
    if abs(points[0][1]) > 1e-12:
        raise ValueError("curve must start at rest height y=0")
    total_t = 0.0
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        if y0 < -1e-12 or y1 < -1e-12:
            raise ValueError("curve cannot rise above start height y=0")
        ds = math.hypot(x1 - x0, y1 - y0)
        v0 = math.sqrt(max(0.0, 2.0 * g * y0))
        v1 = math.sqrt(max(0.0, 2.0 * g * y1))
        denom = v0 + v1
        if denom == 0.0:
            raise ValueError("zero velocity segment")
        total_t += 2.0 * ds / denom
    return total_t


def compare_curves(dx: float, dy: float, g: float = G_DEFAULT, steps: int = 400) -> dict[str, float]:
    """Compare exact cycloid, straight line, and quadratic parabola descent times."""
    t_cyc = brachistochrone_time(dx, dy, g)
    t_line = straight_line_time(dx, dy, g)
    # Convex downward parabola y(x) = dy * (2*(x/dx) - (x/dx)^2)
    para_pts = [(dx * i / steps, dy * (2.0 * (i / steps) - (i / steps) ** 2)) for i in range(steps + 1)]
    t_para = numerical_curve_time(para_pts, g)
    return {
        "cycloid_s": t_cyc,
        "parabola_s": t_para,
        "straight_line_s": t_line,
    }
