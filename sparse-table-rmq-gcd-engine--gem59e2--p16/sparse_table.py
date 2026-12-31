#!/usr/bin/env python3
"""
P16: Sparse Table O(1) Static Range Idempotent Query Engine (min, max, gcd, bitand, bitor)
Batch: 20261231-gem-59e2 (gem59e2)
"""
import argparse
import math
import random
import time
from typing import Callable, Generic, List, Sequence, TypeVar

T = TypeVar("T")


class SparseTable(Generic[T]):
    """O(n log n) build, O(1) query table for any associative idempotent binary op."""

    def __init__(self, data: Sequence[T], op: Callable[[T, T], T] = min):
        if not data:
            raise ValueError("SparseTable requires a non-empty sequence")
        self.n = len(data)
        self.op = op
        self.logs = [0] * (self.n + 1)
        for i in range(2, self.n + 1):
            self.logs[i] = self.logs[i >> 1] + 1
        k_max = self.logs[self.n] + 1
        self.st: List[List[T]] = [list(data)]
        for k in range(1, k_max):
            prev = self.st[k - 1]
            span = 1 << (k - 1)
            limit = self.n - (1 << k) + 1
            self.st.append([op(prev[i], prev[i + span]) for i in range(limit)])

    def query(self, left: int, right: int) -> T:
        """Inclusive range query [left, right] in O(1)."""
        if left < 0 or right >= self.n or left > right:
            raise IndexError(f"Invalid range [{left}, {right}] for n={self.n}")
        k = self.logs[right - left + 1]
        return self.op(self.st[k][left], self.st[k][right - (1 << k) + 1])


def self_test() -> int:
    rng = random.Random(5916)
    arr = [rng.randint(1, 10000) for _ in range(256)]
    st_min = SparseTable(arr, min)
    st_max = SparseTable(arr, max)
    st_gcd = SparseTable(arr, math.gcd)
    st_and = SparseTable(arr, lambda a, b: a & b)
    st_or = SparseTable(arr, lambda a, b: a | b)

    # 3,000 random differential fuzz queries against brute force
    for _ in range(3000):
        l = rng.randrange(len(arr))
        r = rng.randrange(l, len(arr))
        sl = arr[l:r + 1]
        assert st_min.query(l, r) == min(sl)
        assert st_max.query(l, r) == max(sl)
        g = sl[0]
        ba = bo = sl[0]
        for x in sl[1:]:
            g = math.gcd(g, x); ba &= x; bo |= x
        assert st_gcd.query(l, r) == g
        assert st_and.query(l, r) == ba
        assert st_or.query(l, r) == bo

    # Benchmark: n=4096 build + 50,000 O(1) RMQ queries
    big = [rng.randint(1, 1_000_000) for _ in range(4096)]
    t0 = time.perf_counter()
    st_big = SparseTable(big, min)
    t_build = (time.perf_counter() - t0) * 1000.0
    qs = [(rng.randrange(4096), rng.randrange(4096)) for _ in range(50000)]
    qs = [(a, b) if a <= b else (b, a) for a, b in qs]
    t1 = time.perf_counter()
    chk = 0
    for l, r in qs:
        chk ^= st_big.query(l, r)
    t_query = (time.perf_counter() - t1) * 1000.0
    print(f"SPARSE_TABLE SELF-TEST PASS: fuzz=3000 queries (5 ops), build_4096_ms={t_build:.2f}, query_50k_ms={t_query:.2f}, chk={chk}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    raise SystemExit(self_test())
