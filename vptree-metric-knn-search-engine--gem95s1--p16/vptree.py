#!/usr/bin/env python3
"""
P16: Vantage-Point Tree (VP-Tree, Yianilos 1993) Metric-Space Exact k-NN & Radius Engine (V3)
Batch: 20270101-gem-95s1 (gem95s1)
"""
import heapq
import math
import random
import time


def euclidean(a, b):
    if len(a) != len(b):
        raise ValueError(f"Dimension mismatch: {len(a)} vs {len(b)}")
    return math.sqrt(sum((x - y) * (x - y) for x, y in zip(a, b)))


def manhattan(a, b):
    if len(a) != len(b):
        raise ValueError(f"Dimension mismatch: {len(a)} vs {len(b)}")
    return sum(abs(x - y) for x, y in zip(a, b))


class _Node:
    __slots__ = ("point", "idx", "mu", "left", "right")

    def __init__(self, point, idx, mu=0.0, left=None, right=None):
        self.point = point
        self.idx = idx
        self.mu = mu
        self.left = left
        self.right = right


class VPTree:
    """Exact metric-space k-NN & radius search using triangle-inequality pruning."""

    def __init__(self, points, dist_fn=euclidean, seed=42):
        self.dist_fn = dist_fn
        self._rng = random.Random(seed)
        self.last_dist_evals = 0
        items = [(pt, i) for i, pt in enumerate(points)]
        self.root = self._build(items)

    def _build(self, items):
        if not items:
            return None
        if len(items) == 1:
            pt, idx = items[0]
            return _Node(pt, idx)
        vp_pos = self._rng.randrange(len(items))
        items[0], items[vp_pos] = items[vp_pos], items[0]
        vp_pt, vp_idx = items[0]
        rest = items[1:]
        dists = [(self.dist_fn(vp_pt, pt), pt, idx) for pt, idx in rest]
        dists.sort(key=lambda t: t[0])
        mid = len(dists) // 2
        mu = dists[mid][0]
        left_items = [(pt, idx) for _, pt, idx in dists[:mid]]
        right_items = [(pt, idx) for _, pt, idx in dists[mid:]]
        return _Node(vp_pt, vp_idx, mu, self._build(left_items), self._build(right_items))

    def knn(self, query, k: int = 1):
        if k <= 0 or self.root is None:
            self.last_dist_evals = 0
            return []
        heap = []
        evals = 0
        tau = math.inf

        def search(node):
            nonlocal evals, tau
            if node is None:
                return
            d = self.dist_fn(query, node.point)
            evals += 1
            if len(heap) < k:
                heapq.heappush(heap, (-d, -node.idx, node.idx, d))
                if len(heap) == k:
                    tau = -heap[0][0]
            elif d < tau or (d == tau and node.idx < heap[0][2]):
                heapq.heapreplace(heap, (-d, -node.idx, node.idx, d))
                tau = -heap[0][0]

            if node.left is None and node.right is None:
                return
            if d < node.mu:
                if d - tau <= node.mu:
                    search(node.left)
                if d + tau >= node.mu:
                    search(node.right)
            else:
                if d + tau >= node.mu:
                    search(node.right)
                if d - tau <= node.mu:
                    search(node.left)

        search(self.root)
        self.last_dist_evals = evals
        return sorted(((d, idx) for _, _, idx, d in heap), key=lambda x: (x[0], x[1]))

    def radius_search(self, query, radius: float):
        if radius < 0 or self.root is None:
            self.last_dist_evals = 0
            return []
        found = []
        evals = 0

        def search(node):
            nonlocal evals
            if node is None:
                return
            d = self.dist_fn(query, node.point)
            evals += 1
            if d <= radius:
                found.append((d, node.idx))
            if node.left is None and node.right is None:
                return
            if d - radius <= node.mu:
                search(node.left)
            if d + radius >= node.mu:
                search(node.right)

        search(self.root)
        self.last_dist_evals = evals
        found.sort(key=lambda x: (x[0], x[1]))
        return found


def self_test():
    rng = random.Random(2027)
    pts = [[rng.uniform(-10.0, 10.0) for _ in range(3)] for _ in range(400)]
    tree = VPTree(pts, dist_fn=euclidean, seed=95)
    total_evals = 0
    for q_idx in range(300):
        q = [rng.uniform(-10.0, 10.0) for _ in range(3)]
        k = (q_idx % 5) + 1
        got = tree.knn(q, k=k)
        total_evals += tree.last_dist_evals
        ref = sorted(((euclidean(q, p), i) for i, p in enumerate(pts)), key=lambda x: (x[0], x[1]))[:k]
        assert len(got) == len(ref)
        for (d1, i1), (d2, i2) in zip(got, ref):
            assert i1 == i2 and abs(d1 - d2) < 1e-12, f"Mismatch: {got} vs {ref}"

    # Radius search verification vs brute force
    for _ in range(50):
        q = [rng.uniform(-10.0, 10.0) for _ in range(3)]
        rad = rng.uniform(1.5, 5.0)
        got_r = tree.radius_search(q, rad)
        ref_r = sorted(((euclidean(q, p), i) for i, p in enumerate(pts) if euclidean(q, p) <= rad), key=lambda x: (x[0], x[1]))
        assert [i for _, i in got_r] == [i for _, i in ref_r]

    # Edge cases: empty tree, k=0, k>N, 20 duplicate points, dimension mismatch
    empty_tree = VPTree([], dist_fn=euclidean)
    assert empty_tree.knn([0.0, 0.0, 0.0], k=3) == []
    assert empty_tree.radius_search([0.0, 0.0, 0.0], 2.0) == []
    assert tree.knn([0.0, 0.0, 0.0], k=0) == []
    assert len(tree.knn([0.0, 0.0, 0.0], k=500)) == 400
    dup_pts = [[1.0, 2.0, 3.0] for _ in range(20)]
    dup_tree = VPTree(dup_pts, dist_fn=euclidean, seed=95)
    got_dup = dup_tree.knn([1.0, 2.0, 3.0], k=5)
    assert [i for _, i in got_dup] == [0, 1, 2, 3, 4]
    try:
        euclidean([1.0, 2.0], [1.0, 2.0, 3.0])
        raise AssertionError("Expected ValueError on dimension mismatch")
    except ValueError:
        pass

    # Manhattan metric check
    tree_l1 = VPTree(pts[:200], dist_fn=manhattan, seed=95)
    for _ in range(100):
        q = [rng.uniform(-10.0, 10.0) for _ in range(3)]
        got = tree_l1.knn(q, k=3)
        ref = sorted(((manhattan(q, p), i) for i, p in enumerate(pts[:200])), key=lambda x: (x[0], x[1]))[:3]
        assert [i for _, i in got] == [i for _, i in ref]

    t0 = time.perf_counter()
    for _ in range(200):
        tree.knn([rng.uniform(-10.0, 10.0) for _ in range(3)], k=5)
    ms = (time.perf_counter() - t0) * 1000.0
    avg_evals = total_evals / 300.0
    pruning_pct = (1.0 - avg_evals / len(pts)) * 100.0
    assert pruning_pct > 45.0, f"Expected >45% pruning, got {pruning_pct:.1f}%"
    print(f"VPTREE SELF-TEST PASS (V3): queries=450, avg_evals={avg_evals:.1f}/{len(pts)} ({pruning_pct:.1f}% pruned), 200_knn5_ms={ms:.2f}")


if __name__ == "__main__":
    self_test()
