"""2D Ear-Clipping Polygon Triangulation, Point-in-Polygon, and 2D Visibility Polygon Raycasting (V2)."""

import math
from typing import List, Optional, Tuple

Point = Tuple[float, float]
Segment = Tuple[Point, Point]


def signed_area(poly: List[Point]) -> float:
    n = len(poly)
    s = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * s


def ensure_ccw(poly: List[Point]) -> List[Point]:
    return list(poly) if signed_area(poly) >= 0 else list(reversed(poly))


def _cross(o: Point, a: Point, b: Point) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _strip_collinear(pts: List[Point]) -> List[Point]:
    out = list(pts)
    changed = True
    while changed and len(out) >= 3:
        changed = False
        m = len(out)
        for i in range(m):
            if abs(_cross(out[(i - 1) % m], out[i], out[(i + 1) % m])) <= 1e-12:
                out.pop(i)
                changed = True
                break
    return out


def _point_in_tri(p: Point, a: Point, b: Point, c: Point) -> bool:
    c1 = _cross(a, b, p)
    c2 = _cross(b, c, p)
    c3 = _cross(c, a, p)
    return c1 >= -1e-12 and c2 >= -1e-12 and c3 >= -1e-12


def ear_clip_triangulate(poly: List[Point]) -> List[Tuple[Point, Point, Point]]:
    pts = _strip_collinear(ensure_ccw(poly))
    if len(pts) < 3:
        return []
    verts = list(pts)
    tris = []
    guard = 0
    while len(verts) > 3 and guard < len(pts) * len(pts) + 10:
        guard += 1
        ear_found = False
        m = len(verts)
        for i in range(m):
            prev_v = verts[(i - 1) % m]
            curr_v = verts[i]
            next_v = verts[(i + 1) % m]
            if _cross(prev_v, curr_v, next_v) <= 1e-12:
                continue
            inside = False
            for j in range(m):
                if j in ((i - 1) % m, i, (i + 1) % m):
                    continue
                if _point_in_tri(verts[j], prev_v, curr_v, next_v):
                    inside = True
                    break
            if not inside:
                tris.append((prev_v, curr_v, next_v))
                verts.pop(i)
                ear_found = True
                break
        if not ear_found:
            raise ValueError("Polygon could not be triangulated (possibly self-intersecting).")
    if len(verts) == 3:
        tris.append((verts[0], verts[1], verts[2]))
    return tris


def point_in_polygon(p: Point, poly: List[Point]) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1):
            inside = not inside
    return inside


def _ray_segment_intersect(origin: Point, dx: float, dy: float, seg: Segment) -> Optional[Tuple[float, Point]]:
    (x1, y1), (x2, y2) = seg
    sx, sy = x2 - x1, y2 - y1
    denom = dx * sy - dy * sx
    if abs(denom) < 1e-12:
        return None
    ox, oy = x1 - origin[0], y1 - origin[1]
    t = (ox * sy - oy * sx) / denom
    u = (ox * dy - oy * dx) / denom
    if t >= 0.0 and -1e-9 <= u <= 1.0 + 1e-9:
        return t, (origin[0] + t * dx, origin[1] + t * dy)
    return None


def _wrap_angle(a: float) -> float:
    return math.atan2(math.sin(a), math.cos(a))


def visibility_polygon(origin: Point, segments: List[Segment]) -> List[Point]:
    if not segments:
        return []
    angles = []
    for p1, p2 in segments:
        for px, py in (p1, p2):
            ang = math.atan2(py - origin[1], px - origin[0])
            angles.extend([_wrap_angle(ang - 1e-5), _wrap_angle(ang), _wrap_angle(ang + 1e-5)])

    hits = []
    for ang in angles:
        dx, dy = math.cos(ang), math.sin(ang)
        best_t = math.inf
        best_pt = None
        for seg in segments:
            res = _ray_segment_intersect(origin, dx, dy, seg)
            if res is not None and res[0] < best_t:
                best_t, best_pt = res
        if best_pt is not None:
            hits.append((ang, best_pt))

    hits.sort(key=lambda x: x[0])
    out = []
    for _, pt in hits:
        if not out or math.hypot(pt[0] - out[-1][0], pt[1] - out[-1][1]) > 1e-6:
            out.append(pt)
    return out
