"""Ford Circles & Farey Sequence / Mediant number-theory engine (P13 V2)."""
from __future__ import annotations

from typing import Dict, List, Tuple


def farey_sequence(order: int) -> List[Tuple[int, int]]:
    if isinstance(order, bool) or not isinstance(order, int) or order < 1:
        raise ValueError("order must be an integer >= 1")
    a, b, c, d = 0, 1, 1, order
    seq: List[Tuple[int, int]] = [(a, b)]
    while c <= order:
        k = (order + b) // d
        a, b, c, d = c, d, k * c - a, k * d - b
        seq.append((a, b))
    return seq


def ford_circles(order: int) -> List[Dict[str, float]]:
    circles = []
    for p, q in farey_sequence(order):
        r = 1.0 / (2.0 * q * q)
        circles.append({"p": p, "q": q, "cx": p / q, "cy": r, "r": r})
    return circles


def verify_farey_tangency(p1: int, q1: int, p2: int, q2: int) -> bool:
    for v in (p1, q1, p2, q2):
        if isinstance(v, bool) or not isinstance(v, int):
            raise TypeError("Fraction components must be integers")
    if q1 <= 0 or q2 <= 0:
        raise ValueError("Denominators q1 and q2 must be positive")
    return abs(p1 * q2 - p2 * q1) == 1
