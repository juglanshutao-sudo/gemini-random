"""Exact 2D Closest-Pair of Points algorithms (equalized pure-Python)."""
from __future__ import annotations
import math
import random
import time
from dataclasses import dataclass
from typing import List, Tuple

Point = Tuple[float, float]


@dataclass
class ClosestPairResult:
    dist: float
    pair: Tuple[int, int]
    dist_evals: int
    wall_ms: float


def brute_force_cp(pts: List[Point]) -> ClosestPairResult:
    t0 = time.perf_counter()
    n = len(pts)
    best = float("inf")
    bp = (0, 1)
    evals = 0
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i + 1, n):
            dx = xi - pts[j][0]
            dy = yi - pts[j][1]
            d2 = dx * dx + dy * dy
            evals += 1
            if d2 < best:
                best = d2
                bp = (i, j)
    return ClosestPairResult(math.sqrt(best), bp, evals, (time.perf_counter() - t0) * 1000.0)


def shamos_hoey_dc(pts: List[Point]) -> ClosestPairResult:
    t0 = time.perf_counter()
    indexed = [(p[0], p[1], i) for i, p in enumerate(pts)]
    px = sorted(indexed, key=lambda t: (t[0], t[1]))
    py = sorted(indexed, key=lambda t: (t[1], t[0]))
    evals = [0]

    def rec(ax, ay):
        n = len(ax)
        if n <= 3:
            best = float("inf")
            bp = (ax[0][2], ax[1][2])
            for i in range(n):
                for j in range(i + 1, n):
                    dx = ax[i][0] - ax[j][0]
                    dy = ax[i][1] - ax[j][1]
                    d2 = dx * dx + dy * dy
                    evals[0] += 1
                    if d2 < best:
                        best = d2
                        bp = (ax[i][2], ax[j][2])
            return best, bp
        mid = n // 2
        mid_x = ax[mid][0]
        left_set = {t[2] for t in ax[:mid]}
        ly = [t for t in ay if t[2] in left_set]
        ry = [t for t in ay if t[2] not in left_set]
        dl, pl = rec(ax[:mid], ly)
        dr, pr = rec(ax[mid:], ry)
        if dl <= dr:
            best, bp = dl, pl
        else:
            best, bp = dr, pr
        delta = math.sqrt(best)
        strip = [t for t in ay if abs(t[0] - mid_x) < delta]
        m = len(strip)
        for i in range(m):
            xi, yi, idi = strip[i]
            for j in range(i + 1, min(i + 8, m)):
                dy = strip[j][1] - yi
                if dy * dy >= best:
                    break
                dx = strip[j][0] - xi
                d2 = dx * dx + dy * dy
                evals[0] += 1
                if d2 < best:
                    best = d2
                    bp = (idi, strip[j][2])
        return best, bp

    best, bp = rec(px, py)
    return ClosestPairResult(math.sqrt(best), bp, evals[0], (time.perf_counter() - t0) * 1000.0)


def sweep_line_x(pts: List[Point]) -> ClosestPairResult:
    t0 = time.perf_counter()
    indexed = sorted(((p[0], p[1], i) for i, p in enumerate(pts)), key=lambda t: (t[0], t[1]))
    n = len(indexed)
    best = float("inf")
    delta = float("inf")
    bp = (indexed[0][2], indexed[1][2])
    evals = 0
    for i in range(n):
        xi, yi, idi = indexed[i]
        for j in range(i + 1, n):
            dx = indexed[j][0] - xi
            if dx >= delta:
                break
            dy = indexed[j][1] - yi
            if abs(dy) >= delta:
                continue
            d2 = dx * dx + dy * dy
            evals += 1
            if d2 < best:
                best = d2
                delta = math.sqrt(best)
                bp = (idi, indexed[j][2])
    return ClosestPairResult(math.sqrt(best), bp, evals, (time.perf_counter() - t0) * 1000.0)


def rabin_grid_cp(pts: List[Point], seed: int = 0) -> ClosestPairResult:
    """Randomized incremental spatial-hash grid O(n) expected closest-pair solver."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    order = list(range(len(pts)))
    rng.shuffle(order)
    evals = 0

    def d2(i: int, j: int) -> float:
        nonlocal evals
        evals += 1
        dx = pts[i][0] - pts[j][0]
        dy = pts[i][1] - pts[j][1]
        return dx * dx + dy * dy

    best = d2(order[0], order[1])
    bp = (order[0], order[1])
    delta = math.sqrt(best)
    if delta == 0.0:
        return ClosestPairResult(0.0, bp, evals, (time.perf_counter() - t0) * 1000.0)

    def build_grid(upto: int, cell: float):
        g = {}
        inv = 1.0 / cell
        for k in range(upto):
            idx = order[k]
            key = (int(math.floor(pts[idx][0] * inv)), int(math.floor(pts[idx][1] * inv)))
            g.setdefault(key, []).append(idx)
        return g

    grid = build_grid(2, delta)
    for k in range(2, len(order)):
        idx = order[k]
        x, y = pts[idx]
        inv = 1.0 / delta
        gx = int(math.floor(x * inv))
        gy = int(math.floor(y * inv))
        improved = False
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                bucket = grid.get((gx + ox, gy + oy))
                if bucket:
                    for other in bucket:
                        cand = d2(idx, other)
                        if cand < best:
                            best = cand
                            bp = (idx, other)
                            improved = True
        if improved:
            delta = math.sqrt(best)
            if delta == 0.0:
                return ClosestPairResult(0.0, bp, evals, (time.perf_counter() - t0) * 1000.0)
            grid = build_grid(k + 1, delta)
        else:
            grid.setdefault((gx, gy), []).append(idx)
    return ClosestPairResult(math.sqrt(best), bp, evals, (time.perf_counter() - t0) * 1000.0)


def make_points(regime: str, n: int = 400, seed: int = 0) -> List[Point]:
    rng = random.Random(seed)
    if regime == "Uniform_Square":
        return [(rng.random(), rng.random()) for _ in range(n)]
    if regime == "Thin_Vertical_Strip":
        return [(rng.uniform(0.0, 0.01), rng.random()) for _ in range(n)]
    if regime == "Clustered_Gaussian":
        centers = [(rng.random(), rng.random()) for _ in range(5)]
        pts = []
        for i in range(n):
            cx, cy = centers[i % 5]
            pts.append((cx + rng.gauss(0, 0.04), cy + rng.gauss(0, 0.04)))
        return pts
    if regime == "Lattice_Jitter":
        side = int(math.ceil(math.sqrt(n)))
        pts = []
        for i in range(side):
            for j in range(side):
                if len(pts) < n:
                    pts.append((i / side + rng.uniform(-1e-3, 1e-3), j / side + rng.uniform(-1e-3, 1e-3)))
        return pts
    raise ValueError(f"Unknown regime: {regime}")
