#!/usr/bin/env python3
"""Zero-dependency Self-Adjusting Splay Tree Engine (P16).

Implements Sleator & Tarjan (1985) top-down Splay Tree with amortized O(log n)
insert, delete, search, predecessor, successor, split, join, and Zipfian + hot-1% locality telemetry.
"""
from __future__ import annotations

import argparse
import bisect
import json
import random


class _Node:
    __slots__ = ("key", "left", "right")

    def __init__(self, key: int) -> None:
        self.key = key
        self.left: _Node | None = None
        self.right: _Node | None = None


def _count_nodes(node: _Node | None) -> int:
    if node is None:
        return 0
    stack = [node]
    cnt = 0
    while stack:
        cur = stack.pop()
        cnt += 1
        if cur.left is not None:
            stack.append(cur.left)
        if cur.right is not None:
            stack.append(cur.right)
    return cnt


class SplayTree:
    def __init__(self) -> None:
        self.root: _Node | None = None
        self.size: int = 0
        self.rotations: int = 0

    def _splay(self, root: _Node | None, key: int) -> _Node | None:
        if root is None:
            return None
        header = _Node(0)
        left_max = header
        right_min = header
        t = root
        while True:
            if key < t.key:
                if t.left is None:
                    break
                if key < t.left.key:
                    # Zig-Zig (rotate right)
                    y = t.left
                    t.left = y.right
                    y.right = t
                    t = y
                    self.rotations += 1
                    if t.left is None:
                        break
                right_min.left = t
                right_min = t
                t = t.left
            elif key > t.key:
                if t.right is None:
                    break
                if key > t.right.key:
                    # Zig-Zig (rotate left)
                    y = t.right
                    t.right = y.left
                    y.left = t
                    t = y
                    self.rotations += 1
                    if t.right is None:
                        break
                left_max.right = t
                left_max = t
                t = t.right
            else:
                break
        left_max.right = t.left
        right_min.left = t.right
        t.left = header.right
        t.right = header.left
        return t

    def contains(self, key: int) -> bool:
        if self.root is None:
            return False
        self.root = self._splay(self.root, key)
        return self.root is not None and self.root.key == key

    def insert(self, key: int) -> bool:
        if self.root is None:
            self.root = _Node(key)
            self.size = 1
            return True
        self.root = self._splay(self.root, key)
        assert self.root is not None
        if self.root.key == key:
            return False
        n = _Node(key)
        if key < self.root.key:
            n.left = self.root.left
            n.right = self.root
            self.root.left = None
        else:
            n.right = self.root.right
            n.left = self.root
            self.root.right = None
        self.root = n
        self.size += 1
        return True

    def delete(self, key: int) -> bool:
        if self.root is None:
            return False
        self.root = self._splay(self.root, key)
        assert self.root is not None
        if self.root.key != key:
            return False
        if self.root.left is None:
            self.root = self.root.right
        else:
            right_sub = self.root.right
            left_sub = self._splay(self.root.left, key)
            assert left_sub is not None
            left_sub.right = right_sub
            self.root = left_sub
        self.size -= 1
        return True

    def predecessor(self, key: int) -> int | None:
        if self.root is None:
            return None
        self.root = self._splay(self.root, key)
        assert self.root is not None
        if self.root.key < key:
            return self.root.key
        cur = self.root.left
        if cur is None:
            return None
        while cur.right is not None:
            cur = cur.right
        return cur.key

    def successor(self, key: int) -> int | None:
        if self.root is None:
            return None
        self.root = self._splay(self.root, key)
        assert self.root is not None
        if self.root.key > key:
            return self.root.key
        cur = self.root.right
        if cur is None:
            return None
        while cur.left is not None:
            cur = cur.left
        return cur.key

    def split(self, key: int) -> tuple[SplayTree, SplayTree]:
        """Split tree into (left_tree with keys <= key, right_tree with keys > key).
        Consumes self (empties self) to preserve strict node ownership.
        """
        left_tree = SplayTree()
        right_tree = SplayTree()
        if self.root is None:
            return left_tree, right_tree
        self.root = self._splay(self.root, key)
        assert self.root is not None
        if self.root.key <= key:
            right_tree.root = self.root.right
            self.root.right = None
            left_tree.root = self.root
        else:
            left_tree.root = self.root.left
            self.root.left = None
            right_tree.root = self.root
        left_tree.size = _count_nodes(left_tree.root)
        right_tree.size = self.size - left_tree.size
        self.root = None
        self.size = 0
        return left_tree, right_tree

    def join(self, other: SplayTree) -> None:
        """Join 'other' into self assuming max(self) < min(other). Consumes 'other'."""
        if other.root is None:
            return
        if self.root is None:
            self.root = other.root
            self.size = other.size
            other.root = None
            other.size = 0
            return
        # Find max of self and min of other to validate ordering invariant
        cur_max = self.root
        while cur_max.right is not None:
            cur_max = cur_max.right
        cur_min = other.root
        while cur_min.left is not None:
            cur_min = cur_min.left
        if cur_max.key >= cur_min.key:
            raise ValueError(f"join invariant violated: max(self)={cur_max.key} >= min(other)={cur_min.key}")
        self.root = self._splay(self.root, cur_max.key)
        assert self.root is not None and self.root.right is None
        self.root.right = other.root
        self.size += other.size
        other.root = None
        other.size = 0

    def inorder(self) -> list[int]:
        out: list[int] = []
        stack: list[_Node] = []
        cur = self.root
        while cur is not None or stack:
            while cur is not None:
                stack.append(cur)
                cur = cur.left
            cur = stack.pop()
            out.append(cur.key)
            cur = cur.right
        return out


def self_test() -> int:
    rng = random.Random(1416)
    st = SplayTree()
    ref: list[int] = []
    ref_set: set[int] = set()

    for _ in range(2000):
        op = rng.random()
        x = rng.randrange(0, 1000)
        if op < 0.40:
            got = st.insert(x)
            exp = x not in ref_set
            assert got == exp
            if exp:
                ref_set.add(x)
                bisect.insort(ref, x)
        elif op < 0.60 and ref:
            victim = rng.choice(ref) if rng.random() < 0.7 else x
            got = st.delete(victim)
            exp = victim in ref_set
            assert got == exp
            if exp:
                ref_set.remove(victim)
                ref.remove(victim)
        elif op < 0.75:
            assert st.contains(x) == (x in ref_set)
        elif op < 0.88:
            pos = bisect.bisect_right(ref, x)
            exp = ref[pos] if pos < len(ref) else None
            assert st.successor(x) == exp
        else:
            pos = bisect.bisect_left(ref, x) - 1
            exp = ref[pos] if pos >= 0 else None
            assert st.predecessor(x) == exp
        assert st.size == len(ref)

    # Verify split() and join() against reference list
    pivot = 500
    left_t, right_t = st.split(pivot)
    exp_left = [k for k in ref if k <= pivot]
    exp_right = [k for k in ref if k > pivot]
    assert left_t.inorder() == exp_left and left_t.size == len(exp_left)
    assert right_t.inorder() == exp_right and right_t.size == len(exp_right)
    left_t.join(right_t)
    assert left_t.inorder() == ref and left_t.size == len(ref) and right_t.size == 0

    # Working-set locality benchmark: hot-1%, Zipfian (s=1.2), and uniform
    def run_workload(keys_seq: list[int]) -> int:
        tree = SplayTree()
        for k in range(2000):
            tree.insert(k)
        tree.rotations = 0
        for q in keys_seq:
            tree.contains(q)
        return tree.rotations

    hot_rots = run_workload([rng.randrange(0, 20) for _ in range(2000)])
    # Zipfian s=1.2 over 2000 keys
    weights = [1.0 / ((i + 1) ** 1.2) for i in range(2000)]
    zipf_seq = rng.choices(range(2000), weights=weights, k=2000)
    zipf_rots = run_workload(zipf_seq)
    uni_rots = run_workload([rng.randrange(0, 2000) for _ in range(2000)])
    assert hot_rots < uni_rots * 0.6 and zipf_rots < uni_rots * 0.7

    print(
        json.dumps(
            {
                "status": "PASS",
                "fuzz_ops": 2000,
                "split_join_verified": True,
                "hot_1pct_rotations": hot_rots,
                "zipf_s1_2_rotations": zipf_rots,
                "uniform_rotations": uni_rots,
                "hot_rotation_cut_pct": round((1.0 - hot_rots / max(1, uni_rots)) * 100.0, 2),
                "zipf_rotation_cut_pct": round((1.0 - zipf_rots / max(1, uni_rots)) * 100.0, 2),
            },
            indent=2,
        )
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Top-Down Splay Tree Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    return self_test()


if __name__ == "__main__":
    raise SystemExit(main())
