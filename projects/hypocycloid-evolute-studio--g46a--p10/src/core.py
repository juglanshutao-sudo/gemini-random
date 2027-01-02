"""Hypocycloid (Deltoid, Astroid, general rational R/r) geometry, exact arc length, area, and evolute."""

from __future__ import annotations

import math
from typing import List, Tuple


def _check_pos_int(name: str, val: int) -> None:
    if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
        raise ValueError(f"{name} must be a positive integer")


def hypocycloid_properties(p: int, q: int, radius: float = 1.0) -> dict[str, float | int]:
    """Rational hypocycloid with R = radius and r = radius * q / p (requires p > q >= 1)."""
    _check_pos_int("p", p)
    _check_pos_int("q", q)
    if p <= q:
        raise ValueError("Hypocycloid requires p > q (outer radius R > rolling radius r)")
    if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be positive and finite")
    g = math.gcd(p, q)
    pr, qr = p // g, q // g
    k = pr / qr
    r_small = radius / k
    period = 2.0 * math.pi * qr
    # Exact arc length over one full closed trace: 8 * r_small * (pr - qr)
    arc_length_exact = 8.0 * r_small * (pr - qr)
    # Exact signed area enclosed by simple hypocycloid (when qr == 1): pi * (R - r) * (R - 2r)
    area_simple = math.pi * (radius - r_small) * (radius - 2.0 * r_small) if qr == 1 else float("nan")
    return {
        "p_reduced": pr,
        "q_reduced": qr,
        "cusps": pr,
        "period": period,
        "arc_length_exact": arc_length_exact,
        "area_simple": area_simple,
    }


def sample_hypocycloid(p: int, q: int, radius: float = 1.0, steps: int = 1600) -> List[Tuple[float, float]]:
    _check_pos_int("steps", steps)
    if steps < 16:
        raise ValueError("steps must be >= 16")
    props = hypocycloid_properties(p, q, radius)
    pr, qr = int(props["p_reduced"]), int(props["q_reduced"])
    k = pr / qr
    r = radius / k
    period = float(props["period"])
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        t = period * i / steps
        x = (radius - r) * math.cos(t) + r * math.cos((k - 1.0) * t)
        y = (radius - r) * math.sin(t) - r * math.sin((k - 1.0) * t)
        pts.append((x, y))
    return pts


def numerical_arc_length(p: int, q: int, radius: float = 1.0, steps: int = 6000) -> float:
    pts = sample_hypocycloid(p, q, radius, steps)
    return sum(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts)))
