"""Exact Half-Plane Clipped Voronoi Cells & Lloyd's Centroidal Relaxation (V2 Hardened)."""
from __future__ import annotations

from typing import List, Tuple
import numpy as np


def _clip_polygon_halfplane(poly: List[Tuple[float, float]], a: float, b: float, c: float) -> List[Tuple[float, float]]:
    if not poly:
        return []
    out: List[Tuple[float, float]] = []
    n = len(poly)
    for i in range(n):
        p1, p2 = poly[i], poly[(i + 1) % n]
        d1 = a * p1[0] + b * p1[1] - c
        d2 = a * p2[0] + b * p2[1] - c
        if d1 <= 1e-12:
            out.append(p1)
        if (d1 <= 1e-12) != (d2 <= 1e-12):
            t = d1 / (d1 - d2)
            out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
    return out


def voronoi_cells(sites: np.ndarray, bbox=(0.0, 0.0, 1.0, 1.0)) -> List[List[Tuple[float, float]]]:
    pts = np.asarray(sites, dtype=np.float64)
    if pts.size == 0:
        return []
    x0, y0, x1, y1 = bbox
    base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    cells = []
    seen = {}
    for i in range(len(pts)):
        xi, yi = float(pts[i, 0]), float(pts[i, 1])
        key = (round(xi, 12), round(yi, 12))
        if key in seen:
            # Duplicate site deterministically receives empty cell so areas always sum to bbox area
            cells.append([])
            continue
        seen[key] = i
        poly = list(base)
        for j in range(len(pts)):
            if i == j:
                continue
            xj, yj = float(pts[j, 0]), float(pts[j, 1])
            a, b = xj - xi, yj - yi
            if a * a + b * b < 1e-24:
                continue
            c = 0.5 * (xj * xj + yj * yj - xi * xi - yi * yi)
            poly = _clip_polygon_halfplane(poly, a, b, c)
            if not poly:
                break
        cells.append(poly)
    return cells


def polygon_area_centroid(poly: List[Tuple[float, float]]) -> Tuple[float, float, float]:
    if len(poly) < 3:
        return 0.0, 0.0, 0.0
    a2 = cx = cy = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        a2 += cr
        cx += (x0 + x1) * cr
        cy += (y0 + y1) * cr
    area = 0.5 * abs(a2)
    if abs(a2) < 1e-15:
        return 0.0, poly[0][0], poly[0][1]
    return area, cx / (3.0 * a2), cy / (3.0 * a2)


def lloyd_relax(sites: np.ndarray, steps: int = 10, bbox=(0.0, 0.0, 1.0, 1.0)) -> Tuple[np.ndarray, List[float]]:
    pts = np.asarray(sites, dtype=np.float64).copy()
    if pts.size == 0:
        return pts, []
    disps = []
    for _ in range(steps):
        cells = voronoi_cells(pts, bbox)
        new_pts = pts.copy()
        for i, poly in enumerate(cells):
            area, cx, cy = polygon_area_centroid(poly)
            if area > 1e-12:
                new_pts[i] = [cx, cy]
        disps.append(float(np.mean(np.linalg.norm(new_pts - pts, axis=1))))
        pts = new_pts
    return pts, disps
