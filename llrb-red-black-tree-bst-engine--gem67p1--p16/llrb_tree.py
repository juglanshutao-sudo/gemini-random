#!/usr/bin/env python3
"""
P16: Left-Leaning Red-Black Tree (Sedgewick 2008) Balanced BST Engine
Batch: 20261231-gem-67p1 (gem67p1)
"""
import random
import time

RED = True
BLACK = False


class Node:
    __slots__ = ("key", "val", "left", "right", "color", "size")

    def __init__(self, key, val=None, color=RED):
        self.key = key
        self.val = val
        self.left = None
        self.right = None
        self.color = color
        self.size = 1


def _is_red(h):
    return h is not None and h.color == RED


def _size(h):
    return 0 if h is None else h.size


class LLRBTree:
    """Sedgewick (2008) Left-Leaning Red-Black Tree with insert, delete, floor, ceiling, range_query & invariant check."""

    def __init__(self):
        self.root = None

    def __len__(self):
        return _size(self.root)

    def _update(self, h):
        h.size = 1 + _size(h.left) + _size(h.right)
        return h

    def _rotate_left(self, h):
        x = h.right
        h.right = x.left
        x.left = h
        x.color = h.color
        h.color = RED
        self._update(h)
        return self._update(x)

    def _rotate_right(self, h):
        x = h.left
        h.left = x.right
        x.right = h
        x.color = h.color
        h.color = RED
        self._update(h)
        return self._update(x)

    def _flip_colors(self, h):
        h.color = not h.color
        h.left.color = not h.left.color
        h.right.color = not h.right.color

    def _fix_up(self, h):
        if _is_red(h.right) and not _is_red(h.left):
            h = self._rotate_left(h)
        if _is_red(h.left) and _is_red(h.left.left):
            h = self._rotate_right(h)
        if _is_red(h.left) and _is_red(h.right):
            self._flip_colors(h)
        return self._update(h)

    def _move_red_left(self, h):
        self._flip_colors(h)
        if _is_red(h.right.left):
            h.right = self._rotate_right(h.right)
            h = self._rotate_left(h)
            self._flip_colors(h)
        return h

    def _move_red_right(self, h):
        self._flip_colors(h)
        if _is_red(h.left.left):
            h = self._rotate_right(h)
            self._flip_colors(h)
        return h

    def contains(self, key) -> bool:
        x = self.root
        while x is not None:
            if key < x.key:
                x = x.left
            elif key > x.key:
                x = x.right
            else:
                return True
        return False

    def insert(self, key, val=None):
        self.root = self._insert(self.root, key, val)
        self.root.color = BLACK

    def _insert(self, h, key, val):
        if h is None:
            return Node(key, val, RED)
        if key < h.key:
            h.left = self._insert(h.left, key, val)
        elif key > h.key:
            h.right = self._insert(h.right, key, val)
        else:
            h.val = val
        return self._fix_up(h)

    def _min_node(self, h):
        while h.left is not None:
            h = h.left
        return h

    def _delete_min(self, h):
        if h.left is None:
            return None
        if not _is_red(h.left) and not _is_red(h.left.left):
            h = self._move_red_left(h)
        h.left = self._delete_min(h.left)
        return self._fix_up(h)

    def delete(self, key):
        if not self.contains(key):
            return False
        if not _is_red(self.root.left) and not _is_red(self.root.right):
            self.root.color = RED
        self.root = self._delete(self.root, key)
        if self.root is not None:
            self.root.color = BLACK
        return True

    def _delete(self, h, key):
        if key < h.key:
            if not _is_red(h.left) and not _is_red(h.left.left):
                h = self._move_red_left(h)
            h.left = self._delete(h.left, key)
        else:
            if _is_red(h.left):
                h = self._rotate_right(h)
            if key == h.key and h.right is None:
                return None
            if not _is_red(h.right) and not _is_red(h.right.left):
                h = self._move_red_right(h)
            if key == h.key:
                x = self._min_node(h.right)
                h.key, h.val = x.key, x.val
                h.right = self._delete_min(h.right)
            else:
                h.right = self._delete(h.right, key)
        return self._fix_up(h)

    def floor(self, key):
        x, res = self.root, None
        while x is not None:
            if key == x.key:
                return x.key
            if key < x.key:
                x = x.left
            else:
                res = x.key
                x = x.right
        return res

    def ceiling(self, key):
        x, res = self.root, None
        while x is not None:
            if key == x.key:
                return x.key
            if key > x.key:
                x = x.right
            else:
                res = x.key
                x = x.left
        return res

    def range_query(self, lo, hi):
        out = []
        def dfs(h):
            if h is None:
                return
            if lo < h.key:
                dfs(h.left)
            if lo <= h.key <= hi:
                out.append(h.key)
            if hi > h.key:
                dfs(h.right)
        dfs(self.root)
        return out

    def check_invariants(self):
        """Verify BST order, no right-leaning red, no consecutive reds, and uniform black-height."""
        if self.root is None:
            return True
        assert self.root.color == BLACK, "Root must be black"
        def dfs(h, lo, hi):
            if h is None:
                return 0
            assert (lo is None or h.key > lo) and (hi is None or h.key < hi), "BST order violation"
            assert not _is_red(h.right), "Right-leaning red link violation"
            assert not (_is_red(h) and _is_red(h.left)), "Consecutive red links violation"
            assert h.size == 1 + _size(h.left) + _size(h.right), "Size metadata mismatch"
            bl = dfs(h.left, lo, h.key)
            br = dfs(h.right, h.key, hi)
            assert bl == br, f"Black height mismatch: {bl} != {br}"
            return bl + (0 if h.color == RED else 1)
        dfs(self.root, None, None)
        return True


def self_test():
    rng = random.Random(6701)
    tree = LLRBTree()
    ref = set()
    for step in range(3000):
        op = rng.random()
        k = rng.randrange(0, 600)
        if op < 0.55:
            tree.insert(k, k * 2)
            ref.add(k)
        elif op < 0.85:
            tree.delete(k)
            ref.discard(k)
        else:
            assert tree.contains(k) == (k in ref)
            fl = tree.floor(k)
            cands = [x for x in ref if x <= k]
            assert fl == (max(cands) if cands else None)
            cl = tree.ceiling(k)
            ccands = [x for x in ref if x >= k]
            assert cl == (min(ccands) if ccands else None)
        if step % 100 == 0:
            tree.check_invariants()
    tree.check_invariants()
    assert tree.range_query(100, 300) == sorted(x for x in ref if 100 <= x <= 300)
    assert len(tree) == len(ref)

    t0 = time.perf_counter()
    t2 = LLRBTree()
    keys = list(range(5000))
    rng.shuffle(keys)
    for k in keys:
        t2.insert(k)
    t_ins = (time.perf_counter() - t0) * 1000.0
    t2.check_invariants()
    t1 = time.perf_counter()
    for k in keys[:2500]:
        t2.delete(k)
    t_del = (time.perf_counter() - t1) * 1000.0
    t2.check_invariants()
    assert len(t2) == 2500
    print(f"LLRB SELF-TEST PASS: fuzz=3000 steps, final_len={len(tree)}, ins5k_ms={t_ins:.2f}, del2.5k_ms={t_del:.2f}")


if __name__ == "__main__":
    self_test()
