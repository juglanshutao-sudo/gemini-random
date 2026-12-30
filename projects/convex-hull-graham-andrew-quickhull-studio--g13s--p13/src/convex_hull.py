"""2D Convex Hull Algorithms: Andrew Monotone Chain, Graham Scan, Jarvis March, Quickhull."""
import math
from typing import List, Tuple

Point = Tuple[float, float]


def cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def andrew_monotone_chain(points: List[Point]) -> List[Point]:
    pts = sorted(set(points))
    if len(pts) <= 1:
        return pts
    lower: List[Point] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: List[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def graham_scan(points: List[Point]) -> List[Point]:
    pts = list(set(points))
    if len(pts) <= 1:
        return pts
    pivot = min(pts, key=lambda p: (p[1], p[0]))
    rest = [p for p in pts if p != pivot]
    rest.sort(key=lambda p: (math.atan2(p[1] - pivot[1], p[0] - pivot[0]), (p[0] - pivot[0])**2 + (p[1] - pivot[1])**2))
    hull = [pivot]
    for p in rest:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    return hull


def jarvis_march(points: List[Point]) -> List[Point]:
    pts = list(set(points))
    if len(pts) <= 1:
        return pts
    start = min(pts, key=lambda p: (p[0], p[1]))
    hull = []
    curr = start
    while True:
        hull.append(curr)
        nxt = pts[0] if pts[0] != curr else pts[1]
        for cand in pts:
            if cand == curr or cand == nxt:
                continue
            c = cross(curr, nxt, cand)
            if c < 0 or (c == 0 and ((cand[0]-curr[0])**2 + (cand[1]-curr[1])**2 > (nxt[0]-curr[0])**2 + (nxt[1]-curr[1])**2)):
                nxt = cand
        curr = nxt
        if curr == start:
            break
    return hull


def quickhull(points: List[Point]) -> List[Point]:
    pts = list(set(points))
    if len(pts) <= 2:
        return sorted(pts)
    left = min(pts, key=lambda p: (p[0], p[1]))
    right = max(pts, key=lambda p: (p[0], p[1]))

    def build(a: Point, b: Point, subset: List[Point]) -> List[Point]:
        if not subset:
            return []
        far = max(subset, key=lambda p: abs(cross(a, b, p)))
        s1 = [p for p in subset if cross(a, far, p) > 0]
        s2 = [p for p in subset if cross(far, b, p) > 0]
        return build(a, far, s1) + [far] + build(far, b, s2)

    above = [p for p in pts if cross(left, right, p) > 0]
    below = [p for p in pts if cross(right, left, p) > 0]
    return [left] + build(left, right, above) + [right] + build(right, left, below)
