#!/usr/bin/env python3
"""Zip Tree Randomized Binary Search Tree Engine (Tarjan, Levy & Timmel 2019).

Implements insert, delete, search, range_query, height, and strict invariant
verification (BST key ordering + heap rank ordering: left.rank < node.rank
and right.rank <= node.rank), plus a 3,000-step differential fuzz test and
2,000-key sequential benchmark.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Any, List, Optional, Tuple


@dataclass
class Node:
    key: Any
    value: Any
    rank: int
    left: Optional["Node"] = None
    right: Optional["Node"] = None


class ZipTree:
    """Tarjan-Levy-Timmel (2019) Zip Tree with geometric(1/2) ranks."""

    def __init__(self, seed: int = 42) -> None:
        self.root: Optional[Node] = None
        self._rng = random.Random(seed)
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def _random_rank(self) -> int:
        r = 0
        while self._rng.getrandbits(1):
            r += 1
        return r

    def search(self, key: Any) -> Optional[Any]:
        cur = self.root
        while cur is not None:
            if key == cur.key:
                return cur.value
            cur = cur.left if key < cur.key else cur.right
        return None

    def _unzip(self, root: Optional[Node], key: Any) -> Tuple[Optional[Node], Optional[Node]]:
        """Split subtree rooted at `root` into (all keys < key, all keys > key)."""
        left_head = Node(None, None, -1)
        right_head = Node(None, None, -1)
        l_tail, r_tail = left_head, right_head
        cur = root
        while cur is not None:
            if cur.key < key:
                l_tail.right = cur
                l_tail = cur
                cur = cur.right
            else:
                r_tail.left = cur
                r_tail = cur
                cur = cur.left
        l_tail.right = None
        r_tail.left = None
        return left_head.right, right_head.left

    def _zip(self, x: Optional[Node], y: Optional[Node]) -> Optional[Node]:
        """Merge two subtrees where all keys in x < all keys in y."""
        if x is None:
            return y
        if y is None:
            return x
        # Strict tie-breaking: left child rank < parent rank, right child rank <= parent rank
        # So if x.rank >= y.rank, x becomes root (its right child y has rank <= x.rank).
        # If x.rank < y.rank, y becomes root (its left child x has rank < y.rank).
        if x.rank < y.rank:
            root = y
            cur_y = y.left
            cur_x = x
            attach_left = True
            prev = root
        else:
            root = x
            cur_x = x.right
            cur_y = y
            attach_left = False
            prev = root

        while cur_x is not None and cur_y is not None:
            if cur_x.rank < cur_y.rank:
                if attach_left:
                    prev.left = cur_y
                else:
                    prev.right = cur_y
                prev = cur_y
                cur_y = cur_y.left
                attach_left = True
            else:
                if attach_left:
                    prev.left = cur_x
                else:
                    prev.right = cur_x
                prev = cur_x
                cur_x = cur_x.right
                attach_left = False

        rem = cur_x if cur_x is not None else cur_y
        if attach_left:
            prev.left = rem
        else:
            prev.right = rem
        return root

    def insert(self, key: Any, value: Any = True) -> None:
        # Update in place if key already exists
        cur = self.root
        while cur is not None:
            if key == cur.key:
                cur.value = value
                return
            cur = cur.left if key < cur.key else cur.right

        rank = self._random_rank()
        node = Node(key=key, value=value, rank=rank)
        self._size += 1

        # Find insertion position: descend while cur.rank > rank,
        # or (cur.rank == rank and cur.key < key) [since right child may have equal rank, left must be strictly smaller]
        prev: Optional[Node] = None
        cur = self.root
        while cur is not None and (cur.rank > rank or (cur.rank == rank and cur.key < key)):
            prev = cur
            cur = cur.left if key < cur.key else cur.right

        node.left, node.right = self._unzip(cur, key)
        if prev is None:
            self.root = node
        elif key < prev.key:
            prev.left = node
        else:
            prev.right = node

    def delete(self, key: Any) -> bool:
        prev: Optional[Node] = None
        cur = self.root
        while cur is not None and cur.key != key:
            prev = cur
            cur = cur.left if key < cur.key else cur.right
        if cur is None:
            return False
        merged = self._zip(cur.left, cur.right)
        if prev is None:
            self.root = merged
        elif key < prev.key:
            prev.left = merged
        else:
            prev.right = merged
        self._size -= 1
        return True

    def range_query(self, lo: Any, hi: Any) -> List[Tuple[Any, Any]]:
        out: List[Tuple[Any, Any]] = []
        def _walk(n: Optional[Node]) -> None:
            if n is None:
                return
            if n.key > lo:
                _walk(n.left)
            if lo <= n.key <= hi:
                out.append((n.key, n.value))
            if n.key < hi:
                _walk(n.right)
        _walk(self.root)
        return out

    def height(self) -> int:
        def _h(n: Optional[Node]) -> int:
            return 0 if n is None else 1 + max(_h(n.left), _h(n.right))
        return _h(self.root)

    def assert_invariants(self) -> None:
        count = 0
        def _check(n: Optional[Node], lo: Any, hi: Any) -> None:
            nonlocal count
            if n is None:
                return
            count += 1
            if lo is not None:
                assert n.key > lo, f"BST violation: {n.key} <= {lo}"
            if hi is not None:
                assert n.key < hi, f"BST violation: {n.key} >= {hi}"
            if n.left is not None:
                assert n.left.rank < n.rank, f"Left rank invariant violated: {n.left.rank} >= {n.rank}"
                _check(n.left, lo, n.key)
            if n.right is not None:
                assert n.right.rank <= n.rank, f"Right rank invariant violated: {n.right.rank} > {n.rank}"
                _check(n.right, n.key, hi)
        _check(self.root, None, None)
        assert count == self._size, f"Size mismatch: counted {count} != {self._size}"


def run_tests() -> None:
    # 1. 3,000-step differential fuzz test against Python dict
    zt = ZipTree(seed=20261231)
    ref: dict[int, int] = {}
    rng = random.Random(999)
    for step in range(3000):
        op = rng.random()
        k = rng.randint(0, 400)
        if op < 0.55:
            v = step
            zt.insert(k, v)
            ref[k] = v
        elif op < 0.85:
            r1 = zt.delete(k)
            r2 = ref.pop(k, None) is not None
            assert r1 == r2, f"Delete mismatch at step {step} key {k}"
        else:
            assert zt.search(k) == ref.get(k), f"Search mismatch at step {step} key {k}"
        if step % 150 == 0:
            zt.assert_invariants()
    zt.assert_invariants()
    assert len(zt) == len(ref)
    for k, v in ref.items():
        assert zt.search(k) == v
    rq = zt.range_query(50, 150)
    expected_rq = sorted((k, v) for k, v in ref.items() if 50 <= k <= 150)
    assert rq == expected_rq, "Range query mismatch"

    # 2. 2,000-key sequential insert/delete benchmark (worst case for unbalanced BST)
    zt2 = ZipTree(seed=777)
    t0 = time.perf_counter()
    for i in range(2000):
        zt2.insert(i, i * 2)
    t_ins = (time.perf_counter() - t0) * 1000
    h_seq = zt2.height()
    zt2.assert_invariants()
    assert h_seq <= 40, f"Unexpectedly tall ZipTree on 2000 sequential keys: height={h_seq}"
    t1 = time.perf_counter()
    for i in range(0, 2000, 2):
        assert zt2.delete(i)
    t_del = (time.perf_counter() - t1) * 1000
    zt2.assert_invariants()
    assert len(zt2) == 1000
    print(f"ZIP-TREE PASS: fuzz_final_len={len(zt)}, seq2000_height={h_seq}, ins_ms={t_ins:.2f}, del1000_ms={t_del:.2f}")


if __name__ == "__main__":
    run_tests()
