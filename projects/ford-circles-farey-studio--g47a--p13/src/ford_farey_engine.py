"""Ford Circles & Farey Sequence / Mediant number-theory engine (P13)."""
from __future__ import annotations

import math
from typing import Dict, List, Tuple


def farey_sequence(order: int) -> List[Tuple[int, int]]:
    """Generate Farey sequence F_n in ascending order using exact integer recurrences."""
    if order < 1:
        raise ValueError("order must be >= 1")
    a, b, c, d = 0, 1, 1, order
    seq: List[Tuple[int, int]] = [(a, b)]
    while c <= order:
        k = (order + b) // d
        a, b, c, d = c, d, k * c - a, k * d - b
        seq.append((a, b))
    return seq


def ford_circles(order: int) -> List[Dict[str, float]]:
    """Compute Ford circles C(p/q) centered at (p/q, 1/(2*q^2)) with radius 1/(2*q^2)."""
    circles = []
    for p, q in farey_sequence(order):
        r = 1.0 / (2.0 * q * q)
        circles.append({"p": p, "q": q, "cx": p / q, "cy": r, "r": r})
    return circles


def verify_farey_tangency(p1: int, q1: int, p2: int, q2: int) -> bool:
    """Two Ford circles C(p1/q1) and C(p2/q2) are externally tangent iff |p1*q2 - p2*q1| == 1."""
    return abs(p1 * q2 - p2 * q1) == 1
