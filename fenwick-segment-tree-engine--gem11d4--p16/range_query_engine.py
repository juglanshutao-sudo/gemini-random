#!/usr/bin/env python3
"""Zero-Dependency Fenwick Tree (BIT) & Lazy-Propagation Segment Tree Range-Query Engine."""
from __future__ import annotations

import argparse
import json
import math
import random
import time


class FenwickTree:
    """1-indexed Binary Indexed Tree: O(log n) point update, prefix/range sum, and binary-lifting lower_bound."""

    def __init__(self, values: list[int]) -> None:
        self.n = len(values)
        self.tree = [0] * (self.n + 1)
        for i, v in enumerate(values, 1):
            self.tree[i] += v
            j = i + (i & -i)
            if j <= self.n:
                self.tree[j] += self.tree[i]

    def add(self, idx: int, delta: int) -> None:
        if idx < 0 or idx >= self.n:
            raise IndexError(f"Index {idx} out of range [0, {self.n})")
        i = idx + 1
        while i <= self.n:
            self.tree[i] += delta
            i += i & -i

    def prefix_sum(self, idx: int) -> int:
        if idx < 0:
            return 0
        if idx >= self.n:
            idx = self.n - 1
        s = 0
        i = idx + 1
        while i > 0:
            s += self.tree[i]
            i -= i & -i
        return s

    def range_sum(self, l: int, r: int) -> int:
        if l > r or r < 0 or l >= self.n:
            return 0
        return self.prefix_sum(r) - self.prefix_sum(l - 1)

    def lower_bound(self, target: int) -> int:
        """Smallest 0-based index i with prefix_sum(i) >= target (requires non-negative elements); returns n if none."""
        pos = 0
        acc = 0
        bit = 1 << (self.n.bit_length() - 1) if self.n > 0 else 0
        while bit > 0:
            nxt = pos + bit
            if nxt <= self.n and acc + self.tree[nxt] < target:
                acc += self.tree[nxt]
                pos = nxt
            bit >>= 1
        return pos


class LazySegmentTree:
    """Range-Add, Range-Sum & Range-Min Segment Tree with Lazy Propagation: O(log n) updates & queries."""

    def __init__(self, values: list[int]) -> None:
        self.n = len(values)
        self._sum = [0] * (4 * max(1, self.n))
        self._min = [0] * (4 * max(1, self.n))
        self._lazy = [0] * (4 * max(1, self.n))
        if self.n > 0:
            self._build(1, 0, self.n - 1, values)

    def _build(self, node: int, l: int, r: int, vals: list[int]) -> None:
        if l == r:
            self._sum[node] = vals[l]
            self._min[node] = vals[l]
            return
        mid = (l + r) // 2
        self._build(node * 2, l, mid, vals)
        self._build(node * 2 + 1, mid + 1, r, vals)
        self._pull(node)

    def _apply(self, node: int, l: int, r: int, delta: int) -> None:
        self._sum[node] += delta * (r - l + 1)
        self._min[node] += delta
        self._lazy[node] += delta

    def _push(self, node: int, l: int, r: int) -> None:
        if self._lazy[node] != 0 and l < r:
            mid = (l + r) // 2
            self._apply(node * 2, l, mid, self._lazy[node])
            self._apply(node * 2 + 1, mid + 1, r, self._lazy[node])
            self._lazy[node] = 0

    def _pull(self, node: int) -> None:
        self._sum[node] = self._sum[node * 2] + self._sum[node * 2 + 1]
        self._min[node] = min(self._min[node * 2], self._min[node * 2 + 1])

    def range_add(self, ql: int, qr: int, delta: int) -> None:
        if ql < 0 or qr >= self.n or ql > qr:
            raise IndexError(f"Invalid range [{ql}, {qr}] for n={self.n}")
        self._update(1, 0, self.n - 1, ql, qr, delta)

    def _update(self, node: int, l: int, r: int, ql: int, qr: int, delta: int) -> None:
        if ql <= l and r <= qr:
            self._apply(node, l, r, delta)
            return
        self._push(node, l, r)
        mid = (l + r) // 2
        if ql <= mid:
            self._update(node * 2, l, mid, ql, qr, delta)
        if qr > mid:
            self._update(node * 2 + 1, mid + 1, r, ql, qr, delta)
        self._pull(node)

    def range_sum(self, ql: int, qr: int) -> int:
        if ql < 0 or qr >= self.n or ql > qr:
            raise IndexError(f"Invalid range [{ql}, {qr}] for n={self.n}")
        return self._query_sum(1, 0, self.n - 1, ql, qr)

    def _query_sum(self, node: int, l: int, r: int, ql: int, qr: int) -> int:
        if ql <= l and r <= qr:
            return self._sum[node]
        self._push(node, l, r)
        mid = (l + r) // 2
        ans = 0
        if ql <= mid:
            ans += self._query_sum(node * 2, l, mid, ql, qr)
        if qr > mid:
            ans += self._query_sum(node * 2 + 1, mid + 1, r, ql, qr)
        return int(ans) if ans != math.inf else 0

    def range_min(self, ql: int, qr: int) -> int:
        if ql < 0 or qr >= self.n or ql > qr:
            raise IndexError(f"Invalid range [{ql}, {qr}] for n={self.n}")
        return self._query_min(1, 0, self.n - 1, ql, qr)

    def _query_min(self, node: int, l: int, r: int, ql: int, qr: int) -> int:
        if ql <= l and r <= qr:
            return self._min[node]
        self._push(node, l, r)
        mid = (l + r) // 2
        ans = math.inf
        if ql <= mid:
            ans = min(ans, self._query_min(node * 2, l, mid, ql, qr))
        if qr > mid:
            ans = min(ans, self._query_min(node * 2 + 1, mid + 1, r, ql, qr))
        return int(ans) if ans != math.inf else 0


def self_test() -> int:
    rng = random.Random(2026)
    # 1. Fuzz FenwickTree & LazySegmentTree against naive array across 200 operations
    n = 64
    arr = [rng.randint(1, 20) for _ in range(n)]
    bit = FenwickTree(arr)
    seg = LazySegmentTree(arr)
    naive = arr[:]

    for _ in range(200):
        op = rng.randrange(3)
        if op == 0:
            i, d = rng.randrange(n), rng.randint(1, 10)
            bit.add(i, d)
            seg.range_add(i, i, d)
            naive[i] += d
        elif op == 1:
            l = rng.randrange(n)
            r = rng.randint(l, n - 1)
            assert bit.range_sum(l, r) == sum(naive[l : r + 1])
            assert seg.range_sum(l, r) == sum(naive[l : r + 1])
            assert seg.range_min(l, r) == min(naive[l : r + 1])
        else:
            l = rng.randrange(n)
            r = rng.randint(l, n - 1)
            d = rng.randint(-5, 10)
            seg.range_add(l, r, d)
            for k in range(l, r + 1):
                bit.add(k, d)
                naive[k] += d

    # 2. Verify Fenwick binary-lifting lower_bound on non-negative array
    pos_arr = [rng.randint(1, 10) for _ in range(40)]
    bit2 = FenwickTree(pos_arr)
    tot = sum(pos_arr)
    for t in [1, tot // 3, tot // 2, tot, tot + 5]:
        idx = bit2.lower_bound(t)
        expected = len(pos_arr)
        acc = 0
        for i, v in enumerate(pos_arr):
            acc += v
            if acc >= t:
                expected = i
                break
        assert idx == expected, f"lower_bound({t}): got {idx}, expected {expected}"

    # 3. 100k-op performance benchmark
    big = [1] * 50_000
    t0 = time.perf_counter()
    ft = FenwickTree(big)
    for k in range(50_000):
        ft.add(k, 2)
        _ = ft.range_sum(0, k)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(json.dumps({"status": "PASS", "fuzz_ops": 200, "lower_bound_checks": 5, "bench_100k_bit_ops_ms": round(dt_ms, 2)}, indent=2))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fenwick Tree & Lazy Segment Tree Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    raise SystemExit(self_test())
