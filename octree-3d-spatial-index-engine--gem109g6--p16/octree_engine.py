#!/usr/bin/env python3
"""Pure Python 3D Octree Spatial Index Engine (AABB range, Sphere radius, Exact k-NN, Delete)."""
import heapq
import math
import random
import time
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple


@dataclass(frozen=True)
class Point3D:
    x: float
    y: float
    z: float
    payload: Any = None


@dataclass(frozen=True)
class AABB:
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float

    def __post_init__(self):
        coords = (self.min_x, self.min_y, self.min_z, self.max_x, self.max_y, self.max_z)
        if not all(math.isfinite(v) for v in coords):
            raise ValueError(f"AABB coordinates must be finite: {coords}")
        if self.min_x > self.max_x or self.min_y > self.max_y or self.min_z > self.max_z:
            raise ValueError(f"Invalid AABB bounds (min > max): {coords}")

    def contains(self, p: Point3D) -> bool:
        return (
            self.min_x <= p.x <= self.max_x
            and self.min_y <= p.y <= self.max_y
            and self.min_z <= p.z <= self.max_z
        )

    def intersects(self, other: "AABB") -> bool:
        return not (
            self.max_x < other.min_x or self.min_x > other.max_x
            or self.max_y < other.min_y or self.min_y > other.max_y
            or self.max_z < other.min_z or self.min_z > other.max_z
        )

    def min_dist_sq(self, x: float, y: float, z: float) -> float:
        dx = 0.0 if self.min_x <= x <= self.max_x else (self.min_x - x if x < self.min_x else x - self.max_x)
        dy = 0.0 if self.min_y <= y <= self.max_y else (self.min_y - y if y < self.min_y else y - self.max_y)
        dz = 0.0 if self.min_z <= z <= self.max_z else (self.min_z - z if z < self.min_z else z - self.max_z)
        return dx * dx + dy * dy + dz * dz


class _OctreeNode:
    __slots__ = ("bounds", "depth", "points", "children")

    def __init__(self, bounds: AABB, depth: int):
        self.bounds = bounds
        self.depth = depth
        self.points: List[Point3D] = []
        self.children: Optional[List["_OctreeNode"]] = None

    def _midpoints(self) -> Tuple[float, float, float]:
        b = self.bounds
        return (
            b.min_x + 0.5 * (b.max_x - b.min_x),
            b.min_y + 0.5 * (b.max_y - b.min_y),
            b.min_z + 0.5 * (b.max_z - b.min_z),
        )

    def subdivide(self):
        b = self.bounds
        mx, my, mz = self._midpoints()
        d = self.depth + 1
        self.children = [
            _OctreeNode(AABB(b.min_x, b.min_y, b.min_z, mx, my, mz), d),
            _OctreeNode(AABB(mx, b.min_y, b.min_z, b.max_x, my, mz), d),
            _OctreeNode(AABB(b.min_x, my, b.min_z, mx, b.max_y, mz), d),
            _OctreeNode(AABB(mx, my, b.min_z, b.max_x, b.max_y, mz), d),
            _OctreeNode(AABB(b.min_x, b.min_y, mz, mx, my, b.max_z), d),
            _OctreeNode(AABB(mx, b.min_y, mz, b.max_x, my, b.max_z), d),
            _OctreeNode(AABB(b.min_x, my, mz, mx, b.max_y, b.max_z), d),
            _OctreeNode(AABB(mx, my, mz, b.max_x, b.max_y, b.max_z), d),
        ]

    def _octant_for(self, p: Point3D) -> int:
        mx, my, mz = self._midpoints()
        idx = 0
        if p.x >= mx:
            idx |= 1
        if p.y >= my:
            idx |= 2
        if p.z >= mz:
            idx |= 4
        return idx


class Octree3D:
    def __init__(self, bounds: AABB, capacity: int = 8, max_depth: int = 16):
        self.root = _OctreeNode(bounds, 0)
        self.capacity = max(1, capacity)
        self.max_depth = max(1, max_depth)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, p: Point3D) -> bool:
        if not self.root.bounds.contains(p):
            return False
        self._insert_node(self.root, p)
        self._size += 1
        return True

    def _insert_node(self, node: _OctreeNode, p: Point3D):
        if node.children is not None:
            self._insert_node(node.children[node._octant_for(p)], p)
            return
        node.points.append(p)
        if len(node.points) > self.capacity and node.depth < self.max_depth:
            node.subdivide()
            old = node.points
            node.points = []
            for pt in old:
                self._insert_node(node.children[node._octant_for(pt)], pt)

    def delete(self, p: Point3D) -> bool:
        if not self.root.bounds.contains(p):
            return False
        ok = self._delete_node(self.root, p)
        if ok:
            self._size -= 1
        return ok

    def _delete_node(self, node: _OctreeNode, p: Point3D) -> bool:
        if node.children is None:
            for i, pt in enumerate(node.points):
                if pt == p:
                    node.points.pop(i)
                    return True
            return False
        deleted = self._delete_node(node.children[node._octant_for(p)], p)
        if deleted and all(ch.children is None and not ch.points for ch in node.children):
            node.children = None
        return deleted

    def query_aabb(self, box: AABB) -> List[Point3D]:
        out: List[Point3D] = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            if not node.bounds.intersects(box):
                continue
            if node.children is None:
                for p in node.points:
                    if box.contains(p):
                        out.append(p)
            else:
                stack.extend(node.children)
        return out

    def query_sphere(self, cx: float, cy: float, cz: float, radius: float) -> List[Point3D]:
        if radius < 0:
            return []
        r2 = radius * radius
        out: List[Point3D] = []
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node.bounds.min_dist_sq(cx, cy, cz) > r2:
                continue
            if node.children is None:
                for p in node.points:
                    d2 = (p.x - cx) ** 2 + (p.y - cy) ** 2 + (p.z - cz) ** 2
                    if d2 <= r2:
                        out.append(p)
            else:
                stack.extend(node.children)
        return out

    def knn(self, qx: float, qy: float, qz: float, k: int) -> List[Tuple[float, Point3D]]:
        if k <= 0 or self._size == 0:
            return []
        # Best-first branch-and-bound min-heap over (dist_sq, tie_id, is_point, obj)
        counter = 0
        pq: List[Tuple[float, int, bool, Any]] = [(self.root.bounds.min_dist_sq(qx, qy, qz), counter, False, self.root)]
        result: List[Tuple[float, Point3D]] = []
        while pq and len(result) < k:
            d2, _, is_pt, obj = heapq.heappop(pq)
            if is_pt:
                result.append((math.sqrt(d2), obj))
            else:
                node: _OctreeNode = obj
                if node.children is None:
                    for p in node.points:
                        counter += 1
                        pd2 = (p.x - qx) ** 2 + (p.y - qy) ** 2 + (p.z - qz) ** 2
                        heapq.heappush(pq, (pd2, counter, True, p))
                else:
                    for ch in node.children:
                        counter += 1
                        heapq.heappush(pq, (ch.bounds.min_dist_sq(qx, qy, qz), counter, False, ch))
        return result


def run_self_test():
    # Validate AABB guardrails
    try:
        AABB(10.0, 0.0, 0.0, 5.0, 5.0, 5.0)
        raise AssertionError("Expected ValueError for min_x > max_x")
    except ValueError:
        pass
    try:
        AABB(0.0, 0.0, 0.0, float("nan"), 1.0, 1.0)
        raise AssertionError("Expected ValueError for NaN bound")
    except ValueError:
        pass

    rng = random.Random(20270102)
    bounds = AABB(0.0, 0.0, 0.0, 100.0, 100.0, 100.0)

    # Empty tree and edge k queries
    empty_tree = Octree3D(bounds, capacity=2, max_depth=8)
    assert empty_tree.knn(50.0, 50.0, 50.0, 5) == []
    assert empty_tree.query_sphere(50.0, 50.0, 50.0, -1.0) == []

    # Collapse empty internal nodes after deleting all points
    collapse_pts = [Point3D(10.0 + i, 10.0 + i, 10.0 + i, i) for i in range(6)]
    for cp in collapse_pts:
        assert empty_tree.insert(cp)
    assert empty_tree.root.children is not None
    for cp in collapse_pts:
        assert empty_tree.delete(cp)
    assert len(empty_tree) == 0 and empty_tree.root.children is None

    tree = Octree3D(bounds, capacity=8, max_depth=12)
    pts = [Point3D(rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100), i) for i in range(2000)]
    # Add 12 coincident points on the exact split-plane (50.0, 50.0, 50.0)
    for j in range(12):
        pts.append(Point3D(50.0, 50.0, 50.0, 10000 + j))
    for p in pts:
        assert tree.insert(p)
    assert len(tree) == len(pts)

    # Exact AABB check (including split-plane boundary box)
    qbox = AABB(20.0, 30.0, 40.0, 50.0, 50.0, 65.0)
    got_box = {p.payload for p in tree.query_aabb(qbox)}
    exp_box = {p.payload for p in pts if qbox.contains(p)}
    assert got_box == exp_box, f"AABB mismatch: {len(got_box)} vs {len(exp_box)}"

    # Exact sphere check
    got_sph = {p.payload for p in tree.query_sphere(50.0, 50.0, 50.0, 12.5)}
    exp_sph = {p.payload for p in pts if (p.x - 50) ** 2 + (p.y - 50) ** 2 + (p.z - 50) ** 2 <= 12.5 ** 2}
    assert got_sph == exp_sph, f"Sphere mismatch: {len(got_sph)} vs {len(exp_sph)}"

    # Exact k-NN check across 20 queries + k=0 and k>len edge cases
    assert tree.knn(50.0, 50.0, 50.0, 0) == []
    assert len(tree.knn(50.0, 50.0, 50.0, len(pts) + 10)) == len(pts)
    for _ in range(20):
        qx, qy, qz = rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)
        got_k = tree.knn(qx, qy, qz, 7)
        exp_k = sorted(
            (math.sqrt((p.x - qx) ** 2 + (p.y - qy) ** 2 + (p.z - qz) ** 2), p.payload)
            for p in pts
        )[:7]
        assert len(got_k) == 7
        for (gd, _), (ed, _) in zip(got_k, exp_k):
            assert abs(gd - ed) < 1e-9, f"k-NN distance mismatch {gd} vs {ed}"

    # Delete test + post-delete query consistency
    target = pts[0]
    assert tree.delete(target)
    assert not tree.delete(target)
    assert len(tree) == len(pts) - 1
    post_del_hit = tree.query_sphere(target.x, target.y, target.z, 1e-9)
    assert target not in post_del_hit

    # Speedup benchmark: 100 sphere queries (radius=5) vs brute-force
    queries = [(rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(100)]
    t0 = time.perf_counter()
    for qx, qy, qz in queries:
        tree.query_sphere(qx, qy, qz, 5.0)
    t_oct = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    for qx, qy, qz in queries:
        _ = [p for p in pts[1:] if (p.x - qx) ** 2 + (p.y - qy) ** 2 + (p.z - qz) ** 2 <= 25.0]
    t_bf = (time.perf_counter() - t1) * 1000.0
    print(f"OCTREE3D SELF-TEST PASS (N={len(pts)}, sphere100: octree={t_oct:.2f}ms vs brute={t_bf:.2f}ms, speedup={t_bf/max(t_oct,1e-6):.2f}x)")


if __name__ == "__main__":
    run_self_test()
