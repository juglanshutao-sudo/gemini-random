#!/usr/bin/env python3
"""From-scratch Fenwick Tree (Dual BIT), Lazy Segment Tree (add/assign/sum/min/max), and O(1) Sparse Table RMQ (V2)."""

import json
import math
import random
import time
from typing import List, Optional


class FenwickRangeTree:
    """Dual Binary Indexed Tree supporting O(log n) range-add and range-sum."""

    def __init__(self, arr: List[float]):
        self.n = len(arr)
        self.b1 = [0.0] * (self.n + 2)
        self.b2 = [0.0] * (self.n + 2)
        for i, v in enumerate(arr):
            self.range_add(i, i, v)

    def _add(self, bit: List[float], idx: int, delta: float):
        n = self.n
        while idx <= n:
            bit[idx] += delta
            idx += idx & -idx

    def _sum(self, bit: List[float], idx: int) -> float:
        s = 0.0
        while idx > 0:
            s += bit[idx]
            idx -= idx & -idx
        return s

    def range_add(self, l: int, r: int, delta: float):
        if self.n == 0 or l > r:
            return
        if not (0 <= l <= r < self.n):
            raise IndexError(f"Invalid range [{l}, {r}] for n={self.n}")
        l1, r1 = l + 1, r + 1
        self._add(self.b1, l1, delta)
        self._add(self.b1, r1 + 1, -delta)
        self._add(self.b2, l1, delta * (l1 - 1))
        self._add(self.b2, r1 + 1, -delta * r1)

    def prefix_sum(self, r: int) -> float:
        if r < 0 or self.n == 0:
            return 0.0
        r1 = min(r, self.n - 1) + 1
        return self._sum(self.b1, r1) * r1 - self._sum(self.b2, r1)

    def range_sum(self, l: int, r: int) -> float:
        if self.n == 0 or l > r:
            return 0.0
        if not (0 <= l <= r < self.n):
            raise IndexError(f"Invalid range [{l}, {r}] for n={self.n}")
        return self.prefix_sum(r) - self.prefix_sum(l - 1)


class LazySegmentTree:
    """Segment Tree with lazy propagation for range-add, range-assign, range-sum, range-min, and range-max."""

    def __init__(self, arr: List[float]):
        self.n = len(arr)
        sz = 4 * max(self.n, 1)
        self.tree_sum = [0.0] * sz
        self.tree_min = [math.inf] * sz
        self.tree_max = [-math.inf] * sz
        self.lazy_add = [0.0] * sz
        self.lazy_set: List[Optional[float]] = [None] * sz
        if self.n > 0:
            self._build(1, 0, self.n - 1, arr)

    def _build(self, node: int, l: int, r: int, arr: List[float]):
        if l == r:
            v = float(arr[l])
            self.tree_sum[node] = v
            self.tree_min[node] = v
            self.tree_max[node] = v
            return
        mid = (l + r) // 2
        self._build(2 * node, l, mid, arr)
        self._build(2 * node + 1, mid + 1, r, arr)
        self._pull(node)

    def _pull(self, node: int):
        lc, rc = 2 * node, 2 * node + 1
        self.tree_sum[node] = self.tree_sum[lc] + self.tree_sum[rc]
        self.tree_min[node] = min(self.tree_min[lc], self.tree_min[rc])
        self.tree_max[node] = max(self.tree_max[lc], self.tree_max[rc])

    def _apply_set(self, node: int, length: int, val: float):
        self.tree_sum[node] = val * length
        self.tree_min[node] = val
        self.tree_max[node] = val
        self.lazy_set[node] = val
        self.lazy_add[node] = 0.0

    def _apply_add(self, node: int, length: int, delta: float):
        self.tree_sum[node] += delta * length
        self.tree_min[node] += delta
        self.tree_max[node] += delta
        if self.lazy_set[node] is not None:
            self.lazy_set[node] += delta
        else:
            self.lazy_add[node] += delta

    def _push(self, node: int, l: int, r: int):
        mid = (l + r) // 2
        lc, rc = 2 * node, 2 * node + 1
        if self.lazy_set[node] is not None:
            sv = self.lazy_set[node]
            self._apply_set(lc, mid - l + 1, sv)
            self._apply_set(rc, r - mid, sv)
            self.lazy_set[node] = None
        if self.lazy_add[node] != 0.0:
            av = self.lazy_add[node]
            self._apply_add(lc, mid - l + 1, av)
            self._apply_add(rc, r - mid, av)
            self.lazy_add[node] = 0.0

    def range_add(self, ql: int, qr: int, delta: float):
        if self.n == 0 or ql > qr:
            return
        self._update(1, 0, self.n - 1, ql, qr, delta, is_set=False)

    def range_assign(self, ql: int, qr: int, val: float):
        if self.n == 0 or ql > qr:
            return
        self._update(1, 0, self.n - 1, ql, qr, val, is_set=True)

    def _update(self, node: int, l: int, r: int, ql: int, qr: int, val: float, is_set: bool):
        if ql <= l and r <= qr:
            if is_set:
                self._apply_set(node, r - l + 1, val)
            else:
                self._apply_add(node, r - l + 1, val)
            return
        self._push(node, l, r)
        mid = (l + r) // 2
        if ql <= mid:
            self._update(2 * node, l, mid, ql, qr, val, is_set)
        if qr > mid:
            self._update(2 * node + 1, mid + 1, r, ql, qr, val, is_set)
        self._pull(node)

    def range_sum(self, ql: int, qr: int) -> float:
        if self.n == 0 or ql > qr:
            return 0.0
        return self._qsum(1, 0, self.n - 1, ql, qr)

    def _qsum(self, node: int, l: int, r: int, ql: int, qr: int) -> float:
        if ql <= l and r <= qr:
            return self.tree_sum[node]
        self._push(node, l, r)
        mid = (l + r) // 2
        s = 0.0
        if ql <= mid:
            s += self._qsum(2 * node, l, mid, ql, qr)
        if qr > mid:
            s += self._qsum(2 * node + 1, mid + 1, r, ql, qr)
        return s

    def range_min(self, ql: int, qr: int) -> float:
        if self.n == 0 or ql > qr:
            raise ValueError("Empty or invalid range for range_min.")
        return self._qmin(1, 0, self.n - 1, ql, qr)

    def _qmin(self, node: int, l: int, r: int, ql: int, qr: int) -> float:
        if ql <= l and r <= qr:
            return self.tree_min[node]
        self._push(node, l, r)
        mid = (l + r) // 2
        res = math.inf
        if ql <= mid:
            res = min(res, self._qmin(2 * node, l, mid, ql, qr))
        if qr > mid:
            res = min(res, self._qmin(2 * node + 1, mid + 1, r, ql, qr))
        return res

    def range_max(self, ql: int, qr: int) -> float:
        if self.n == 0 or ql > qr:
            raise ValueError("Empty or invalid range for range_max.")
        return self._qmax(1, 0, self.n - 1, ql, qr)

    def _qmax(self, node: int, l: int, r: int, ql: int, qr: int) -> float:
        if ql <= l and r <= qr:
            return self.tree_max[node]
        self._push(node, l, r)
        mid = (l + r) // 2
        res = -math.inf
        if ql <= mid:
            res = max(res, self._qmax(2 * node, l, mid, ql, qr))
        if qr > mid:
            res = max(res, self._qmax(2 * node + 1, mid + 1, r, ql, qr))
        return res


class SparseTableRMQ:
    """Static O(N log N) build, O(1) idempotent Range Minimum Query."""

    def __init__(self, arr: List[float]):
        n = len(arr)
        self.n = n
        self.logs = [0] * (n + 1)
        for i in range(2, n + 1):
            self.logs[i] = self.logs[i // 2] + 1
        K = self.logs[n] + 1 if n > 0 else 1
        self.st = [list(arr)]
        for k in range(1, K):
            prev = self.st[k - 1]
            span = 1 << (k - 1)
            row = [min(prev[i], prev[i + span]) for i in range(n - (1 << k) + 1)]
            self.st.append(row)

    def range_min(self, l: int, r: int) -> float:
        if self.n == 0 or not (0 <= l <= r < self.n):
            raise ValueError(f"Invalid RMQ range [{l}, {r}] for n={self.n}")
        k = self.logs[r - l + 1]
        return min(self.st[k][l], self.st[k][r - (1 << k) + 1])


def benchmark_cli():
    rng = random.Random(0)
    n = 4000
    arr = [float(rng.randint(-100, 100)) for _ in range(n)]
    ops = [tuple(sorted((rng.randint(0, n - 1), rng.randint(0, n - 1)))) for _ in range(4000)]

    t0 = time.perf_counter()
    bit = FenwickRangeTree(arr)
    for l, r in ops:
        bit.range_add(l, r, 1.0)
        bit.range_sum(l, r)
    bit_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    seg = LazySegmentTree(arr)
    for l, r in ops:
        seg.range_add(l, r, 1.0)
        seg.range_sum(l, r)
    seg_ms = (time.perf_counter() - t0) * 1000.0

    t0 = time.perf_counter()
    st = SparseTableRMQ(arr)
    for l, r in ops:
        st.range_min(l, r)
    st_ms = (time.perf_counter() - t0) * 1000.0

    print(json.dumps({"N": n, "ops": len(ops), "fenwick_ms": round(bit_ms, 2), "lazy_segtree_ms": round(seg_ms, 2), "sparse_table_rmq_ms": round(st_ms, 2)}, indent=2))


if __name__ == "__main__":
    benchmark_cli()
