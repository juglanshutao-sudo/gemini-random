#!/usr/bin/env python3
"""
P16: Implicit Treap Sequence Engine with O(log n) Split, Merge, Insert, Delete & Lazy Range Reverse
Batch: 20270101-gem-80c5 (gem80c5)
"""
import argparse
import random
import sys
import time


class Node:
    __slots__ = ("val", "prio", "left", "right", "size", "rev")

    def __init__(self, val, prio):
        self.val = val
        self.prio = prio
        self.left = None
        self.right = None
        self.size = 1
        self.rev = False


def _sz(n):
    return n.size if n is not None else 0


def _push(n):
    if n is not None and n.rev:
        n.left, n.right = n.right, n.left
        if n.left is not None:
            n.left.rev = not n.left.rev
        if n.right is not None:
            n.right.rev = not n.right.rev
        n.rev = False


def _pull(n):
    if n is not None:
        n.size = 1 + _sz(n.left) + _sz(n.right)


def split(node, k):
    """Split node into (left of size k, right of remaining)."""
    if node is None:
        return None, None
    _push(node)
    left_sz = _sz(node.left)
    if k <= left_sz:
        l, node.left = split(node.left, k)
        _pull(node)
        return l, node
    else:
        node.right, r = split(node.right, k - left_sz - 1)
        _pull(node)
        return node, r


def merge(l, r):
    if l is None:
        return r
    if r is None:
        return l
    _push(l)
    _push(r)
    if l.prio > r.prio:
        l.right = merge(l.right, r)
        _pull(l)
        return l
    else:
        r.left = merge(l, r.left)
        _pull(r)
        return r


class ImplicitTreap:
    def __init__(self, seed: int = 8016):
        self.root = None
        self._rng = random.Random(seed)

    def __len__(self):
        return _sz(self.root)

    def insert(self, idx: int, val):
        idx = max(0, min(len(self), idx))
        l, r = split(self.root, idx)
        node = Node(val, self._rng.getrandbits(64))
        self.root = merge(merge(l, node), r)

    def delete(self, idx: int):
        if idx < 0 or idx >= len(self):
            raise IndexError("Index out of range")
        l, mid = split(self.root, idx)
        victim, r = split(mid, 1)
        self.root = merge(l, r)
        return victim.val

    def reverse_range(self, lo: int, hi: int):
        """Reverse half-open slice [lo, hi)."""
        if lo < 0 or hi > len(self) or lo >= hi:
            return
        l, mid = split(self.root, lo)
        seg, r = split(mid, hi - lo)
        if seg is not None:
            seg.rev = not seg.rev
        self.root = merge(merge(l, seg), r)

    def to_list(self) -> list:
        out = []
        def _dfs(n):
            if n is None:
                return
            _push(n)
            _dfs(n.left)
            out.append(n.val)
            _dfs(n.right)
        _dfs(self.root)
        return out


def self_test() -> int:
    rng = random.Random(20270101)
    tr = ImplicitTreap(seed=42)
    ref = []
    for step in range(3000):
        op = rng.randrange(4)
        if op in (0, 1) or not ref:
            idx = rng.randrange(len(ref) + 1)
            val = rng.randrange(10000)
            tr.insert(idx, val)
            ref.insert(idx, val)
        elif op == 2:
            idx = rng.randrange(len(ref))
            assert tr.delete(idx) == ref.pop(idx)
        else:
            a = rng.randrange(len(ref))
            b = rng.randrange(len(ref))
            lo, hi = min(a, b), max(a, b) + 1
            tr.reverse_range(lo, hi)
            ref[lo:hi] = reversed(ref[lo:hi])
        if step % 150 == 0:
            assert tr.to_list() == ref
    assert tr.to_list() == ref

    # Benchmark 5,000 inserts + 2,000 range reversals
    t0 = time.perf_counter()
    tr2 = ImplicitTreap(seed=99)
    for i in range(5000):
        tr2.insert(i // 2, i)
    for i in range(2000):
        lo = (i * 37) % 4000
        tr2.reverse_range(lo, lo + 800)
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"IMPLICIT TREAP SELF-TEST PASS: fuzz=3000 steps, final_len={len(ref)}, bench_5k_ins_2k_rev_ms={ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Implicit Treap Sequence Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    ap.print_help()


if __name__ == "__main__":
    main()
