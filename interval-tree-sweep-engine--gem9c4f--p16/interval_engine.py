#!/usr/bin/env python3
"""From-Scratch Augmented AVL Interval Tree (O(log n + k)) + O(n log n) Line-Sweep Engine."""
import argparse
import json
import math
import random
import sys
import time
from typing import List, Optional, Tuple


class _Node:
    __slots__ = ("lo", "hi", "val", "max_hi", "height", "left", "right")

    def __init__(self, lo: float, hi: float, val: int):
        self.lo = lo
        self.hi = hi
        self.val = val
        self.max_hi = hi
        self.height = 1
        self.left: Optional["_Node"] = None
        self.right: Optional["_Node"] = None


class AVLIntervalTree:
    """Balanced Augmented Interval Tree supporting O(log n) insert and O(log n + k) overlap/stabbing queries."""

    def __init__(self):
        self.root: Optional[_Node] = None
        self.size = 0

    @staticmethod
    def _h(n: Optional[_Node]) -> int:
        return n.height if n else 0

    @classmethod
    def _update(cls, n: _Node) -> None:
        hl, hr = cls._h(n.left), cls._h(n.right)
        n.height = 1 + (hl if hl > hr else hr)
        m = n.hi
        if n.left and n.left.max_hi > m:
            m = n.left.max_hi
        if n.right and n.right.max_hi > m:
            m = n.right.max_hi
        n.max_hi = m

    @classmethod
    def _rot_right(cls, y: _Node) -> _Node:
        x = y.left
        assert x is not None
        t2 = x.right
        x.right = y
        y.left = t2
        cls._update(y)
        cls._update(x)
        return x

    @classmethod
    def _rot_left(cls, x: _Node) -> _Node:
        y = x.right
        assert y is not None
        t2 = y.left
        y.left = x
        x.right = t2
        cls._update(x)
        cls._update(y)
        return y

    def insert(self, lo: float, hi: float, val: int = 0) -> None:
        if math.isnan(lo) or math.isnan(hi) or lo > hi:
            raise ValueError(f"Invalid interval [{lo}, {hi}]")
        self.root = self._insert(self.root, lo, hi, val)
        self.size += 1

    def _insert(self, node: Optional[_Node], lo: float, hi: float, val: int) -> _Node:
        if node is None:
            return _Node(lo, hi, val)
        if (lo, hi, val) < (node.lo, node.hi, node.val):
            node.left = self._insert(node.left, lo, hi, val)
        else:
            node.right = self._insert(node.right, lo, hi, val)
        self._update(node)
        bf = self._h(node.left) - self._h(node.right)
        if bf > 1:
            assert node.left is not None
            if self._h(node.left.left) < self._h(node.left.right):
                node.left = self._rot_left(node.left)
            return self._rot_right(node)
        if bf < -1:
            assert node.right is not None
            if self._h(node.right.right) < self._h(node.right.left):
                node.right = self._rot_right(node.right)
            return self._rot_left(node)
        return node

    def query_overlap(self, qlo: float, qhi: float) -> List[Tuple[float, float, int]]:
        """Return all closed intervals [lo, hi] overlapping [qlo, qhi]."""
        res: List[Tuple[float, float, int]] = []
        stack: List[Optional[_Node]] = [self.root]
        while stack:
            n = stack.pop()
            if n is None or n.max_hi < qlo:
                continue
            if n.lo <= qhi and n.hi >= qlo:
                res.append((n.lo, n.hi, n.val))
            if n.left is not None and n.left.max_hi >= qlo:
                stack.append(n.left)
            if n.right is not None and n.lo <= qhi:
                stack.append(n.right)
        return res

    def stab(self, point: float) -> List[Tuple[float, float, int]]:
        return self.query_overlap(point, point)


def merge_intervals(intervals: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not intervals:
        return []
    srt = sorted(intervals)
    out = [srt[0]]
    for lo, hi in srt[1:]:
        plo, phi = out[-1]
        if lo <= phi:
            out[-1] = (plo, max(phi, hi))
        else:
            out.append((lo, hi))
    return out


def max_overlap_depth(intervals: List[Tuple[float, float]]) -> Tuple[int, float]:
    """O(n log n) sweep-line peak concurrency for closed intervals [lo, hi]."""
    if not intervals:
        return 0, 0.0
    events = []
    for lo, hi in intervals:
        events.append((lo, 0))   # start before end for closed intervals
        events.append((hi, 1))
    events.sort()
    cur = best = 0
    best_x = 0.0
    for x, kind in events:
        if kind == 0:
            cur += 1
            if cur > best:
                best = cur
                best_x = x
        else:
            cur -= 1
    return best, best_x


def run_self_tests() -> int:
    # V3 guard test: NaN endpoints must raise ValueError
    t_guard = AVLIntervalTree()
    for bad_pair in [(float("nan"), 1.0), (0.0, float("nan")), (5.0, 2.0)]:
        try:
            t_guard.insert(*bad_pair)
            raise AssertionError(f"Expected ValueError for {bad_pair}")
        except ValueError:
            pass

    # V3 merge_intervals & negative/float sweep-line tests
    assert merge_intervals([]) == []
    assert merge_intervals([(1.0, 3.0), (2.0, 6.0), (6.0, 8.0), (10.0, 12.0)]) == [(1.0, 8.0), (10.0, 12.0)]
    d_neg, x_neg = max_overlap_depth([(-5.5, -1.0), (-3.2, 0.5), (-3.2, -2.0)])
    assert d_neg == 3 and abs(x_neg - (-3.2)) < 1e-9, f"Float/neg depth failed: {(d_neg, x_neg)}"

    rng = random.Random(20261230)
    for _ in range(200):
        tree = AVLIntervalTree()
        ivs = []
        n = rng.randint(1, 50)
        for idx in range(n):
            a = rng.randint(0, 100)
            b = a + rng.randint(0, 25)
            tree.insert(a, b, idx)
            ivs.append((a, b, idx))
        for _ in range(10):
            qa = rng.randint(0, 100)
            qb = qa + rng.randint(0, 20)
            got = sorted(tree.query_overlap(qa, qb))
            exp = sorted([x for x in ivs if x[0] <= qb and x[1] >= qa])
            assert got == exp, f"Overlap mismatch: {got} vs {exp}"
        pairs = [(a, b) for a, b, _ in ivs]
        depth, bx = max_overlap_depth(pairs)
        naive_depth = max(sum(1 for a, b in pairs if a <= x <= b) for x in range(126))
        assert depth == naive_depth, f"Depth mismatch: {depth} vs {naive_depth}"
        merged = merge_intervals(pairs)
        # Verify merged intervals cover identical integer points and are disjoint/sorted
        for k in range(len(merged) - 1):
            assert merged[k][1] < merged[k + 1][0], f"Merged overlap: {merged}"
        orig_pts = {x for a, b in pairs for x in range(a, b + 1)}
        merg_pts = {x for a, b in merged for x in range(a, b + 1)}
        assert orig_pts == merg_pts, "merge_intervals coverage mismatch"

    # 20,000-interval benchmark
    t0 = time.perf_counter()
    big = AVLIntervalTree()
    for i in range(20000):
        a = rng.uniform(0.0, 100000.0)
        big.insert(a, a + rng.uniform(1.0, 50.0), i)
    build_ms = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    hits = sum(len(big.stab(rng.uniform(0.0, 100000.0))) for _ in range(500))
    query_ms = (time.perf_counter() - t1) * 1000.0
    print(json.dumps({
        "fuzz_trials": 200,
        "tree_height_20k": big.root.height if big.root else 0,
        "bench_20k_insert_ms": round(build_ms, 2),
        "bench_500_stab_queries_ms": round(query_ms, 2),
        "total_hits": hits,
        "status": "PASS",
    }, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Augmented AVL Interval Tree + Line-Sweep Engine.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return run_self_tests()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
