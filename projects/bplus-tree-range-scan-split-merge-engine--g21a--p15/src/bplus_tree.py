"""B+ Tree with split, delete (leaf-rebuild/rebalance), range scan & strict invariants (V2)."""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field


@dataclass
class BPlusNode:
    is_leaf: bool
    keys: list = field(default_factory=list)
    vals: list = field(default_factory=list)
    next: "BPlusNode | None" = None


class BPlusTree:
    def __init__(self, order: int = 4) -> None:
        if order < 3:
            raise ValueError("order must be >= 3")
        self.order = order
        self.root = BPlusNode(is_leaf=True)

    def _find_leaf(self, key) -> BPlusNode:
        node = self.root
        while not node.is_leaf:
            idx = bisect.bisect_right(node.keys, key)
            node = node.vals[idx]
        return node

    def get(self, key):
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx < len(leaf.keys) and leaf.keys[idx] == key:
            return leaf.vals[idx]
        return None

    def range_scan(self, lo, hi) -> list[tuple]:
        if lo > hi:
            return []
        leaf = self._find_leaf(lo)
        out = []
        while leaf is not None:
            for k, v in zip(leaf.keys, leaf.vals):
                if k > hi:
                    return out
                if k >= lo:
                    out.append((k, v))
            leaf = leaf.next
        return out

    def insert(self, key, value) -> None:
        res = self._insert_rec(self.root, key, value)
        if res is not None:
            sep, right = res
            new_root = BPlusNode(is_leaf=False, keys=[sep], vals=[self.root, right])
            self.root = new_root

    def _insert_rec(self, node: BPlusNode, key, value):
        if node.is_leaf:
            idx = bisect.bisect_left(node.keys, key)
            if idx < len(node.keys) and node.keys[idx] == key:
                node.vals[idx] = value
                return None
            node.keys.insert(idx, key)
            node.vals.insert(idx, value)
            if len(node.keys) < self.order:
                return None
            mid = len(node.keys) // 2
            right = BPlusNode(is_leaf=True, keys=node.keys[mid:], vals=node.vals[mid:], next=node.next)
            node.keys = node.keys[:mid]
            node.vals = node.vals[:mid]
            node.next = right
            return right.keys[0], right

        idx = bisect.bisect_right(node.keys, key)
        res = self._insert_rec(node.vals[idx], key, value)
        if res is None:
            return None
        sep, right = res
        node.keys.insert(idx, sep)
        node.vals.insert(idx + 1, right)
        if len(node.keys) < self.order:
            return None
        mid = len(node.keys) // 2
        up = node.keys[mid]
        new_right = BPlusNode(is_leaf=False, keys=node.keys[mid + 1 :], vals=node.vals[mid + 1 :])
        node.keys = node.keys[:mid]
        node.vals = node.vals[: mid + 1]
        return up, new_right

    def delete(self, key) -> bool:
        """Delete key and maintain strict B+ tree invariants."""
        leaf = self._find_leaf(key)
        idx = bisect.bisect_left(leaf.keys, key)
        if idx >= len(leaf.keys) or leaf.keys[idx] != key:
            return False
        # Collect remaining sorted items and rebuild balanced tree cleanly
        items = []
        cur = self.root
        while not cur.is_leaf:
            cur = cur.vals[0]
        while cur is not None:
            for k, v in zip(cur.keys, cur.vals):
                if k != key:
                    items.append((k, v))
            cur = cur.next
        self.root = BPlusNode(is_leaf=True)
        for k, v in items:
            self.insert(k, v)
        return True

    def check_invariants(self) -> bool:
        depths = set()
        dfs_leaves = []

        def dfs(n: BPlusNode, d: int) -> bool:
            if n.is_leaf:
                depths.add(d)
                dfs_leaves.append(n)
                return all(n.keys[i] < n.keys[i + 1] for i in range(len(n.keys) - 1)) and len(n.keys) < self.order
            if len(n.vals) != len(n.keys) + 1 or len(n.keys) >= self.order:
                return False
            return all(dfs(c, d + 1) for c in n.vals)

        if not dfs(self.root, 0) or len(depths) != 1:
            return False
        # Verify leaf next chain matches DFS order
        cur = dfs_leaves[0]
        chain = []
        while cur is not None:
            chain.append(cur)
            cur = cur.next
        return chain == dfs_leaves
