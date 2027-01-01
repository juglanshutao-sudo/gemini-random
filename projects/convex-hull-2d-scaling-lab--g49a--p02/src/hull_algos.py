"""2D Convex Hull 4-algorithm suite: Andrew Monotone Chain, Graham Scan, Jarvis March, Quickhull."""
from __future__ import annotations
import math
from typing import List, Tuple

Point = Tuple[float, float]


def _validate_points(points: List[Point]) -> List[Point]:
    out = []
    for p in points:
        if not (isinstance(p, (tuple, list)) and len(p) == 2):
            raise ValueError(f"Invalid point: {p!r}")
        x, y = p
        if not (isinstance(x, (int, float)) and isinstance(y, (int, float))) or isinstance(x, bool) or isinstance(y, bool):
            raise ValueError(f"Coordinates must be real numbers: {p!r}")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"Coordinates must be finite: {p!r}")
        out.append((float(x), float(y)))
    return out


def cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def andrew_monotone_chain(points: List[Point]) -> List[Point]:
    pts = sorted(set(_validate_points(points)))
    if len(pts) <= 1:
        return pts
    lower: List[Point] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0.0:
            lower.pop()
        lower.append(p)
    upper: List[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0.0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def graham_scan(points: List[Point]) -> List[Point]:
    pts = list(set(_validate_points(points)))
    if len(pts) <= 1:
        return pts
    pivot = min(pts, key=lambda p: (p[1], p[0]))
    others = [p for p in pts if p != pivot]
    others.sort(key=lambda p: (math.atan2(p[1] - pivot[1], p[0] - pivot[0]),
                               (p[0] - pivot[0]) ** 2 + (p[1] - pivot[1]) ** 2))
    hull = [pivot]
    for p in others:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= 0.0:
            hull.pop()
        hull.append(p)
    # Canonicalize starting from min (x, y)
    i0 = min(range(len(hull)), key=lambda i: hull[i])
    return hull[i0:] + hull[:i0]


def jarvis_march(points: List[Point]) -> List[Point]:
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
            c = cross(cur, nxt, p)
            if c < 0.0 or (c == 0.0 and ((p[0] - cur[0]) ** 2 + (p[1] - cur[1]) ** 2 > (nxt[0] - cur[0]) ** 2 + (nxt[1] - cur[1]) ** 2)):
                nxt = p
        cur = nxt
        if cur == start or len(hull) > len(pts):
            break
    return hull


def quickhull(points: List[Point]) -> List[Point]:
    pts = list(set(_validate_points(points)))
    if len(pts) <= 2:
        return sorted(pts)
    left = min(pts)
    right = max(pts)
    hull_pts = {left, right}
    stack = [
        (left, right, [p for p in pts if cross(left, right, p) > 0.0]),
        (right, left, [p for p in pts if cross(right, left, p) > 0.0]),
    ]
    while stack:
        a, b, subset = stack.pop()
        if not subset:
            continue
        farthest = max(subset, key=lambda p: (cross(a, b, p), -((p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)))
        hull_pts.add(farthest)
        s1 = [p for p in subset if p != farthest and cross(a, farthest, p) > 0.0]
        s2 = [p for p in subset if p != farthest and cross(farthest, b, p) > 0.0]
        if s1:
            stack.append((a, farthest, s1))
        if s2:
            stack.append((farthest, b, s2))
    # Return CCW ordered hull via monotone chain on the reduced hull vertices
    return andrew_monotone_chain(list(hull_pts))
