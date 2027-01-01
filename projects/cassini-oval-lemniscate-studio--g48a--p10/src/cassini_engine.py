"""Analytical geometry engine for Cassini ovals and Bernoulli lemniscates."""
from __future__ import annotations
import math
from typing import List, Tuple


def _check_pos(name: str, v: float):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name} must be a finite positive number")


def classify_cassini(a: float, b: float) -> str:
    """Classify Cassini oval topology by ratio b/a."""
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
    """Return Cartesian (x, y) points on |P-F1|*|P-F2| = b^2 with foci at (+-a, 0)."""
    _check_pos("a", a)
    _check_pos("b", b)
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 8:
        raise ValueError("steps must be an int >= 8")
    pts: List[Tuple[float, float]] = []
    a2, b4 = a * a, b ** 4
    for i in range(steps):
        th = 2.0 * math.pi * i / steps
        c2 = math.cos(2.0 * th)
        disc = b4 - (a2 * math.sin(2.0 * th)) ** 2
        if disc < 0.0:
            continue
        sq = math.sqrt(disc)
        for r2 in (a2 * c2 + sq, a2 * c2 - sq):
            if r2 >= 0.0:
                r = math.sqrt(r2)
                pts.append((r * math.cos(th), r * math.sin(th)))
    return pts


def lemniscate_area(a: float) -> float:
    """Exact enclosed area of Bernoulli lemniscate (b = a): A = 2 * a^2."""
    _check_pos("a", a)
    return 2.0 * a * a
