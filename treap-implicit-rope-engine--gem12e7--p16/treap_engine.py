#!/usr/bin/env python3
"""Randomized Treap (Keyed BST) & Implicit Treap Array Engine (P16, V3).

Zero-dependency Python implementation of:
1. Keyed Randomized Treap: O(log n) insert, erase, split, merge, kth-smallest.
2. Implicit Treap: O(log n) insert_at, delete_at, range_sum, and lazy-propagated range_reverse,
   with strict bounds validation preventing silent out-of-range corruption.
"""
from __future__ import annotations

import argparse
import json
import random
import time


class TreapNode:
    __slots__ = ("key", "prio", "size", "left", "right")

    def __init__(self, key: int, prio: int):
        self.key = key
        self.prio = prio
        self.size = 1
        self.left: TreapNode | None = None
        self.right: TreapNode | None = None


def _sz(n: TreapNode | None) -> int:
    return n.size if n else 0


def _pull(n: TreapNode) -> None:
    n.size = 1 + _sz(n.left) + _sz(n.right)


def split_key(root: TreapNode | None, key: int) -> tuple[TreapNode | None, TreapNode | None]:
    if root is None:
        return None, None
    if root.key < key:
        l, r = split_key(root.right, key)
        root.right = l
        _pull(root)
        return root, r
    l, r = split_key(root.left, key)
    root.left = r
    _pull(root)
    return l, root


def merge_key(a: TreapNode | None, b: TreapNode | None) -> TreapNode | None:
    if a is None or b is None:
        return a or b
    if a.prio > b.prio:
        a.right = merge_key(a.right, b)
        _pull(a)
        return a
    b.left = merge_key(a, b.left)
    _pull(b)
    return b


class KeyedTreap:
    def __init__(self, seed: int = 42):
        self.root: TreapNode | None = None
        self._rng = random.Random(seed)

    def insert(self, key: int) -> None:
        l, r = split_key(self.root, key)
        node = TreapNode(key, self._rng.getrandbits(64))
        self.root = merge_key(merge_key(l, node), r)

    def erase_one(self, key: int) -> bool:
        l, mr = split_key(self.root, key)
        m, r = split_key(mr, key + 1)
        if m is None:
            self.root = merge_key(l, r)
            return False
        m = merge_key(m.left, m.right)
        self.root = merge_key(merge_key(l, m), r)
        return True

    def kth(self, k: int) -> int:
        cur = self.root
        if cur is None or k < 0 or k >= cur.size:
            raise IndexError("k out of range")
        while cur is not None:
            ls = _sz(cur.left)
            if k < ls:
                cur = cur.left
            elif k == ls:
                return cur.key
            else:
                k -= ls + 1
                cur = cur.right
        raise IndexError("k out of range")


class ImplicitNode:
    __slots__ = ("val", "prio", "size", "total", "rev", "left", "right")

    def __init__(self, val: int, prio: int):
        self.val = val
        self.prio = prio
        self.size = 1
        self.total = val
        self.rev = False
        self.left: ImplicitNode | None = None
        self.right: ImplicitNode | None = None


def _isz(n: ImplicitNode | None) -> int:
    return n.size if n else 0


def _itot(n: ImplicitNode | None) -> int:
    return n.total if n else 0


def _push(n: ImplicitNode | None) -> None:
    if n is not None and n.rev:
        n.left, n.right = n.right, n.left
        if n.left:
            n.left.rev = not n.left.rev
        if n.right:
            n.right.rev = not n.right.rev
        n.rev = False


def _ipull(n: ImplicitNode) -> None:
    n.size = 1 + _isz(n.left) + _isz(n.right)
    n.total = n.val + _itot(n.left) + _itot(n.right)


def split_idx(root: ImplicitNode | None, k: int) -> tuple[ImplicitNode | None, ImplicitNode | None]:
    if root is None:
        return None, None
    _push(root)
    ls = _isz(root.left)
    if k <= ls:
        l, r = split_idx(root.left, k)
        root.left = r
        _ipull(root)
        return l, root
    l, r = split_idx(root.right, k - ls - 1)
    root.right = l
    _ipull(root)
    return root, r


def merge_idx(a: ImplicitNode | None, b: ImplicitNode | None) -> ImplicitNode | None:
    if a is None or b is None:
        return a or b
    _push(a)
    _push(b)
    if a.prio > b.prio:
        a.right = merge_idx(a.right, b)
        _ipull(a)
        return a
    b.left = merge_idx(a, b.left)
    _ipull(b)
    return b


class ImplicitTreap:
    def __init__(self, seed: int = 42):
        self.root: ImplicitNode | None = None
        self._rng = random.Random(seed)

    def __len__(self) -> int:
        return _isz(self.root)

    def insert_at(self, idx: int, val: int) -> None:
        n = len(self)
        if idx < 0 or idx > n:
            raise IndexError(f"insert_at index {idx} out of range [0, {n}]")
        l, r = split_idx(self.root, idx)
        self.root = merge_idx(merge_idx(l, ImplicitNode(val, self._rng.getrandbits(64))), r)

    def delete_at(self, idx: int) -> None:
        n = len(self)
        if idx < 0 or idx >= n:
            raise IndexError(f"delete_at index {idx} out of range [0, {n - 1}]")
        l, mr = split_idx(self.root, idx)
        _, r = split_idx(mr, 1)
        self.root = merge_idx(l, r)

    def range_reverse(self, lo: int, hi: int) -> None:
        """Reverse slice [lo, hi) in O(log n)."""
        n = len(self)
        if lo < 0 or hi > n or lo > hi:
            raise ValueError(f"Invalid range [{lo}, {hi}) for length {n}")
        if lo == hi:
            return
        l, mr = split_idx(self.root, lo)
        m, r = split_idx(mr, hi - lo)
        if m is not None:
            m.rev = not m.rev
        self.root = merge_idx(merge_idx(l, m), r)

    def range_sum(self, lo: int, hi: int) -> int:
        n = len(self)
        if lo < 0 or hi > n or lo > hi:
            raise ValueError(f"Invalid range [{lo}, {hi}) for length {n}")
        if lo == hi:
            return 0
        l, mr = split_idx(self.root, lo)
        m, r = split_idx(mr, hi - lo)
        ans = _itot(m)
        self.root = merge_idx(merge_idx(l, m), r)
        return ans

    def to_list(self) -> list[int]:
        out: list[int] = []

        def dfs(n: ImplicitNode | None) -> None:
            if n is None:
                return
            _push(n)
            dfs(n.left)
            out.append(n.val)
            dfs(n.right)

        dfs(self.root)
        return out


def self_test() -> int:
    rng = random.Random(1216)
    kt = KeyedTreap(seed=7)
    ref_sorted: list[int] = []
    for _ in range(300):
        op = rng.choice(["ins", "ins", "del", "kth"])
        if op == "ins" or not ref_sorted:
            v = rng.randint(-100, 100)
            kt.insert(v)
            ref_sorted.append(v)
            ref_sorted.sort()
        elif op == "del":
            v = rng.choice(ref_sorted)
            assert kt.erase_one(v)
            ref_sorted.remove(v)
        else:
            k = rng.randrange(len(ref_sorted))
            assert kt.kth(k) == ref_sorted[k]

    it = ImplicitTreap(seed=9)
    ref_arr: list[int] = []
    for _ in range(500):
        op = rng.choice(["ins", "ins", "del", "rev", "sum"])
        if op == "ins" or not ref_arr:
            idx = rng.randint(0, len(ref_arr))
            v = rng.randint(-50, 50)
            it.insert_at(idx, v)
            ref_arr.insert(idx, v)
        elif op == "del":
            idx = rng.randrange(len(ref_arr))
            it.delete_at(idx)
            ref_arr.pop(idx)
        elif op == "rev":
            a = rng.randint(0, len(ref_arr))
            b = rng.randint(a, len(ref_arr))
            it.range_reverse(a, b)
            ref_arr[a:b] = reversed(ref_arr[a:b])
        else:
            a = rng.randint(0, len(ref_arr))
            b = rng.randint(a, len(ref_arr))
            assert it.range_sum(a, b) == sum(ref_arr[a:b])
    assert it.to_list() == ref_arr

    # V3 bounds checks (negative index / inverted range must raise, never corrupt!)
    guard = ImplicitTreap(seed=1)
    for i in range(5):
        guard.insert_at(i, i + 1)
    for fn in [lambda: guard.delete_at(-1), lambda: guard.delete_at(5), lambda: guard.insert_at(-1, 0), lambda: guard.insert_at(6, 0)]:
        try:
            fn()
            raise AssertionError("Expected IndexError")
        except IndexError:
            pass
    for fn in [lambda: guard.range_sum(3, 1), lambda: guard.range_reverse(4, 1)]:
        try:
            fn()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass
    assert guard.to_list() == [1, 2, 3, 4, 5]

    t0 = time.perf_counter()
    bench = ImplicitTreap(seed=1)
    for i in range(5000):
        bench.insert_at(i, i)
    for i in range(1000):
        bench.range_reverse(i, 5000 - i)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    print(json.dumps({"status": "PASS", "keyed_fuzz_ops": 300, "implicit_fuzz_ops": 500, "bounds_checks": "PASS", "bench_5k_ins_1k_rev_ms": ms}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Randomized Keyed & Implicit Treap Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
