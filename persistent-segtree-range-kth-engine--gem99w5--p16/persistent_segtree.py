#!/usr/bin/env python3
"""
P16: Persistent Segment Tree (主席树) — Versioned Range Sum & Static Range K-th Smallest Engine
Batch: 20270102-gem-99w5 (gem99w5)
"""
import argparse
import bisect
import random
import sys
import time
from dataclasses import dataclass
from typing import List, Optional


@dataclass(slots=True)
class Node:
    val: int = 0
    left: Optional["Node"] = None
    right: Optional["Node"] = None


class PersistentSegTree:
    """Path-copying persistent segment tree with O(log N) versioned point updates and range queries."""

    def __init__(self, n: int):
        if n <= 0:
            raise ValueError("n must be positive")
        self.n = n
        self.roots: List[Node] = [self._build_zero(0, n - 1)]

    def _build_zero(self, lo: int, hi: int) -> Node:
        if lo == hi:
            return Node(0)
        mid = (lo + hi) // 2
        return Node(0, self._build_zero(lo, mid), self._build_zero(mid + 1, hi))

    def _update(self, prev: Node, lo: int, hi: int, idx: int, delta: int) -> Node:
        if lo == hi:
            return Node(prev.val + delta)
        mid = (lo + hi) // 2
        if idx <= mid:
            nl = self._update(prev.left, lo, mid, idx, delta)
            return Node(nl.val + prev.right.val, nl, prev.right)
        nr = self._update(prev.right, mid + 1, hi, idx, delta)
        return Node(prev.left.val + nr.val, prev.left, nr)

    def add_version(self, base_ver: int, idx: int, delta: int) -> int:
        if not (0 <= base_ver < len(self.roots)):
            raise IndexError(f"Invalid version {base_ver}")
        if not (0 <= idx < self.n):
            raise IndexError(f"Index {idx} out of range [0, {self.n})")
        new_root = self._update(self.roots[base_ver], 0, self.n - 1, idx, delta)
        self.roots.append(new_root)
        return len(self.roots) - 1

    def _query_sum(self, node: Node, lo: int, hi: int, ql: int, qr: int) -> int:
        if qr < lo or hi < ql:
            return 0
        if ql <= lo and hi <= qr:
            return node.val
        mid = (lo + hi) // 2
        return self._query_sum(node.left, lo, mid, ql, qr) + self._query_sum(node.right, mid + 1, hi, ql, qr)

    def range_sum(self, ver: int, ql: int, qr: int) -> int:
        if not (0 <= ver < len(self.roots)):
            raise IndexError(f"Invalid version {ver}")
        if ql < 0 or qr >= self.n or ql > qr:
            raise ValueError(f"Invalid query range [{ql}, {qr}]")
        return self._query_sum(self.roots[ver], 0, self.n - 1, ql, qr)

    @staticmethod
    def _kth_diff(u: Node, v: Node, lo: int, hi: int, k: int) -> int:
        while lo < hi:
            mid = (lo + hi) // 2
            left_cnt = v.left.val - u.left.val
            if k <= left_cnt:
                u, v, hi = u.left, v.left, mid
            else:
                k -= left_cnt
                u, v, lo = u.right, v.right, mid + 1
        return lo


class StaticRangeKth:
    """Chairman Tree (主席树) for O(log N) static range k-th smallest queries."""

    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("arr must be non-empty")
        self.arr = list(arr)
        self.coords = sorted(set(arr))
        self.tree = PersistentSegTree(len(self.coords))
        for x in arr:
            rank = bisect.bisect_left(self.coords, x)
            self.tree.add_version(len(self.tree.roots) - 1, rank, 1)

    def kth(self, left: int, right: int, k: int) -> int:
        """1-indexed k-th smallest element in arr[left..right] (0-indexed inclusive)."""
        n = len(self.arr)
        if not (0 <= left <= right < n):
            raise ValueError("Invalid [left, right] bounds")
        if not (1 <= k <= (right - left + 1)):
            raise ValueError("k out of range")
        u = self.tree.roots[left]
        v = self.tree.roots[right + 1]
        idx = PersistentSegTree._kth_diff(u, v, 0, len(self.coords) - 1, k)
        return self.coords[idx]


def self_test() -> int:
    rng = random.Random(20270102)
    # 1. Versioned point-update & historical range-sum differential fuzz (1,000 steps)
    n = 64
    pst = PersistentSegTree(n)
    hist = [[0] * n]
    for _ in range(1000):
        bv = rng.randrange(len(hist))
        idx = rng.randrange(n)
        delta = rng.randint(-50, 50)
        nv = pst.add_version(bv, idx, delta)
        snap = list(hist[bv])
        snap[idx] += delta
        hist.append(snap)
        assert nv == len(hist) - 1
        qv = rng.randrange(len(hist))
        ql = rng.randrange(n)
        qr = rng.randint(ql, n - 1)
        assert pst.range_sum(qv, ql, qr) == sum(hist[qv][ql:qr + 1])

    # 2. Static range k-th smallest differential fuzz (1,000 queries)
    arr = [rng.randint(-500, 500) for _ in range(200)]
    rk = StaticRangeKth(arr)
    for _ in range(1000):
        l = rng.randrange(len(arr))
        r = rng.randint(l, len(arr) - 1)
        k = rng.randint(1, r - l + 1)
        got = rk.kth(l, r, k)
        exp = sorted(arr[l:r + 1])[k - 1]
        assert got == exp, f"Mismatch on [{l},{r}] k={k}: got {got} != {exp}"

    # 3. Micro-benchmark: build + 5,000 k-th queries on N=2,000
    big = [rng.randint(0, 100000) for _ in range(2000)]
    t0 = time.perf_counter()
    rk_big = StaticRangeKth(big)
    t_build = (time.perf_counter() - t0) * 1000.0
    t1 = time.perf_counter()
    acc = 0
    for _ in range(5000):
        l = rng.randrange(1500)
        r = rng.randint(l + 10, 1999)
        acc ^= rk_big.kth(l, r, (r - l) // 2 + 1)
    t_query = (time.perf_counter() - t1) * 1000.0
    print(f"PERSISTENT SEGTREE SELF-TEST PASS: fuzz=2000 steps, build_2k_ms={t_build:.2f}, query_5k_ms={t_query:.2f}, checksum={acc}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Persistent Segment Tree Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    sys.exit(self_test())
