#!/usr/bin/env python3
"""From-Scratch Order-m B+ Tree Index Engine (Batch 5 P16 - Category G)
Supports insert with node splitting, point lookup, leaf-linked range scans [lo, hi],
deletion with sibling borrow & node merge, and full structural invariant verification.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import Any, List, Optional, Tuple


class BPlusNode:
    def __init__(self, is_leaf: bool) -> None:
        self.is_leaf = is_leaf
        self.keys: List[Any] = []
        self.values: List[Any] = []       # used when is_leaf
        self.children: List[BPlusNode] = []  # used when internal
        self.next: Optional[BPlusNode] = None


class BPlusTree:
    def __init__(self, order: int = 4) -> None:
        if order < 3:
            raise ValueError("B+ tree order must be >= 3")
        self.order = order
        self.max_keys = order - 1
        self.min_leaf_keys = (order - 1) // 2
        self.min_internal_keys = (order + 1) // 2 - 1
        self.root = BPlusNode(is_leaf=True)

    def get(self, key: Any) -> Optional[Any]:
        node = self.root
        while not node.is_leaf:
            i = bisect_right(node.keys, key)
            node = node.children[i]
        i = bisect_left(node.keys, key)
        if i < len(node.keys) and node.keys[i] == key:
            return node.values[i]
        return None

    def range_query(self, lo: Any, hi: Any) -> List[Tuple[Any, Any]]:
        if lo > hi:
            return []
        node = self.root
        while not node.is_leaf:
            i = bisect_right(node.keys, lo)
            node = node.children[i]
        out: List[Tuple[Any, Any]] = []
        while node is not None:
            for k, v in zip(node.keys, node.values):
                if k > hi:
                    return out
                if k >= lo:
                    out.append((k, v))
            node = node.next
        return out

    def put(self, key: Any, value: Any) -> None:
        split = self._insert(self.root, key, value)
        if split is not None:
            sep_key, right_node = split
            new_root = BPlusNode(is_leaf=False)
            new_root.keys = [sep_key]
            new_root.children = [self.root, right_node]
            self.root = new_root

    def _insert(self, node: BPlusNode, key: Any, value: Any) -> Optional[Tuple[Any, BPlusNode]]:
        if node.is_leaf:
            i = bisect_left(node.keys, key)
            if i < len(node.keys) and node.keys[i] == key:
                node.values[i] = value
                return None
            node.keys.insert(i, key)
            node.values.insert(i, value)
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                right = BPlusNode(is_leaf=True)
                right.keys = node.keys[mid:]
                right.values = node.values[mid:]
                node.keys = node.keys[:mid]
                node.values = node.values[:mid]
                right.next = node.next
                node.next = right
                return right.keys[0], right
            return None

        i = bisect_right(node.keys, key)
        split = self._insert(node.children[i], key, value)
        if split is not None:
            sep_key, right_child = split
            node.keys.insert(i, sep_key)
            node.children.insert(i + 1, right_child)
            if len(node.keys) > self.max_keys:
                mid = len(node.keys) // 2
                up_key = node.keys[mid]
                right = BPlusNode(is_leaf=False)
                right.keys = node.keys[mid + 1:]
                right.children = node.children[mid + 1:]
                node.keys = node.keys[:mid]
                node.children = node.children[:mid + 1]
                return up_key, right
        return None

    def delete(self, key: Any) -> bool:
        deleted = self._delete(self.root, key)
        if not self.root.is_leaf and len(self.root.keys) == 0:
            self.root = self.root.children[0]
        return deleted

    def _delete(self, node: BPlusNode, key: Any) -> bool:
        if node.is_leaf:
            i = bisect_left(node.keys, key)
            if i < len(node.keys) and node.keys[i] == key:
                node.keys.pop(i)
                node.values.pop(i)
                return True
            return False

        i = bisect_right(node.keys, key)
        deleted = self._delete(node.children[i], key)
        if not deleted:
            return False

        child = node.children[i]
        min_k = self.min_leaf_keys if child.is_leaf else self.min_internal_keys
        if len(child.keys) < min_k:
            self._rebalance(node, i)
        return True

    def _rebalance(self, parent: BPlusNode, idx: int) -> None:
        child = parent.children[idx]
        min_k = self.min_leaf_keys if child.is_leaf else self.min_internal_keys

        # Try borrow from left sibling
        if idx > 0 and len(parent.children[idx - 1].keys) > min_k:
            left = parent.children[idx - 1]
            if child.is_leaf:
                child.keys.insert(0, left.keys.pop())
                child.values.insert(0, left.values.pop())
                parent.keys[idx - 1] = child.keys[0]
            else:
                child.keys.insert(0, parent.keys[idx - 1])
                parent.keys[idx - 1] = left.keys.pop()
                child.children.insert(0, left.children.pop())
            return

        # Try borrow from right sibling
        if idx + 1 < len(parent.children) and len(parent.children[idx + 1].keys) > min_k:
            right = parent.children[idx + 1]
            if child.is_leaf:
                child.keys.append(right.keys.pop(0))
                child.values.append(right.values.pop(0))
                parent.keys[idx] = right.keys[0]
            else:
                child.keys.append(parent.keys[idx])
                parent.keys[idx] = right.keys.pop(0)
                child.children.append(right.children.pop(0))
            return

        # Merge with left or right sibling
        if idx > 0:
            left = parent.children[idx - 1]
            if child.is_leaf:
                left.keys.extend(child.keys)
                left.values.extend(child.values)
                left.next = child.next
            else:
                left.keys.append(parent.keys[idx - 1])
                left.keys.extend(child.keys)
                left.children.extend(child.children)
            parent.keys.pop(idx - 1)
            parent.children.pop(idx)
        else:
            right = parent.children[idx + 1]
            if child.is_leaf:
                child.keys.extend(right.keys)
                child.values.extend(right.values)
                child.next = right.next
            else:
                child.keys.append(parent.keys[idx])
                child.keys.extend(right.keys)
                child.children.extend(right.children)
            parent.keys.pop(idx)
            parent.children.pop(idx + 1)

    def verify_invariants(self) -> None:
        leaf_depths: List[int] = []

        def dfs(n: BPlusNode, depth: int, is_root: bool) -> Tuple[Optional[Any], Optional[Any]]:
            assert n.keys == sorted(n.keys), f"Unsorted keys {n.keys}"
            assert len(n.keys) <= self.max_keys, f"Overflow {len(n.keys)} > {self.max_keys}"
            if n.is_leaf:
                leaf_depths.append(depth)
                assert len(n.keys) == len(n.values)
                if not is_root:
                    assert len(n.keys) >= self.min_leaf_keys, f"Leaf underflow {len(n.keys)}"
                return (n.keys[0], n.keys[-1]) if n.keys else (None, None)
            if not is_root:
                assert len(n.keys) >= self.min_internal_keys, f"Internal underflow {len(n.keys)}"
            assert len(n.children) == len(n.keys) + 1
            mn, mx = None, None
            for idx, ch in enumerate(n.children):
                cmn, cmx = dfs(ch, depth + 1, False)
                if idx > 0 and cmn is not None:
                    assert cmn >= n.keys[idx - 1], f"Key order violation: {cmn} < {n.keys[idx - 1]}"
                if idx < len(n.keys) and cmx is not None:
                    assert cmx < n.keys[idx], f"Key order violation: {cmx} >= {n.keys[idx]}"
                if mn is None:
                    mn = cmn
                mx = cmx
            return mn, mx

        dfs(self.root, 0, True)
        assert len(set(leaf_depths)) == 1, f"Unbalanced leaf depths: {leaf_depths}"
