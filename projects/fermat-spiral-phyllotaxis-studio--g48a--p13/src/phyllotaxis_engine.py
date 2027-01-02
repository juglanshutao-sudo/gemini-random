"""Vogel Fermat-spiral phyllotaxis model & nearest-neighbor packing uniformity analyzer."""
from __future__ import annotations
import math
from typing import List, Tuple

GOLDEN_ANGLE_DEG = 360.0 * (1.0 - 1.0 / ((1.0 + math.sqrt(5.0)) / 2.0))


def vogel_points(count: int, angle_deg: float = GOLDEN_ANGLE_DEG, scale: float = 1.0) -> List[Tuple[float, float]]:
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be int >= 1")
    if isinstance(angle_deg, bool) or not isinstance(angle_deg, (int, float)) or not math.isfinite(angle_deg):
        raise ValueError("angle_deg must be finite number")
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite positive number")
    rad = math.radians(angle_deg)
    return [(scale * math.sqrt(i) * math.cos(i * rad), scale * math.sqrt(i) * math.sin(i * rad)) for i in range(count)]


def min_nearest_neighbor_dist(pts: List[Tuple[float, float]]) -> float:
    """Minimum pairwise nearest-neighbor distance (packing efficiency metric)."""
    if len(pts) < 2:
        return 0.0
    best = float("inf")
    n = len(pts)
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i + 1, n):
            d = math.hypot(xi - pts[j][0], yi - pts[j][1])
            if d < best:
                best = d
    return best
