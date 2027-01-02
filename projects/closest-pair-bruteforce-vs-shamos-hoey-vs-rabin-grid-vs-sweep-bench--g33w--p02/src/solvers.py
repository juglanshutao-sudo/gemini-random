from dataclasses import dataclass
from typing import List, Tuple
import math
import random
import time


@dataclass
class ClosestPairResult:
    method: str
    dist: float
    pair: Tuple[int, int]
    dist_evals: int
    total_ops: int
    wall_ms: float
    rebuilds: int = 0


def _validate_points(pts: List[Tuple[float, float]]) -> None:
    if len(pts) < 2:
        raise ValueError("Need at least 2 points.")
    for x, y in pts:
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError("Point coordinates must be finite.")


def brute_force_cp(pts: List[Tuple[float, float]]) -> ClosestPairResult:
    _validate_points(pts)
    t0 = time.perf_counter()
    n = len(pts)
    best = math.inf
    pair = (0, 1)
    evals = 0
    for i in range(n):
        xi, yi = pts[i]
        for j in range(i + 1, n):
            d = math.hypot(xi - pts[j][0], yi - pts[j][1])
            evals += 1
            if d < best:
                best = d
                pair = (i, j)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    return ClosestPairResult("BruteForce", best, pair, evals, evals, wall_ms)


def shamos_hoey_dc(pts: List[Tuple[float, float]]) -> ClosestPairResult:
    _validate_points(pts)
    t0 = time.perf_counter()
    indexed = [(pts[i][0], pts[i][1], i) for i in range(len(pts))]
    px = sorted(indexed, key=lambda p: (p[0], p[1]))
    py = sorted(indexed, key=lambda p: (p[1], p[0]))
    evals = 0
    ops = int(2 * len(pts) * math.log2(max(len(pts), 2)))

    def rec(sub_x, sub_y):
        nonlocal evals, ops
        m = len(sub_x)
        if m <= 3:
            best = math.inf
            best_pair = (sub_x[0][2], sub_x[1][2])
            for i in range(m):
                for j in range(i + 1, m):
                    d = math.hypot(sub_x[i][0] - sub_x[j][0], sub_x[i][1] - sub_x[j][1])
                    evals += 1
                    ops += 1
                    if d < best:
                        best = d
                        best_pair = (sub_x[i][2], sub_x[j][2])
            return best, best_pair

        mid = m // 2
        mid_pt = sub_x[mid]
        mid_x = mid_pt[0]
        lx = sub_x[:mid]
        rx = sub_x[mid:]
        mid_key = (mid_pt[0], mid_pt[1], mid_pt[2])
        ly = []
        ry = []
        for p in sub_y:
            ops += 1
            if (p[0], p[1], p[2]) < mid_key:
                ly.append(p)
            else:
                ry.append(p)

        dl, pl = rec(lx, ly)
        dr, pr = rec(rx, ry)
        if dl <= dr:
            best, best_pair = dl, pl
        else:
            best, best_pair = dr, pr

        strip = [p for p in sub_y if abs(p[0] - mid_x) < best]
        ops += len(sub_y)
        sl = len(strip)
        for i in range(sl):
            xi, yi, idi = strip[i]
            for j in range(i + 1, sl):
                ops += 1
                if strip[j][1] - yi >= best:
                    break
                d = math.hypot(xi - strip[j][0], yi - strip[j][1])
                evals += 1
                if d < best:
                    best = d
                    best_pair = (idi, strip[j][2])
        return best, best_pair

    best, pair = rec(px, py)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    return ClosestPairResult("ShamosHoey_DC", best, pair, evals, ops, wall_ms)


def sweep_line_x(pts: List[Tuple[float, float]]) -> ClosestPairResult:
    _validate_points(pts)
    t0 = time.perf_counter()
    order = sorted(range(len(pts)), key=lambda i: (pts[i][0], pts[i][1]))
    n = len(order)
    best = math.hypot(pts[order[0]][0] - pts[order[1]][0], pts[order[0]][1] - pts[order[1]][1])
    pair = (order[0], order[1])
    evals = 1
    ops = int(n * math.log2(max(n, 2))) + 1
    left = 0
    for i in range(1, n):
        idx_i = order[i]
        xi, yi = pts[idx_i]
        while left < i and xi - pts[order[left]][0] >= best:
            left += 1
            ops += 1
        for k in range(left, i):
            ops += 1
            idx_k = order[k]
            xk, yk = pts[idx_k]
            dy = yi - yk
            if abs(dy) >= best:
                continue
            d = math.hypot(xi - xk, dy)
            evals += 1
            if d < best:
                best = d
                pair = (idx_k, idx_i)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    return ClosestPairResult("SweepLine_X", best, pair, evals, ops, wall_ms)


def rabin_grid_cp(pts: List[Tuple[float, float]], seed: int = 42) -> ClosestPairResult:
    _validate_points(pts)
    t0 = time.perf_counter()
    n = len(pts)
    rng = random.Random(seed)
    order = list(range(n))
    rng.shuffle(order)

    x0, y0 = pts[order[0]]
    delta = math.hypot(pts[order[0]][0] - pts[order[1]][0], pts[order[0]][1] - pts[order[1]][1])
    pair = (order[0], order[1])
    evals = 1
    ops = 1
    rebuilds = 0
    if delta == 0.0:
        wall_ms = (time.perf_counter() - t0) * 1000.0
        return ClosestPairResult("RabinGrid", 0.0, pair, evals, ops, wall_ms, rebuilds=0)

    def build_grid(upto: int, cell: float):
        nonlocal rebuilds, ops
        rebuilds += 1
        grid = {}
        for k in range(upto):
            idx = order[k]
            x, y = pts[idx]
            gx = math.floor((x - x0) / cell)
            gy = math.floor((y - y0) / cell)
            grid.setdefault((gx, gy), []).append(idx)
            ops += 1
        return grid

    grid = build_grid(2, delta)

    for i in range(2, n):
        idx_i = order[i]
        xi, yi = pts[idx_i]
        gx = math.floor((xi - x0) / delta)
        gy = math.floor((yi - y0) / delta)
        improved = False
        for dx_c in (-1, 0, 1):
            for dy_c in (-1, 0, 1):
                bucket = grid.get((gx + dx_c, gy + dy_c))
                if not bucket:
                    continue
                for idx_j in bucket:
                    ops += 1
                    d = math.hypot(xi - pts[idx_j][0], yi - pts[idx_j][1])
                    evals += 1
                    if d < delta:
                        delta = d
                        pair = (idx_j, idx_i)
                        improved = True
        if delta == 0.0:
            break
        if improved:
            grid = build_grid(i + 1, delta)
        else:
            grid.setdefault((gx, gy), []).append(idx_i)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    return ClosestPairResult("RabinGrid", delta, pair, evals, ops, wall_ms, rebuilds=rebuilds)


def generate_points(regime: str, n: int, seed: int) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    if regime == "Uniform_Square":
        return [(rng.random(), rng.random()) for _ in range(n)]
    if regime == "Gaussian_Clusters":
        centers = [(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(6)]
        pts = []
        for _ in range(n):
            cx, cy = rng.choice(centers)
            pts.append((cx + rng.gauss(0, 0.15), cy + rng.gauss(0, 0.15)))
        return pts
    if regime == "Same_X_Degenerate":
        # Adversarial vertical column forcing SweepLine_X into O(n^2) dx-filter failure
        return [(0.5, rng.uniform(0.0, 100.0)) for _ in range(n)]
    if regime == "Lattice_Jitter":
        side = int(math.ceil(math.sqrt(n)))
        pts = []
        for r in range(side):
            for c in range(side):
                if len(pts) < n:
                    pts.append((c + rng.uniform(-0.08, 0.08), r + rng.uniform(-0.08, 0.08)))
        return pts
    raise ValueError(f"Unknown regime: {regime}")
