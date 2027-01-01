"""Four Point-in-Polygon algorithms: Ray Casting, Winding Number, BBox+Ray, Convex O(log V)."""

from __future__ import annotations

import math
from typing import Sequence, Tuple

Point = Tuple[float, float]


def polygon_bbox(poly: Sequence[Point]) -> Tuple[float, float, float, float]:
    if len(poly) < 3:
        raise ValueError("Polygon must have at least 3 vertices")
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def _point_on_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float, eps: float = 1e-12) -> bool:
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    if abs(cross) > eps * (abs(bx - ax) + abs(by - ay) + 1.0):
        return False
    return min(ax, bx) - eps <= px <= max(ax, bx) + eps and min(ay, by) - eps <= py <= max(ay, by) + eps


def pip_ray_casting(pt: Point, poly: Sequence[Point]) -> bool:
    """Even-odd ray casting along +x; boundary points count as inside."""
    n = len(poly)
    if n < 3:
        raise ValueError("Polygon must have at least 3 vertices")
    px, py = pt
    inside = False
    ax, ay = poly[-1]
    for bx, by in poly:
        if _point_on_segment(px, py, ax, ay, bx, by):
            return True
        if (ay > py) != (by > py):
            x_int = ax + (py - ay) * (bx - ax) / (by - ay)
            if px < x_int:
                inside = not inside
        ax, ay = bx, by
    return inside


def pip_winding_number(pt: Point, poly: Sequence[Point]) -> bool:
    """Dan Sunday's winding-number algorithm; boundary points count as inside."""
    n = len(poly)
    if n < 3:
        raise ValueError("Polygon must have at least 3 vertices")
    px, py = pt
    wn = 0
    ax, ay = poly[-1]
    for bx, by in poly:
        if _point_on_segment(px, py, ax, ay, bx, by):
            return True
        if ay <= py:
            if by > py:
                if (bx - ax) * (py - ay) - (px - ax) * (by - ay) > 0.0:
                    wn += 1
        else:
            if by <= py:
                if (bx - ax) * (py - ay) - (px - ax) * (by - ay) < 0.0:
                    wn -= 1
        ax, ay = bx, by
    return wn != 0


def pip_bbox_ray(pt: Point, poly: Sequence[Point], bbox: Tuple[float, float, float, float] | None = None) -> bool:
    """Axis-aligned bounding-box fast rejection followed by ray casting."""
    if bbox is None:
        bbox = polygon_bbox(poly)
    px, py = pt
    if px < bbox[0] - 1e-12 or px > bbox[2] + 1e-12 or py < bbox[1] - 1e-12 or py > bbox[3] + 1e-12:
        return False
    return pip_ray_casting(pt, poly)


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def pip_convex_binary(pt: Point, poly: Sequence[Point]) -> bool:
    """O(log V) sector binary search for strictly CCW convex polygons."""
    n = len(poly)
    if n < 3:
        raise ValueError("Polygon must have at least 3 vertices")
    p0 = poly[0]
    if _cross(p0, poly[1], pt) < -1e-12 or _cross(p0, poly[-1], pt) > 1e-12:
        return False
    lo, hi = 1, n - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if _cross(p0, poly[mid], pt) >= 0.0:
            lo = mid
        else:
            hi = mid
    return _cross(poly[lo], poly[lo + 1], pt) >= -1e-12


def make_regular_convex(v: int, radius: float = 100.0) -> list[Point]:
    return [
        (radius * math.cos(2.0 * math.pi * i / v), radius * math.sin(2.0 * math.pi * i / v))
        for i in range(v)
    ]


def make_star_concave(v: int, r_outer: float = 100.0, r_inner: float = 45.0) -> list[Point]:
    pts: list[Point] = []
    for i in range(v):
        r = r_outer if i % 2 == 0 else r_inner
        ang = 2.0 * math.pi * i / v
        pts.append((r * math.cos(ang), r * math.sin(ang)))
    return pts
