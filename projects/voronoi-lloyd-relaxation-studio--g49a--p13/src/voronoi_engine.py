"""Discrete Voronoi Tessellation & Lloyd Centroidal Relaxation Engine (V2: exact L1 median & validation)."""
from __future__ import annotations
import math
import statistics
from typing import List, Tuple

Point = Tuple[float, float]


def lloyd_step(sites: List[Point], grid: int = 40, metric: str = "euclidean") -> Tuple[List[Point], float]:
    if not sites or not isinstance(grid, int) or isinstance(grid, bool) or grid < 4 or metric not in ("euclidean", "manhattan"):
        raise ValueError("Invalid Lloyd parameters")
    for p in sites:
        if not (isinstance(p, (tuple, list)) and len(p) == 2):
            raise ValueError(f"Invalid site: {p!r}")
        if not all(isinstance(c, (int, float)) and not isinstance(c, bool) and math.isfinite(c) for c in p):
            raise ValueError(f"Non-finite site coordinate: {p!r}")
    xs_per: List[List[float]] = [[] for _ in sites]
    ys_per: List[List[float]] = [[] for _ in sites]
    energy = 0.0
    for gy in range(grid):
        py = (gy + 0.5) / grid
        for gx in range(grid):
            px = (gx + 0.5) / grid
            best_i = 0
            best_d = float("inf")
            for i, (sx, sy) in enumerate(sites):
                d = (px - sx) ** 2 + (py - sy) ** 2 if metric == "euclidean" else abs(px - sx) + abs(py - sy)
                if d < best_d:
                    best_d = d
                    best_i = i
            xs_per[best_i].append(px)
            ys_per[best_i].append(py)
            energy += best_d
    nxt = []
    for i in range(len(sites)):
        if not xs_per[i]:
            nxt.append(sites[i])
        elif metric == "euclidean":
            nxt.append((sum(xs_per[i]) / len(xs_per[i]), sum(ys_per[i]) / len(ys_per[i])))
        else:
            nxt.append((statistics.median(xs_per[i]), statistics.median(ys_per[i])))
    return nxt, energy / (grid * grid)
