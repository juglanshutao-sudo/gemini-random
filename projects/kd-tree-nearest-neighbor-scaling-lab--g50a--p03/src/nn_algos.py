"""Four exact nearest-neighbor (1-NN) spatial search structures (V2 hardened)."""

import math


def _sq_dist(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


def _validate_dataset(points) -> list[tuple[float, ...]]:
    pts = [tuple(float(c) for c in p) for p in points]
    if not pts:
        raise ValueError("Dataset must not be empty")
    d = len(pts[0])
    if d == 0:
        raise ValueError("Dimension must be >= 1")
    for p in pts:
        if len(p) != d or not all(math.isfinite(c) for c in p):
            raise ValueError("All points must have uniform dimension and finite coordinates")
    return pts


def _validate_query(q, dim: int) -> tuple[float, ...]:
    qt = tuple(float(c) for c in q)
    if len(qt) != dim or not all(math.isfinite(c) for c in qt):
        raise ValueError(f"Query must have dimension {dim} and finite coordinates")
    return qt


class BruteForceNN:
    def __init__(self, points):
        self.pts = _validate_dataset(points)
        self.dim = len(self.pts[0])

    def query(self, q) -> tuple[int, float]:
        qt = _validate_query(q, self.dim)
        best_i = 0
        best_d = _sq_dist(self.pts[0], qt)
        for i in range(1, len(self.pts)):
            d = _sq_dist(self.pts[i], qt)
            if d < best_d:
                best_d = d
                best_i = i
        return best_i, best_d


class KDTreeNN:
    def __init__(self, points, leaf_size: int = 8):
        self.pts = _validate_dataset(points)
        self.dim = len(self.pts[0])
        self.leaf_size = max(1, leaf_size)
        self.root = self._build(list(range(len(self.pts))), 0)

    def _build(self, idxs: list[int], depth: int):
        if len(idxs) <= self.leaf_size:
            return ("leaf", idxs)
        axis = depth % self.dim
        idxs.sort(key=lambda i: self.pts[i][axis])
        mid = len(idxs) // 2
        split_val = self.pts[idxs[mid]][axis]
        return ("node", axis, split_val, self._build(idxs[:mid], depth + 1), self._build(idxs[mid:], depth + 1))

    def query(self, q) -> tuple[int, float]:
        qt = _validate_query(q, self.dim)
        best_i = -1
        best_d = math.inf
        pts = self.pts
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node[0] == "leaf":
                for i in node[1]:
                    d = _sq_dist(pts[i], qt)
                    if best_i == -1 or d < best_d or (d == best_d and i < best_i):
                        best_d = d
                        best_i = i
            else:
                _, axis, split_val, left, right = node
                diff = qt[axis] - split_val
                near, far = (left, right) if diff <= 0.0 else (right, left)
                if diff * diff <= best_d:
                    stack.append(far)
                stack.append(near)
        return best_i, best_d


class BallTreeNN:
    def __init__(self, points, leaf_size: int = 8):
        self.pts = _validate_dataset(points)
        self.dim = len(self.pts[0])
        self.leaf_size = max(1, leaf_size)
        self.root = self._build(list(range(len(self.pts))))

    def _build(self, idxs: list[int]):
        pts = self.pts
        d = self.dim
        n = len(idxs)
        center = tuple(sum(pts[i][ax] for i in idxs) / n for ax in range(d))
        radius = math.sqrt(max(_sq_dist(pts[i], center) for i in idxs))
        if n <= self.leaf_size:
            return ("leaf", center, radius, idxs)
        best_ax = max(range(d), key=lambda ax: max(pts[i][ax] for i in idxs) - min(pts[i][ax] for i in idxs))
        idxs.sort(key=lambda i: pts[i][best_ax])
        mid = n // 2
        return ("node", center, radius, self._build(idxs[:mid]), self._build(idxs[mid:]))

    def query(self, q) -> tuple[int, float]:
        qt = _validate_query(q, self.dim)
        best_i = -1
        best_d = math.inf
        best_r = math.inf
        pts = self.pts
        stack = [self.root]
        while stack:
            node = stack.pop()
            center, radius = node[1], node[2]
            dc = math.sqrt(_sq_dist(center, qt))
            if best_i != -1 and dc - radius > best_r:
                continue
            if node[0] == "leaf":
                for i in node[3]:
                    d = _sq_dist(pts[i], qt)
                    if best_i == -1 or d < best_d or (d == best_d and i < best_i):
                        best_d = d
                        best_r = math.sqrt(d)
                        best_i = i
            else:
                left, right = node[3], node[4]
                if _sq_dist(left[1], qt) <= _sq_dist(right[1], qt):
                    stack.append(right)
                    stack.append(left)
                else:
                    stack.append(left)
                    stack.append(right)
        return best_i, best_d


class UniformGrid2DNN:
    """Exact 2D Spatial Hash Grid with provably exact ring termination + safe outside-bbox fallback."""

    def __init__(self, points):
        self.pts = _validate_dataset(points)
        if len(self.pts[0]) != 2:
            raise ValueError("UniformGrid2DNN only supports 2D points")
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        dx = self.max_x - self.min_x
        dy = self.max_y - self.min_y
        span = max(dx, dy, 1e-9)
        self.degenerate = not math.isfinite(span)
        bins = max(1, int(math.sqrt(len(self.pts))))
        self.cell = (span / bins) if not self.degenerate else 1.0
        self.grid: dict[tuple[int, int], list[int]] = {}
        self.max_ring = bins + 2
        if not self.degenerate:
            for i, (x, y) in enumerate(self.pts):
                key = (int(math.floor((x - self.min_x) / self.cell)), int(math.floor((y - self.min_y) / self.cell)))
                self.grid.setdefault(key, []).append(i)

    def _full_scan(self, qt: tuple[float, float]) -> tuple[int, float]:
        best_i = 0
        best_d = _sq_dist(self.pts[0], qt)
        for i in range(1, len(self.pts)):
            d = _sq_dist(self.pts[i], qt)
            if d < best_d:
                best_d = d
                best_i = i
        return best_i, best_d

    def query(self, q) -> tuple[int, float]:
        qt = _validate_query(q, 2)
        if self.degenerate:
            return self._full_scan(qt)
        qx, qy = qt
        gx_f = (qx - self.min_x) / self.cell
        gy_f = (qy - self.min_y) / self.cell
        if not (math.isfinite(gx_f) and math.isfinite(gy_f)) or abs(gx_f) > 1e6 or abs(gy_f) > 1e6:
            return self._full_scan(qt)
        gx, gy = int(math.floor(gx_f)), int(math.floor(gy_f))
        best_i = -1
        best_d = math.inf
        pts = self.pts
        grid = self.grid
        cell = self.cell

        r = 0
        while True:
            if best_i != -1:
                min_ring_dist = max(0.0, (r - 1) * cell)
                if min_ring_dist * min_ring_dist > best_d:
                    return best_i, best_d
            if r > self.max_ring:
                # Exact fallback when ring radius exceeds grid diameter (e.g. outside-bbox queries)
                return self._full_scan(qt)
            if r == 0:
                cells = [(gx, gy)]
            else:
                cells = []
                for dx in range(-r, r + 1):
                    cells.append((gx + dx, gy - r))
                    cells.append((gx + dx, gy + r))
                for dy in range(-r + 1, r):
                    cells.append((gx - r, gy + dy))
                    cells.append((gx + r, gy + dy))
            for key in cells:
                bucket = grid.get(key)
                if bucket:
                    for i in bucket:
                        d = _sq_dist(pts[i], qt)
                        if best_i == -1 or d < best_d or (d == best_d and i < best_i):
                            best_d = d
                            best_i = i
            r += 1
