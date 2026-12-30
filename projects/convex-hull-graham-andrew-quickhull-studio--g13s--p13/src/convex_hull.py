"""2D Convex Hull Algorithms (All CCW) + Rotating Calipers Diameter (V2)."""
import math
from typing import List, Tuple

Point = Tuple[float, float]


def cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _dist2(a: Point, b: Point) -> float:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def _canonical_ccw(hull: List[Point]) -> List[Point]:
    if len(hull) <= 1:
        return hull
    i0 = min(range(len(hull)), key=lambda i: (hull[i][0], hull[i][1]))
    return hull[i0:] + hull[:i0]


def andrew_monotone_chain(points: List[Point]) -> List[Point]:
    pts = sorted(set(points))
    if len(pts) <= 2:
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
    return _canonical_ccw(lower[:-1] + upper[:-1])


def graham_scan(points: List[Point]) -> List[Point]:
    pts = list(set(points))
    if len(pts) <= 2:
        return sorted(pts)
    pivot = min(pts, key=lambda p: (p[1], p[0]))
    rest = [p for p in pts if p != pivot]
    rest.sort(key=lambda p: (math.atan2(p[1] - pivot[1], p[0] - pivot[0]), _dist2(pivot, p)))
    hull = [pivot]
    for p in rest:
        while len(hull) >= 2 and cross(hull[-2], hull[-1], p) <= 0:
            hull.pop()
        hull.append(p)
    return _canonical_ccw(hull)


def jarvis_march(points: List[Point]) -> List[Point]:
    pts = list(set(points))
    if len(pts) <= 2:
        return sorted(pts)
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
            if c < 0 or (c == 0 and _dist2(curr, cand) > _dist2(curr, nxt)):
                nxt = cand
        curr = nxt
        if curr == start:
            break
    return _canonical_ccw(hull)


def quickhull(points: List[Point]) -> List[Point]:
    """Quickhull returning vertices in canonical CCW order matching Andrew/Graham/Jarvis."""
    pts = list(set(points))
    if len(pts) <= 2:
        return sorted(pts)
    left = min(pts, key=lambda p: (p[0], p[1]))
    right = max(pts, key=lambda p: (p[0], p[1]))

    def build_ccw(a: Point, b: Point, subset: List[Point]) -> List[Point]:
        if not subset:
            return []
        far = max(subset, key=lambda p: (abs(cross(a, b, p)), p))
        s1 = [p for p in subset if cross(a, far, p) < 0]
        s2 = [p for p in subset if cross(far, b, p) < 0]
        return build_ccw(a, far, s1) + [far] + build_ccw(far, b, s2)

    below = [p for p in pts if cross(left, right, p) < 0]
    above = [p for p in pts if cross(right, left, p) < 0]
    hull = [left] + build_ccw(left, right, below) + [right] + build_ccw(right, left, above)
    return _canonical_ccw(hull)


def rotating_calipers_diameter(hull: List[Point]) -> Tuple[float, Point, Point]:
    """Compute exact diameter and antipodal pair on a CCW convex hull in O(h) time."""
    h = len(hull)
    if h == 0:
        raise ValueError("Empty hull")
    if h == 1:
        return 0.0, hull[0], hull[0]
    if h == 2:
        return math.sqrt(_dist2(hull[0], hull[1])), hull[0], hull[1]

    best_d2 = -1.0
    best_pair = (hull[0], hull[1])
    j = 1
    for i in range(h):
        ni = (i + 1) % h
        while abs(cross(hull[i], hull[ni], hull[(j + 1) % h])) > abs(cross(hull[i], hull[ni], hull[j])):
            j = (j + 1) % h
        for cand in (hull[i], hull[ni]):
            d2 = _dist2(cand, hull[j])
            if d2 > best_d2:
                best_d2 = d2
                best_pair = (cand, hull[j])
    return math.sqrt(best_d2), best_pair[0], best_pair[1]
