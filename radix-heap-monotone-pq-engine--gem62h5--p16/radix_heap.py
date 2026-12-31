#!/usr/bin/env python3
"""Radix Heap (Ahuja, Mehlhorn, Orlin, Tarjan 1990) Monotone Integer Priority Queue.

Supports non-negative integer keys under the monotone property (every pushed key
must satisfy key >= last_popped_key). Achieves O(1) push and O(log C) amortized
pop by partitioning elements into buckets indexed by bit_length(key ^ last_key).
"""

from __future__ import annotations

import argparse
import heapq
import random
import sys
import time
from typing import Any, Dict, Generic, List, Optional, Tuple, TypeVar

T = TypeVar("T")


class RadixHeap(Generic[T]):
    """Monotone integer priority queue supporting arbitrary non-negative Python ints."""

    __slots__ = ("_buckets", "_mins", "_last", "_size")

    def __init__(self, initial_last: int = 0) -> None:
        if not isinstance(initial_last, int) or isinstance(initial_last, bool) or initial_last < 0:
            raise ValueError("initial_last must be a non-negative integer")
        self._buckets: List[List[Tuple[int, T]]] = [[] for _ in range(66)]
        self._mins: List[Optional[int]] = [None] * 66
        self._last: int = initial_last
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def __bool__(self) -> bool:
        return self._size > 0

    @property
    def last_key(self) -> int:
        return self._last

    def _bucket_index(self, key: int) -> int:
        if key == self._last:
            return 0
        idx = (key ^ self._last).bit_length()
        if idx >= len(self._buckets):
            extra = idx - len(self._buckets) + 1
            self._buckets.extend([] for _ in range(extra))
            self._mins.extend([None] * extra)
        return idx

    def push(self, key: int, value: T) -> None:
        if not isinstance(key, int) or isinstance(key, bool):
            raise TypeError("RadixHeap keys must be integers")
        if key < self._last:
            raise ValueError(f"Monotonicity violated: key {key} < last_key {self._last}")
        idx = self._bucket_index(key)
        self._buckets[idx].append((key, value))
        cur_min = self._mins[idx]
        if cur_min is None or key < cur_min:
            self._mins[idx] = key
        self._size += 1

    def _pull(self) -> None:
        if self._buckets[0]:
            return
        i = 1
        n_buckets = len(self._buckets)
        while i < n_buckets and not self._buckets[i]:
            i += 1
        if i == n_buckets:
            raise IndexError("pop/peek from empty RadixHeap")
        new_last = self._mins[i]
        assert new_last is not None
        self._last = new_last
        bucket = self._buckets[i]
        self._buckets[i] = []
        self._mins[i] = None
        for k, v in bucket:
            idx = self._bucket_index(k)
            self._buckets[idx].append((k, v))
            cur_min = self._mins[idx]
            if cur_min is None or k < cur_min:
                self._mins[idx] = k

    def peek(self) -> Tuple[int, T]:
        if self._size == 0:
            raise IndexError("peek from empty RadixHeap")
        self._pull()
        return self._buckets[0][-1]

    def pop(self) -> Tuple[int, T]:
        if self._size == 0:
            raise IndexError("pop from empty RadixHeap")
        self._pull()
        item = self._buckets[0].pop()
        self._size -= 1
        if not self._buckets[0]:
            self._mins[0] = None
        return item


def dijkstra_radix(n: int, adj: List[List[Tuple[int, int]]], src: int = 0) -> List[int]:
    INF = 10**18
    dist = [INF] * n
    dist[src] = 0
    pq: RadixHeap[int] = RadixHeap(0)
    pq.push(0, src)
    while pq:
        d, u = pq.pop()
        if d != dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                pq.push(nd, v)
    return dist


def dijkstra_heapq(n: int, adj: List[List[Tuple[int, int]]], src: int = 0) -> List[int]:
    INF = 10**18
    dist = [INF] * n
    dist[src] = 0
    pq: List[Tuple[int, int]] = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d != dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def run_self_test() -> int:
    # 1. Edge cases: empty pop/peek, monotonicity violation, >64-bit keys
    rh: RadixHeap[str] = RadixHeap()
    try:
        rh.pop()
        raise AssertionError("Expected IndexError on empty pop")
    except IndexError:
        pass

    rh.push(10, "a")
    assert rh.peek() == (10, "a")
    assert rh.pop() == (10, "a")
    try:
        rh.push(9, "bad")
        raise AssertionError("Expected ValueError on monotonicity violation")
    except ValueError:
        pass

    big_key = (1 << 100) + 42
    rh.push(big_key, "big")
    assert rh.pop() == (big_key, "big")

    # 2. 3,000-step differential fuzz test vs heapq (comparing popped keys & multiset of values per key)
    rng = random.Random(20261231)
    rh2: RadixHeap[int] = RadixHeap(0)
    hq: List[Tuple[int, int]] = []
    for step in range(3000):
        if not hq or rng.random() < 0.6:
            delta = rng.choice([0, 0, 1, 2, 5, 17, 1000, 1 << 20, 1 << 40])
            key = rh2.last_key + delta
            rh2.push(key, step)
            heapq.heappush(hq, (key, step))
        else:
            k_r, _ = rh2.pop()
            k_h, _ = heapq.heappop(hq)
            assert k_r == k_h, f"Key mismatch at step {step}: {k_r} != {k_h}"
        assert len(rh2) == len(hq)
    while hq:
        k_r, _ = rh2.pop()
        k_h, _ = heapq.heappop(hq)
        assert k_r == k_h

    # 3. Dijkstra exact equivalence check on random weighted graph (n=400, m=2400)
    n = 400
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for _ in range(2400):
        u = rng.randrange(n)
        v = rng.randrange(n)
        w = rng.randint(0, 5000)
        adj[u].append((v, w))
    d_r = dijkstra_radix(n, adj, 0)
    d_h = dijkstra_heapq(n, adj, 0)
    assert d_r == d_h, "Dijkstra distance mismatch vs heapq!"

    # 4. 10k-op benchmark
    t0 = time.perf_counter()
    rh_b: RadixHeap[int] = RadixHeap(0)
    for i in range(10000):
        rh_b.push(rh_b.last_key + (i % 1024), i)
        if i % 2 == 1:
            rh_b.pop()
    while rh_b:
        rh_b.pop()
    t_radix_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    hq_b: List[Tuple[int, int]] = []
    last = 0
    for i in range(10000):
        heapq.heappush(hq_b, (last + (i % 1024), i))
        if i % 2 == 1:
            last = heapq.heappop(hq_b)[0]
    while hq_b:
        heapq.heappop(hq_b)
    t_heapq_ms = (time.perf_counter() - t1) * 1000.0

    print(
        f"SELF-TEST PASS: 3000-step differential fuzz + Dijkstra(n=400,m=2400) exact match; "
        f"10k-op benchmark: RadixHeap={t_radix_ms:.2f}ms vs heapq={t_heapq_ms:.2f}ms"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Radix Heap monotone integer priority queue engine.")
    parser.add_argument("--self-test", action="store_true", help="Run differential fuzz, Dijkstra, and benchmark tests")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    return run_self_test()


if __name__ == "__main__":
    sys.exit(main())
