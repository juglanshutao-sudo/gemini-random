"""Exact Polylabel quadtree priority-queue Pole of Inaccessibility solver (V2 Hardened).

V2 fixes (R5):
- Early-exit `break` once heap top max_d - best_d <= precision (eliminates redundant tail pops).
- Strict input validation (precision > 0, non-empty rings with >= 3 vertices).
- Area-weighted polygon centroid accounting for holes.
"""
from __future__ import annotations
import heapq
import math
from dataclasses import dataclass
from typing import List, Tuple

Point = Tuple[float, float]
Ring = List[Point]
Polygon = List[Ring]


def _seg_dist_sq(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    x, y = ax, ay
    dx, dy = bx - ax, by - ay
    if dx != 0.0 or dy != 0.0:
        t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
        if t > 1.0:
            x, y = bx, by
        elif t > 0.0:
            x += dx * t
            y += dy * t
    return (px - x) ** 2 + (py - y) ** 2


def point_to_polygon_dist(x: float, y: float, polygon: Polygon) -> float:
    inside = False
    min_dist_sq = float("inf")
    for ring in polygon:
        n = len(ring)
        j = n - 1
        for i in range(n):
            ax, ay = ring[i]
            bx, by = ring[j]
            if ((ay > y) != (by > y)) and (x < (bx - ax) * (y - ay) / (by - ay) + ax):
                inside = not inside
            d2 = _seg_dist_sq(x, y, ax, ay, bx, by)
            if d2 < min_dist_sq:
                min_dist_sq = d2
            j = i
    if min_dist_sq == 0.0:
        return 0.0
    return (1.0 if inside else -1.0) * math.sqrt(min_dist_sq)


def _ring_area_centroid(ring: Ring) -> Tuple[float, float, float]:
    area2 = 0.0
    cx = 0.0
    cy = 0.0
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        f = x0 * y1 - x1 * y0
        area2 += f
        cx += (x0 + x1) * f
        cy += (y0 + y1) * f
    if abs(area2) < 1e-12:
        return 0.0, ring[0][0], ring[0][1]
    return abs(area2) * 0.5, cx / (3.0 * area2), cy / (3.0 * area2)


def polygon_centroid(polygon: Polygon) -> Point:
    a0, cx0, cy0 = _ring_area_centroid(polygon[0])
    total_a = a0
    wx = a0 * cx0
    wy = a0 * cy0
    for hole in polygon[1:]:
        ah, cxh, cyh = _ring_area_centroid(hole)
        total_a -= ah
        wx -= ah * cxh
        wy -= ah * cyh
    if abs(total_a) < 1e-12:
        return polygon[0][0]
    return (wx / total_a, wy / total_a)


@dataclass
class PolylabelResult:
    x: float
    y: float
    radius: float
    probes: int
    centroid: Point
    centroid_radius: float


def polylabel(polygon: Polygon, precision: float = 1e-3) -> PolylabelResult:
    if precision <= 0:
        raise ValueError("precision must be > 0")
    if not polygon or not polygon[0] or len(polygon[0]) < 3:
        raise ValueError("Polygon outer ring must have at least 3 vertices")
    outer = polygon[0]
    xs = [p[0] for p in outer]
    ys = [p[1] for p in outer]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    width = max_x - min_x
    height = max_y - min_y
    cell_size = min(width, height)
    h = cell_size / 2.0
    sqrt2 = math.sqrt(2.0)

    cx, cy = polygon_centroid(polygon)
    c_dist = point_to_polygon_dist(cx, cy, polygon)
    if cell_size == 0.0:
        return PolylabelResult(min_x, min_y, 0.0, 1, (cx, cy), c_dist)

    best_x, best_y, best_d = cx, cy, c_dist
    bbox_x, bbox_y = min_x + width / 2.0, min_y + height / 2.0
    bbox_d = point_to_polygon_dist(bbox_x, bbox_y, polygon)
    if bbox_d > best_d:
        best_x, best_y, best_d = bbox_x, bbox_y, bbox_d

    pq = []
    probes = 2
    y = min_y
    while y < max_y:
        x = min_x
        while x < max_x:
            d = point_to_polygon_dist(x + h, y + h, polygon)
            probes += 1
            max_d = d + h * sqrt2
            heapq.heappush(pq, (-max_d, x + h, y + h, h, d))
            x += cell_size
        y += cell_size

    while pq:
        neg_max_d, x, y, ch, d = heapq.heappop(pq)
        if d > best_d:
            best_x, best_y, best_d = x, y, d
        if -neg_max_d - best_d <= precision:
            break
        nh = ch / 2.0
        for dx, dy in ((-nh, -nh), (nh, -nh), (-nh, nh), (nh, nh)):
            nx, ny = x + dx, y + dy
            nd = point_to_polygon_dist(nx, ny, polygon)
            probes += 1
            heapq.heappush(pq, (-(nd + nh * sqrt2), nx, ny, nh, nd))

    return PolylabelResult(best_x, best_y, best_d, probes, (cx, cy), c_dist)
