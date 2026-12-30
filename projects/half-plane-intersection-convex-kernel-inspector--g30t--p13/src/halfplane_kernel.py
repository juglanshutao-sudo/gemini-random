"""2D Half-Plane Intersection (O(n log n) Angular-Sort Deque) & Simple Polygon Convex Kernel Engine."""
import math
from collections import deque
from dataclasses import dataclass
from typing import List, Tuple

Point = Tuple[float, float]
EPS = 1e-9


@dataclass
class HalfPlane:
    """Left half-plane of directed line from p to p + d."""
    p: Point
    d: Point
    angle: float = 0.0

    def __post_init__(self):
        self.angle = math.atan2(self.d[1], self.d[0])

    def outside(self, q: Point) -> bool:
        return (self.d[0] * (q[1] - self.p[1]) - self.d[1] * (q[0] - self.p[0])) < -EPS


def intersect_lines(h1: HalfPlane, h2: HalfPlane) -> Point:
    cross = h1.d[0] * h2.d[1] - h1.d[1] * h2.d[0]
    if abs(cross) < 1e-12:
        return (float("nan"), float("nan"))
    rx, ry = h2.p[0] - h1.p[0], h2.p[1] - h1.p[1]
    t = (rx * h2.d[1] - ry * h2.d[0]) / cross
    return (h1.p[0] + t * h1.d[0], h1.p[1] + t * h1.d[1])


def half_plane_intersection(planes: List[HalfPlane], bbox: float = 1e6) -> List[Point]:
    """Compute convex polygon intersection of 2D half-planes in O(n log n)."""
    all_hp = list(planes) + [
        HalfPlane((-bbox, -bbox), (1.0, 0.0)),
        HalfPlane((bbox, -bbox), (0.0, 1.0)),
        HalfPlane((bbox, bbox), (-1.0, 0.0)),
        HalfPlane((-bbox, bbox), (0.0, -1.0)),
    ]
    all_hp.sort(key=lambda h: h.angle)
    # Remove parallel duplicates keeping the innermost (leftmost) half-plane
    filtered: List[HalfPlane] = []
    for h in all_hp:
        if filtered and abs(h.angle - filtered[-1].angle) < 1e-9:
            if filtered[-1].outside(h.p):
                continue
            filtered[-1] = h
        else:
            filtered.append(h)

    if len(filtered) >= 2 and abs((filtered[0].angle + 2.0 * math.pi) - filtered[-1].angle) < 1e-9:
        if filtered[0].outside(filtered[-1].p):
            filtered.pop()
        else:
            filtered.pop(0)
    dq: deque = deque()
    for h in filtered:
        while len(dq) >= 2 and h.outside(intersect_lines(dq[-2], dq[-1])):
            dq.pop()
        while len(dq) >= 2 and h.outside(intersect_lines(dq[0], dq[1])):
            dq.popleft()
        if dq and abs(h.d[0] * dq[-1].d[1] - h.d[1] * dq[-1].d[0]) < 1e-9:
            # Anti-parallel check
            if h.d[0] * dq[-1].d[0] + h.d[1] * dq[-1].d[1] < 0 and h.outside(dq[-1].p):
                return []
        dq.append(h)

    while len(dq) >= 3 and dq[0].outside(intersect_lines(dq[-2], dq[-1])):
        dq.pop()
    while len(dq) >= 3 and dq[-1].outside(intersect_lines(dq[0], dq[1])):
        dq.popleft()
    if len(dq) < 3:
        return []
    poly = []
    n = len(dq)
    for i in range(n):
        pt = intersect_lines(dq[i], dq[(i + 1) % n])
        if math.isnan(pt[0]) or math.isnan(pt[1]):
            return []
        poly.append(pt)
    return poly


def polygon_signed_area(pts: List[Point]) -> float:
    n = len(pts)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s


def polygon_convex_kernel(ccw_vertices: List[Point]) -> List[Point]:
    """Compute the visibility/convex kernel of a simple polygon (normalized to CCW)."""
    pts = list(ccw_vertices)
    if polygon_signed_area(pts) < 0:
        pts.reverse()
    n = len(pts)
    planes = []
    for i in range(n):
        p1, p2 = pts[i], pts[(i + 1) % n]
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        if math.hypot(dx, dy) > EPS:
            planes.append(HalfPlane(p1, (dx, dy)))
    max_c = max((max(abs(x), abs(y)) for x, y in pts), default=1.0)
    return half_plane_intersection(planes, bbox=max(1e6, 2.0 * max_c + 1.0))
