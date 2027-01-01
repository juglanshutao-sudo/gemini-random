"""Four exact nearest-neighbor (1-NN) spatial search structures."""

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


class BruteForceNN:
    def __init__(self, points):
        self.pts = _validate_dataset(points)

    def query(self, q: tuple[float, ...]) -> tuple[int, float]:
        best_i = 0
        best_d = _sq_dist(self.pts[0], q)
        for i in range(1, len(self.pts)):
            d = _sq_dist(self.pts[i], q)
            if d < best_d:
                best_d = d
                best_i = i
        return best_i, best_d


class KDTreeNN:
    """Balanced median-split KD-Tree with leaf buckets."""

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
        left = self._build(idxs[:mid], depth + 1)
        right = self._build(idxs[mid:], depth + 1)
        return ("node", axis, split_val, left, right)

    def query(self, q: tuple[float, ...]) -> tuple[int, float]:
        best_i = -1
        best_d = math.inf
        pts = self.pts
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node[0] == "leaf":
                for i in node[1]:
                    d = _sq_dist(pts[i], q)
                    if d < best_d or (d == best_d and i < best_i):
                        best_d = d
                        best_i = i
            else:
                _, axis, split_val, left, right = node
                diff = q[axis] - split_val
                near, far = (left, right) if diff <= 0.0 else (right, left)
                if diff * diff <= best_d:
                    stack.append(far)
                stack.append(near)
        return best_i, best_d


class BallTreeNN:
    """Metric Ball-Tree using variance-axis split and centroid/radius bounding spheres."""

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
        # Split along widest spread axis
        best_ax = 0
        best_span = -1.0
        for ax in range(d):
            vals = [pts[i][ax] for i in idxs]
            span = max(vals) - min(vals)
            if span > best_span:
                best_span = span
                best_ax = ax
        idxs.sort(key=lambda i: pts[i][best_ax])
        mid = n // 2
        left = self._build(idxs[:mid])
        right = self._build(idxs[mid:])
        return ("node", center, radius, left, right)

    def query(self, q: tuple[float, ...]) -> tuple[int, float]:
        best_i = -1
        best_d = math.inf
        best_r = math.inf
        pts = self.pts
        stack = [self.root]
        while stack:
            node = stack.pop()
            center, radius = node[1], node[2]
            dc = math.sqrt(_sq_dist(center, q))
            if dc - radius > best_r:
                continue
            if node[0] == "leaf":
                for i in node[3]:
                    d = _sq_dist(pts[i], q)
                    if d < best_d or (d == best_d and i < best_i):
                        best_d = d
                        best_r = math.sqrt(d)
                        best_i = i
            else:
                left, right = node[3], node[4]
                dl = _sq_dist(left[1], q)
                dr = _sq_dist(right[1], q)
                if dl <= dr:
                    stack.append(right)
                    stack.append(left)
                else:
                    stack.append(left)
                    stack.append(right)
        return best_i, best_d


class UniformGrid2DNN:
    """Exact 2D Spatial Hash Grid with expanding ring search (2D only)."""

    def __init__(self, points):
        self.pts = _validate_dataset(points)
        if len(self.pts[0]) != 2:
            raise ValueError("UniformGrid2DNN only supports 2D points")
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        span = max(self.max_x - self.min_x, self.max_y - self.min_y, 1e-9)
        bins = max(1, int(math.sqrt(len(self.pts))))
        self.cell = span / bins
        self.grid: dict[tuple[int, int], list[int]] = {}
        self.max_ring = bins + 2
        for i, (x, y) in enumerate(self.pts):
            key = (int(math.floor((x - self.min_x) / self.cell)), int(math.floor((y - self.min_y) / self.cell)))
            self.grid.setdefault(key, []).append(i)

    def query(self, q: tuple[float, float]) -> tuple[int, float]:
        qx, qy = q
        gx = int(math.floor((qx - self.min_x) / self.cell))
        gy = int(math.floor((qy - self.min_y) / self.cell))
        best_i = -1
        best_d = math.inf
        pts = self.pts
        grid = self.grid
        cell = self.cell

        # Expanding Chebyshev rings until min possible distance to next ring exceeds best_d
        r = 0
        while True:
            if best_i != -1:
                min_ring_dist = max(0.0, (r - 1) * cell)
                if min_ring_dist * min_ring_dist > best_d:
                    break
            if r > self.max_ring and best_i != -1:
                break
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
                        d = _sq_dist(pts[i], q)
                        if d < best_d or (d == best_d and i < best_i):
                            best_d = d
                            best_i = i
            r += 1
            if r > self.max_ring + 8 and best_i == -1:
                # Fallback if query is far outside bounding box
                for i, p in enumerate(pts):
                    d = _sq_dist(p, q)
                    if d < best_d or (d == best_d and i < best_i):
                        best_d = d
                        best_i = i
                break
        return best_i, best_d
