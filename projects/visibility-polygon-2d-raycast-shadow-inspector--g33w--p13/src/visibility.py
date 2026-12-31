from typing import List, Optional, Tuple
import math

Segment = Tuple[Tuple[float, float], Tuple[float, float]]


def ray_segment_intersection(
    origin: Tuple[float, float], angle: float, seg: Segment, eps: float = 1e-9
) -> Optional[Tuple[float, float, float]]:
    ox, oy = origin
    dx, dy = math.cos(angle), math.sin(angle)
    (x1, y1), (x2, y2) = seg
    sx, sy = x2 - x1, y2 - y1
    denom = dx * sy - dy * sx
    if abs(denom) < 1e-12:
        return None
    qpx, qpy = x1 - ox, y1 - oy
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * dy - qpy * dx) / denom
    # Filter t <= eps so origin lying on a boundary corner/edge does not self-occlude
    if t > eps and -1e-9 <= u <= 1.0 + 1e-9:
        return (t, ox + t * dx, oy + t * dy)
    return None


def compute_visibility_polygon(
    origin: Tuple[float, float],
    segments: List[Segment],
    bounds: Optional[Tuple[float, float, float, float]] = None,
) -> List[Tuple[float, float]]:
    ox, oy = origin
    all_segs = list(segments)
    if bounds is not None:
        min_x, min_y, max_x, max_y = bounds
        all_segs.extend([
            ((min_x, min_y), (max_x, min_y)),
            ((max_x, min_y), (max_x, max_y)),
            ((max_x, max_y), (min_x, max_y)),
            ((min_x, max_y), (min_x, min_y)),
        ])
    angles = []
    for (x1, y1), (x2, y2) in all_segs:
        for px, py in ((x1, y1), (x2, y2)):
            if abs(px - ox) < 1e-12 and abs(py - oy) < 1e-12:
                continue
            ang = math.atan2(py - oy, px - ox)
            angles.extend([ang - 1e-5, ang, ang + 1e-5])
    # Also cast 4 cardinal rays for corner/degenerate safety
    angles.extend([0.0, 0.5 * math.pi, math.pi, -0.5 * math.pi])

    hits = []
    for ang in angles:
        best = None
        for seg in all_segs:
            res = ray_segment_intersection(origin, ang, seg)
            if res is not None and (best is None or res[0] < best[0]):
                best = res
        if best is not None:
            hits.append((math.atan2(best[2] - oy, best[1] - ox), best[1], best[2]))
    hits.sort(key=lambda h: h[0])
    poly = [(h[1], h[2]) for h in hits]
    # If origin lies on a boundary/corner, insert origin across any angular gap >= pi - 1e-3
    if len(hits) >= 2:
        max_gap = -1.0
        gap_idx = -1
        for i in range(len(hits)):
            a1 = hits[i][0]
            a2 = hits[(i + 1) % len(hits)][0]
            gap = (a2 - a1) % (2.0 * math.pi)
            if gap > max_gap:
                max_gap = gap
                gap_idx = i
        if max_gap >= math.pi - 1e-3:
            poly.insert(gap_idx + 1, (ox, oy))
    return poly


def polygon_area(poly: List[Tuple[float, float]]) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * abs(s)
