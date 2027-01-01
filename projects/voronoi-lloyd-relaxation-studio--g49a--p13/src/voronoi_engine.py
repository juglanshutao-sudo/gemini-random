"""Discrete Voronoi Tessellation & Lloyd Centroidal Relaxation Engine."""
from __future__ import annotations
import math
from typing import List, Tuple

Point = Tuple[float, float]


def lloyd_step(sites: List[Point], grid: int = 40, metric: str = "euclidean") -> Tuple[List[Point], float]:
    if not sites or grid < 4 or metric not in ("euclidean", "manhattan"):
        raise ValueError("Invalid Lloyd parameters")
    sums_x = [0.0] * len(sites)
    sums_y = [0.0] * len(sites)
    counts = [0] * len(sites)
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
            sums_x[best_i] += px
            sums_y[best_i] += py
            counts[best_i] += 1
            energy += best_d
    nxt = [
        (sums_x[i] / counts[i], sums_y[i] / counts[i]) if counts[i] > 0 else sites[i]
        for i in range(len(sites))
    ]
    return nxt, energy / (grid * grid)
