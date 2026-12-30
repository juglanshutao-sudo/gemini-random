#!/usr/bin/env python3
"""VP-Tree (Vantage-Point Tree) Exact Metric-Space k-NN Search Engine & Benchmark.

Implements Yianilos (1993) Vantage-Point Tree in Euclidean metric space with
triangle-inequality ball pruning, exactness verification against linear brute-force
scan across multiple dimensions, and pruning-speedup benchmarking.
"""
import argparse
import heapq
import json
import math
import random
import sys
import time


def euclid(a, b) -> float:
    return math.sqrt(sum((x - y) * (x - y) for x, y in zip(a, b)))


class VPNode:
    __slots__ = ("point", "idx", "tau", "inside", "outside")

    def __init__(self, point, idx: int, tau: float = 0.0, inside=None, outside=None):
        self.point = point
        self.idx = idx
        self.tau = tau
        self.inside = inside
        self.outside = outside


class VPTree:
    def __init__(self, points, dist_fn=euclid):
        self.dist_fn = dist_fn
        items = [(p, i) for i, p in enumerate(points)]
        self.size = len(items)
        self.root = self._build(items)

    def _build(self, items):
        if not items:
            return None
        vp_pt, vp_idx = items[0]
        if len(items) == 1:
            return VPNode(vp_pt, vp_idx)
        rest = items[1:]
        dists = [(self.dist_fn(vp_pt, p), p, idx) for p, idx in rest]
        dists.sort(key=lambda x: x[0])
        mid = len(dists) // 2
        tau = dists[mid][0]
        inside_items = [(p, idx) for _, p, idx in dists[:mid]]
        outside_items = [(p, idx) for _, p, idx in dists[mid:]]
        return VPNode(
            vp_pt, vp_idx, tau,
            self._build(inside_items),
            self._build(outside_items),
        )

    def knn(self, query, k: int = 1):
        if self.root is None or k <= 0:
            return [], 0
        # Max-heap via negated distances: (-dist, idx)
        heap = []
        visited = 0

        def search(node):
            nonlocal visited
            if node is None:
                return
            visited += 1
            d = self.dist_fn(query, node.point)
            if len(heap) < k:
                heapq.heappush(heap, (-d, -node.idx))
            elif (d, node.idx) < (-heap[0][0], -heap[0][1]):
                heapq.heapreplace(heap, (-d, -node.idx))
            if node.inside is None and node.outside is None:
                return
            radius = -heap[0][0] if len(heap) == k else float("inf")
            if d < node.tau:
                if d - radius <= node.tau:
                    search(node.inside)
                radius = -heap[0][0] if len(heap) == k else float("inf")
                if d + radius >= node.tau:
                    search(node.outside)
            else:
                if d + radius >= node.tau:
                    search(node.outside)
                radius = -heap[0][0] if len(heap) == k else float("inf")
                if d - radius <= node.tau:
                    search(node.inside)

        search(self.root)
        res = sorted([(-neg_d, idx) for neg_d, idx in heap], key=lambda x: (x[0], x[1]))
        return res, visited


def brute_knn(points, query, k: int = 1):
    if not points or k <= 0:
        return [], 0
    dists = [(euclid(query, p), i) for i, p in enumerate(points)]
    dists.sort(key=lambda x: (x[0], x[1]))
    return dists[:k], len(points)


def run_benchmark(n_points: int = 2000, dim: int = 4, n_queries: int = 40, seed: int = 4816):
    rng = random.Random(seed)
    points = [tuple(rng.uniform(-10.0, 10.0) for _ in range(dim)) for _ in range(n_points)]
    queries = [tuple(rng.uniform(-10.0, 10.0) for _ in range(dim)) for _ in range(n_queries)]

    t0 = time.perf_counter()
    tree = VPTree(points)
    build_ms = (time.perf_counter() - t0) * 1000.0

    out = {"n_points": n_points, "dim": dim, "n_queries": n_queries, "build_ms": round(build_ms, 2), "k_results": {}}
    for k in (1, 5):
        vp_vis = 0
        t_vp = time.perf_counter()
        vp_ans = []
        for q in queries:
            r, v = tree.knn(q, k)
            vp_vis += v
            vp_ans.append(r)
        vp_ms = (time.perf_counter() - t_vp) * 1000.0

        t_bf = time.perf_counter()
        bf_ans = [brute_knn(points, q, k)[0] for q in queries]
        bf_ms = (time.perf_counter() - t_bf) * 1000.0

        for a, b in zip(vp_ans, bf_ans):
            assert len(a) == len(b)
            for (d1, _), (d2, _) in zip(a, b):
                assert abs(d1 - d2) < 1e-12, f"Distance mismatch: {d1} vs {d2}"

        pruned = 1.0 - vp_vis / (n_points * n_queries)
        out["k_results"][str(k)] = {
            "exact_match": True,
            "vp_avg_visited": round(vp_vis / n_queries, 1),
            "bf_avg_visited": float(n_points),
            "pruned_fraction": round(pruned, 4),
            "vp_ms": round(vp_ms, 2),
            "bf_ms": round(bf_ms, 2),
            "speedup": round(bf_ms / max(vp_ms, 1e-6), 2),
        }
    return out


def run_self_test():
    assert VPTree([]).knn((0.0, 0.0), 1) == ([], 0)
    assert VPTree([(1.0, 2.0)]).knn((1.0, 2.0), 0) == ([], 0)
    res = run_benchmark(n_points=1500, dim=4, n_queries=30, seed=4816)
    assert res["k_results"]["1"]["pruned_fraction"] > 0.70, f"Expected >70% pruning for 4D 1-NN, got {res}"
    print("PASS: VP-Tree exact k-NN & pruning benchmark verified:", json.dumps(res, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="VP-Tree Metric-Space k-NN Search Engine")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--benchmark", action="store_true")
    args = ap.parse_args()
    if args.benchmark:
        print(json.dumps(run_benchmark(), ensure_ascii=False, indent=2))
        return 0
    run_self_test()
    return 0


if __name__ == "__main__":
    sys.exit(main())
