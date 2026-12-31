#!/usr/bin/env python3
"""Leftist Heap Meldable Priority Queue Engine (Crane 1972 / Knuth TAOCP Vol. 3).

Implements O(log n) merge/meld, insert, extract_min, O(1) find_min, and strict
null-path-length (NPL) + min-heap invariant verification, plus a 3,000-step
differential fuzz test against Python heapq and a 2,000-key meld benchmark.
"""
from __future__ import annotations

import heapq
import random
import time
from dataclasses import dataclass
from typing import Any, Optional, Tuple


@dataclass
class Node:
    key: Any
    value: Any
    npl: int = 0
    left: Optional["Node"] = None
    right: Optional["Node"] = None


def _npl(node: Optional[Node]) -> int:
    return -1 if node is None else node.npl


def merge_nodes(h1: Optional[Node], h2: Optional[Node]) -> Optional[Node]:
    if h1 is None:
        return h2
    if h2 is None:
        return h1
    if h2.key < h1.key:
        h1, h2 = h2, h1
    h1.right = merge_nodes(h1.right, h2)
    if _npl(h1.left) < _npl(h1.right):
        h1.left, h1.right = h1.right, h1.left
    h1.npl = _npl(h1.right) + 1
    return h1


class LeftistHeap:
    def __init__(self) -> None:
        self.root: Optional[Node] = None
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: Any, value: Any = None) -> None:
        self.root = merge_nodes(self.root, Node(key=key, value=value, npl=0))
        self._size += 1

    def find_min(self) -> Optional[Tuple[Any, Any]]:
        return None if self.root is None else (self.root.key, self.root.value)

    def extract_min(self) -> Optional[Tuple[Any, Any]]:
        if self.root is None:
            return None
        top = self.root
        self.root = merge_nodes(top.left, top.right)
        self._size -= 1
        return (top.key, top.value)

    def meld(self, other: "LeftistHeap") -> None:
        if other is self:
            raise ValueError("Cannot meld a LeftistHeap with itself")
        self.root = merge_nodes(self.root, other.root)
        self._size += other._size
        other.root = None
        other._size = 0

    def assert_invariants(self) -> None:
        counted = 0

        def _check(n: Optional[Node]) -> int:
            nonlocal counted
            if n is None:
                return -1
            counted += 1
            if n.left is not None:
                assert n.key <= n.left.key, f"Heap violation left: {n.key} > {n.left.key}"
            if n.right is not None:
                assert n.key <= n.right.key, f"Heap violation right: {n.key} > {n.right.key}"
            ln = _check(n.left)
            rn = _check(n.right)
            assert ln >= rn, f"Leftist NPL violation: left={ln} < right={rn}"
            assert n.npl == rn + 1, f"Stored NPL mismatch: {n.npl} != {rn + 1}"
            return n.npl

        _check(self.root)
        assert counted == self._size, f"Size mismatch: {counted} != {self._size}"


def run_tests() -> None:
    # 1. 3,000-step differential fuzz test (with periodic multi-heap melds)
    rng = random.Random(20261231)
    lh = LeftistHeap()
    ref: list[Tuple[int, int]] = []
    for step in range(3000):
        op = rng.random()
        if op < 0.55:
            k = rng.randint(0, 1000)
            lh.insert(k, step)
            heapq.heappush(ref, (k, step))
        elif op < 0.85:
            a = lh.extract_min()
            b = heapq.heappop(ref) if ref else None
            if a is None:
                assert b is None
            else:
                assert b is not None and a[0] == b[0], f"Min key mismatch at step {step}: {a} vs {b}"
        else:
            # Meld a 10-element auxiliary heap
            aux = LeftistHeap()
            for j in range(10):
                k = rng.randint(0, 1000)
                aux.insert(k, step * 10 + j)
                heapq.heappush(ref, (k, step * 10 + j))
            lh.meld(aux)
            assert len(aux) == 0
        if step % 150 == 0:
            lh.assert_invariants()
    lh.assert_invariants()
    assert len(lh) == len(ref)
    while ref:
        a = lh.extract_min()
        b = heapq.heappop(ref)
        assert a is not None and a[0] == b[0]
    assert len(lh) == 0

    # 2. 2,000-key meld & drain benchmark
    h_a, h_b = LeftistHeap(), LeftistHeap()
    t0 = time.perf_counter()
    for i in range(1000):
        h_a.insert(rng.randint(0, 100_000), i)
        h_b.insert(rng.randint(0, 100_000), i)
    h_a.meld(h_b)
    t_build_meld = (time.perf_counter() - t0) * 1000
    h_a.assert_invariants()
    t1 = time.perf_counter()
    prev = -1
    for _ in range(2000):
        item = h_a.extract_min()
        assert item is not None and item[0] >= prev
        prev = item[0]
    t_drain = (time.perf_counter() - t1) * 1000
    print(f"LEFTIST-HEAP PASS: fuzz=3000 steps, build_meld_2000_ms={t_build_meld:.2f}, drain_2000_ms={t_drain:.2f}")


if __name__ == "__main__":
    run_tests()
