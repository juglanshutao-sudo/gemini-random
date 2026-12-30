"""Disk-oriented B+ Tree with node splitting, leaf linked-list range scans, and structural invariant verifier."""
from __future__ import annotations

import bisect


class _Node:
    def __init__(self, leaf: bool = False):
        self.leaf = leaf
        self.keys: list = []
        self.vals: list = []          # values for leaves, child nodes for internal
        self.next: _Node | None = None


class BPlusTree:
    def __init__(self, order: int = 4):
        if order < 3:
            raise ValueError("B+ Tree order must be >= 3")
        self.order = order
        self.root = _Node(leaf=True)

    def _find_leaf(self, key) -> _Node:
        cur = self.root
        while not cur.leaf:
            idx = bisect.bisect_right(cur.keys, key)
            cur = cur.vals[idx]
        return cur

    def get(self, key, default=None):
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            return leaf.vals[idx]
        return default

    def put(self, key, val):
        split = self._insert(self.root, key, val)
        if split is not None:
            sep_key, right = split
            new_root = _Node(leaf=False)
            new_root.keys = [sep_key]
            new_root.vals = [self.root, right]
            self.root = new_root

    def _insert(self, node: _Node, key, val):
        if node.leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.vals[idx] = val
                return None
            node.keys.insert(idx, key)
            node.vals.insert(idx, val)
            if len(node.keys) >= self.order:
                mid = len(node.keys) // 2
                right = _Node(leaf=True)
                right.keys = node.keys[mid:]
                right.vals = node.vals[mid:]
                node.keys = node.keys[:mid]
                node.vals = node.vals[:mid]
                right.next = node.next
                node.next = right
                return right.keys[0], right
            return None
        idx = bisect.bisect_right(node.keys, key)
        res = self._insert(node.vals[idx], key, val)
        if res is not None:
            sep_key, right = res
            node.keys.insert(idx, sep_key)
            node.vals.insert(idx + 1, right)
            if len(node.keys) >= self.order:
                mid = len(node.keys) // 2
                up_key = node.keys[mid]
                r_int = _Node(leaf=False)
                r_int.keys = node.keys[mid + 1:]
                r_int.vals = node.vals[mid + 1:]
                node.keys = node.keys[:mid]
                node.vals = node.vals[:mid + 1]
                return up_key, r_int
        return None

    def range_scan(self, lo, hi) -> list[tuple]:
        out = []
        leaf = self._find_leaf(lo)
        idx = bisect.bisect_left(leaf.keys, lo)
        while leaf is not None:
            while idx < len(leaf.keys):
                k = leaf.keys[idx]
                if k > hi:
                    return out
                out.append((k, leaf.vals[idx]))
                idx += 1
            leaf = leaf.next
            idx = 0
        return out

    def check_invariants(self) -> bool:
        depths = set()
        def dfs(n: _Node, d: int):
            if n.leaf:
                depths.add(d)
                assert n.keys == sorted(n.keys)
                return
            assert len(n.vals) == len(n.keys) + 1
            for ch in n.vals:
                dfs(ch, d + 1)
        dfs(self.root, 0)
        return len(depths) == 1
