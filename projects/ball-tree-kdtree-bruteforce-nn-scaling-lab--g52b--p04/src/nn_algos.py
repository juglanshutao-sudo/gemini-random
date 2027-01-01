"""Exact Nearest-Neighbor Search: Brute-Force Linear Scan, Axis-Aligned KD-Tree, and Metric Ball-Tree."""
import math


def _validate_points(pts: list[tuple[float, ...]]) -> int:
    if not pts:
        raise ValueError("Points list must be non-empty")
    dim = len(pts[0])
    if dim == 0:
        raise ValueError("Point dimension must be >= 1")
    for p in pts:
        if len(p) != dim:
            raise ValueError("All points must have identical dimension")
        for v in p:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise ValueError("Coordinates must be finite real numbers")
    return dim


def _validate_query(q: tuple[float, ...], dim: int) -> None:
    if len(q) != dim:
        raise ValueError(f"Query dimension {len(q)} != index dimension {dim}")
    for v in q:
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError("Query coordinates must be finite real numbers")


def _sq_dist(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    return sum((x - y) * (x - y) for x, y in zip(a, b))


class BruteForceNN:
    def __init__(self, pts: list[tuple[float, ...]]):
        self.dim = _validate_points(pts)
        self.pts = list(pts)

    def query(self, q: tuple[float, ...]) -> tuple[int, float, int]:
        _validate_query(q, self.dim)
        best_i, best_d = 0, float("inf")
        for i, p in enumerate(self.pts):
            d = _sq_dist(p, q)
            if d < best_d:
                best_d, best_i = d, i
        return best_i, math.sqrt(best_d), len(self.pts)


class KDTreeNN:
    def __init__(self, pts: list[tuple[float, ...]], leaf_size: int = 12):
        self.dim = _validate_points(pts)
        if isinstance(leaf_size, bool) or not isinstance(leaf_size, int) or leaf_size < 1:
            raise ValueError("leaf_size must be an integer >= 1")
        self.pts = list(pts)
        self.leaf_size = leaf_size
        self.root = self._build(list(range(len(pts))), 0)

    def _build(self, idxs: list[int], depth: int):
        if len(idxs) <= self.leaf_size:
            return ("leaf", idxs)
        axis = depth % self.dim
        idxs.sort(key=lambda i: self.pts[i][axis])
        mid = len(idxs) // 2
        return ("node", axis, self.pts[idxs[mid]][axis], self._build(idxs[:mid], depth + 1), self._build(idxs[mid:], depth + 1))

    def query(self, q: tuple[float, ...]) -> tuple[int, float, int]:
        _validate_query(q, self.dim)
        best = [0, float("inf"), 0]  # idx, sq_dist, evals

        def _search(node):
            if node[0] == "leaf":
                for i in node[1]:
                    best[2] += 1
                    d = _sq_dist(self.pts[i], q)
                    if d < best[1]:
                        best[1], best[0] = d, i
                return
            _, axis, split, left, right = node
            diff = q[axis] - split
            first, second = (left, right) if diff <= 0.0 else (right, left)
            _search(first)
            if diff * diff <= best[1] + 1e-12:
                _search(second)

        _search(self.root)
        return best[0], math.sqrt(best[1]), best[2]


class BallTreeNN:
    def __init__(self, pts: list[tuple[float, ...]], leaf_size: int = 12):
        self.dim = _validate_points(pts)
        if isinstance(leaf_size, bool) or not isinstance(leaf_size, int) or leaf_size < 1:
            raise ValueError("leaf_size must be an integer >= 1")
        self.pts = list(pts)
        self.leaf_size = leaf_size
        self.root = self._build(list(range(len(pts))))

    def _build(self, idxs: list[int]):
        m = len(idxs)
        center = tuple(sum(self.pts[i][d] for i in idxs) / m for d in range(self.dim))
        rad = max(math.sqrt(_sq_dist(self.pts[i], center)) for i in idxs)
        if m <= self.leaf_size:
            return ("leaf", center, rad, idxs)
        spread_axis = max(range(self.dim), key=lambda d: max(self.pts[i][d] for i in idxs) - min(self.pts[i][d] for i in idxs))
        idxs.sort(key=lambda i: self.pts[i][spread_axis])
        mid = m // 2
        return ("node", center, rad, self._build(idxs[:mid]), self._build(idxs[mid:]))

    def query(self, q: tuple[float, ...]) -> tuple[int, float, int]:
        _validate_query(q, self.dim)
        best = [0, float("inf"), float("inf"), 0]  # idx, sq_dist, dist, evals

        def _search(node):
            kind, center, rad = node[0], node[1], node[2]
            dc = math.sqrt(_sq_dist(center, q))
            if dc - rad > best[2] + 1e-12:
                return
            if kind == "leaf":
                for i in node[3]:
                    best[3] += 1
                    d2 = _sq_dist(self.pts[i], q)
                    if d2 < best[1]:
                        best[1] = d2
                        best[2] = math.sqrt(d2)
                        best[0] = i
                return
            left, right = node[3], node[4]
            dl = _sq_dist(left[1], q)
            dr = _sq_dist(right[1], q)
            first, second = (left, right) if dl <= dr else (right, left)
            _search(first)
            _search(second)

        _search(self.root)
        return best[0], best[2], best[3]
