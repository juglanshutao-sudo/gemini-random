"""2D Convex Hull 4-algorithm suite (V2: overflow-safe hypot & exact Fraction cross predicate)."""
from __future__ import annotations
from fractions import Fraction
from functools import cmp_to_key
import math
from typing import Iterable, List, Tuple, Union

Coord = Union[int, float]
Point = Tuple[Coord, Coord]


def _validate_points(points: Iterable[Point]) -> List[Point]:
    out: List[Point] = []
    for p in points:
        if not (isinstance(p, (tuple, list)) and len(p) == 2):
            raise ValueError(f"Invalid point: {p!r}")
        x, y = p
        if not (isinstance(x, (int, float)) and isinstance(y, (int, float))) or isinstance(x, bool) or isinstance(y, bool):
            raise ValueError(f"Coordinates must be real numbers: {p!r}")
        if (isinstance(x, float) and not math.isfinite(x)) or (isinstance(y, float) and not math.isfinite(y)):
            raise ValueError(f"Coordinates must be finite: {p!r}")
        out.append((x, y))
    return out


def cross(o: Point, a: Point, b: Point) -> float:
    val = (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    return float(val)


def exact_cross_sign(o: Point, a: Point, b: Point) -> int:
    # Fast path for exact ints; fallback to exact Fraction for floats near collinearity
    if isinstance(o[0], int) and isinstance(a[0], int) and isinstance(b[0], int) and isinstance(o[1], int) and isinstance(a[1], int) and isinstance(b[1], int):
        v = (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        return 1 if v > 0 else (-1 if v < 0 else 0)
    dx1, dy1 = a[0] - o[0], a[1] - o[1]
    dx2, dy2 = b[0] - o[0], b[1] - o[1]
    p1 = dx1 * dy2
    p2 = dy1 * dx2
    # Check if float difference is safely outside rounding error
    if math.isfinite(p1) and math.isfinite(p2):
        diff = p1 - p2
        err = 1e-12 * (abs(p1) + abs(p2))
        if abs(diff) > err:
            return 1 if diff > 0 else -1
    ox, oy = Fraction(o[0]), Fraction(o[1])
    ax, ay = Fraction(a[0]), Fraction(a[1])
    bx, by = Fraction(b[0]), Fraction(b[1])
    v = (ax - ox) * (by - oy) - (ay - oy) * (bx - ox)
    return 1 if v > 0 else (-1 if v < 0 else 0)


def _dist_key(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def andrew_monotone_chain(points: Iterable[Point]) -> List[Point]:
    pts = sorted(set(_validate_points(points)))
    if len(pts) <= 1:
        return pts
    lower: List[Point] = []
    for p in pts:
        while len(lower) >= 2 and exact_cross_sign(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: List[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and exact_cross_sign(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def graham_scan(points: Iterable[Point]) -> List[Point]:
    pts = list(set(_validate_points(points)))
    if len(pts) <= 1:
        return pts
    pivot = min(pts, key=lambda p: (p[1], p[0]))
    others = [p for p in pts if p != pivot]

    def cmp_polar(a: Point, b: Point) -> int:
        s = exact_cross_sign(pivot, a, b)
        if s > 0:
            return -1
        if s < 0:
            return 1
        da, db = _dist_key(pivot, a), _dist_key(pivot, b)
        return -1 if da < db else (1 if da > db else 0)

    others.sort(key=cmp_to_key(cmp_polar))
    hull = [pivot]
    for p in others:
        while len(hull) >= 2 and exact_cross_sign(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    i0 = min(range(len(hull)), key=lambda i: hull[i])
    return hull[i0:] + hull[:i0]


def jarvis_march(points: Iterable[Point]) -> List[Point]:
    pts = list(set(_validate_points(points)))
    if len(pts) <= 1:
        return pts
    start = min(pts)
    hull: List[Point] = []
    cur = start
    while True:
        hull.append(cur)
        nxt = pts[0] if pts[0] != cur else pts[1]
        for p in pts:
            if p == cur or p == nxt:
                continue
            s = exact_cross_sign(cur, nxt, p)
            if s < 0 or (s == 0 and _dist_key(cur, p) > _dist_key(cur, nxt)):
                nxt = p
        cur = nxt
        if cur == start or len(hull) > len(pts):
            break
    return hull


def quickhull(points: Iterable[Point]) -> List[Point]:
    pts = list(set(_validate_points(points)))
    if len(pts) <= 2:
        return sorted(pts)
    left = min(pts)
    right = max(pts)
    hull_pts = {left, right}
    stack = [
        (left, right, [p for p in pts if exact_cross_sign(left, right, p) > 0]),
        (right, left, [p for p in pts if exact_cross_sign(right, left, p) > 0]),
    ]
    while stack:
        a, b, subset = stack.pop()
        if not subset:
            continue
        # Overflow-safe signed area proxy using normalized vector
        dx, dy = b[0] - a[0], b[1] - a[1]
        scale = math.hypot(dx, dy) or 1.0
        ux, uy = dx / scale, dy / scale
        farthest = max(subset, key=lambda p: (ux * (p[1] - a[1]) - uy * (p[0] - a[0]), -_dist_key(a, p)))
        hull_pts.add(farthest)
        s1 = [p for p in subset if p != farthest and exact_cross_sign(a, farthest, p) > 0]
        s2 = [p for p in subset if p != farthest and exact_cross_sign(farthest, b, p) > 0]
        if s1:
            stack.append((a, farthest, s1))
        if s2:
            stack.append((farthest, b, s2))
    return andrew_monotone_chain(list(hull_pts))
