"""2D exact visibility polygon via angular ray-casting against obstacle segments."""
from __future__ import annotations
import math
from typing import List, Optional, Tuple

Point = Tuple[float, float]
Segment = Tuple[Point, Point]


def ray_segment_intersect(ox: float, oy: float, dx: float, dy: float, seg: Segment) -> Optional[float]:
    (ax, ay), (bx, by) = seg
    sx, sy = bx - ax, by - ay
    denom = dx * sy - dy * sx
    if abs(denom) < 1e-12:
        return None
    qpx, qpy = ax - ox, ay - oy
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * dy - qpy * dx) / denom
    if t >= 0.0 and -1e-9 <= u <= 1.0 + 1e-9:
        return t
    return None


def compute_visibility_polygon(origin: Point, segments: List[Segment], eps: float = 1e-5) -> List[Point]:
    ox, oy = origin
    angles: List[float] = []
    for (ax, ay), (bx, by) in segments:
        for px, py in ((ax, ay), (bx, by)):
            base = math.atan2(py - oy, px - ox)
            angles.extend((base - eps, base, base + eps))
    hits: List[Tuple[float, Point]] = []
    for ang in angles:
        dx, dy = math.cos(ang), math.sin(ang)
        best_t = float("inf")
        for seg in segments:
            t = ray_segment_intersect(ox, oy, dx, dy, seg)
            if t is not None and t < best_t:
                best_t = t
        if math.isfinite(best_t):
            hits.append((ang, (ox + dx * best_t, oy + dy * best_t)))
    hits.sort(key=lambda h: h[0])
    return [pt for _, pt in hits]


def polygon_area(poly: List[Point]) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return abs(s) * 0.5
