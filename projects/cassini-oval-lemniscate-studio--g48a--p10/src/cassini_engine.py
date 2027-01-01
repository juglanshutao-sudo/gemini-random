"""Analytical geometry engine for Cassini ovals (V2): dimensionless ratio scaling avoids OverflowError."""
from __future__ import annotations
import math
from typing import List, Tuple


def _check_pos(name: str, v: float):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name} must be a finite positive number")


def classify_cassini(a: float, b: float) -> str:
    _check_pos("a", a)
    _check_pos("b", b)
    ratio = b / a
    if math.isclose(ratio, 1.0, rel_tol=1e-9):
        return "lemniscate_of_bernoulli"
    if ratio < 1.0:
        return "two_disjoint_loops"
    if ratio < math.sqrt(2.0):
        return "peanut_nonconvex_oval"
    return "convex_oval"


def sample_cassini_polar(a: float, b: float, steps: int = 360) -> List[Tuple[float, float]]:
    _check_pos("a", a)
    _check_pos("b", b)
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 8:
        raise ValueError("steps must be an int >= 8")
    pts: List[Tuple[float, float]] = []
    q = b / a  # dimensionless ratio avoids a^2 / b^4 overflow for large a, b
    q4 = q ** 4
    for i in range(steps):
        th = 2.0 * math.pi * i / steps
        c2 = math.cos(2.0 * th)
        s2 = math.sin(2.0 * th)
        disc = q4 - s2 * s2
        if disc < 0.0:
            continue
        sq = math.sqrt(disc)
        for u2 in (c2 + sq, c2 - sq):
            if u2 >= 0.0:
                r = a * math.sqrt(u2)
                pts.append((r * math.cos(th), r * math.sin(th)))
    return pts


def lemniscate_area(a: float) -> float:
    _check_pos("a", a)
    return 2.0 * a * a
