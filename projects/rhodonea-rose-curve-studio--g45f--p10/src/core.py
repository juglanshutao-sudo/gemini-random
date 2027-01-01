"""Rhodonea Rose Curve r = a * cos((p/q) * theta) exact symmetry, closure period, and arc length."""

from __future__ import annotations

import math
from typing import List, Tuple


def _check_int(name: str, val: int) -> None:
    if isinstance(val, bool) or not isinstance(val, int):
        raise TypeError(f"{name} must be an integer, not {type(val).__name__}")


def rose_properties(p: int, q: int, a: float = 1.0) -> dict[str, float | int]:
    _check_int("p", p)
    _check_int("q", q)
    if p <= 0 or q <= 0:
        raise ValueError("p and q must be positive integers")
    if isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isfinite(a) or a <= 0:
        raise ValueError("amplitude a must be positive and finite")
    g = math.gcd(p, q)
    pr, qr = p // g, q // g
    both_odd = (pr % 2 == 1) and (qr % 2 == 1)
    period = qr * math.pi if both_odd else 2.0 * qr * math.pi
    petals = pr if both_odd else 2 * pr
    area_exact = 0.25 * a * a * period
    return {
        "p_reduced": pr,
        "q_reduced": qr,
        "petals": petals,
        "period": period,
        "area_exact": area_exact,
    }


def sample_rose(p: int, q: int, a: float = 1.0, steps: int = 1200) -> List[Tuple[float, float]]:
    _check_int("steps", steps)
    if steps < 16:
        raise ValueError("steps must be >= 16")
    props = rose_properties(p, q, a)
    k = props["p_reduced"] / props["q_reduced"]
    period = float(props["period"])
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        th = period * i / steps
        r = a * math.cos(k * th)
        pts.append((r * math.cos(th), r * math.sin(th)))
    return pts


def numerical_arc_length(p: int, q: int, a: float = 1.0, steps: int = 4000) -> float:
    pts = sample_rose(p, q, a, steps)
    total = 0.0
    for i in range(1, len(pts)):
        total += math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
    return total
