"""Galperin-Rivest Scapegoat Tree (alpha-weight-balanced BST) with -O-safe invariant verifier."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Generic, List, Optional, Tuple, TypeVar

K = TypeVar("K")
V = TypeVar("V")


@dataclass
class _Node(Generic[K, V]):
    key: K
    value: V
    left: Optional[_Node[K, V]] = None
    right: Optional[_Node[K, V]] = None


class ScapegoatTree(Generic[K, V]):
    def __init__(self, alpha: float = 0.7) -> None:
        if not (0.5 < alpha < 1.0):
            raise ValueError("alpha must lie strictly in (0.5, 1.0)")
        self.alpha = alpha
        self._root: Optional[_Node[K, V]] = None
        self._size = 0
        self._max_size = 0
        self.rebuilds = 0

    def __len__(self) -> int:
        return self._size

    def _h_alpha(self, n: int) -> float:
        if n <= 1:
            return 0.0
        return math.log(n, 1.0 / self.alpha)

    def _subtree_size(self, node: Optional[_Node[K, V]]) -> int:
        if node is None:
            return 0
        return 1 + self._subtree_size(node.left) + self._subtree_size(node.right)

    def _flatten(self, node: Optional[_Node[K, V]], out: List[_Node[K, V]]) -> None:
        if node is None:
            return
        self._flatten(node.left, out)
        out.append(node)
        self._flatten(node.right, out)

    def _build_balanced(self, nodes: List[_Node[K, V]], lo: int, hi: int) -> Optional[_Node[K, V]]:
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        root = nodes[mid]
        root.left = self._build_balanced(nodes, lo, mid - 1)
        root.right = self._build_balanced(nodes, mid + 1, hi)
        return root

    def _rebuild(self, node: Optional[_Node[K, V]]) -> Optional[_Node[K, V]]:
        if node is None:
            return None
        nodes: List[_Node[K, V]] = []
        self._flatten(node, nodes)
        self.rebuilds += 1
        return self._build_balanced(nodes, 0, len(nodes) - 1)

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        cur = self._root
        while cur is not None:
            if key == cur.key:
                return cur.value
            cur = cur.left if key < cur.key else cur.right
        return default

    def __contains__(self, key: K) -> bool:
        cur = self._root
        while cur is not None:
            if key == cur.key:
                return True
            cur = cur.left if key < cur.key else cur.right
        return False

    def insert(self, key: K, value: V) -> None:
        if self._root is None:
            self._root = _Node(key, value)
            self._size = 1
            self._max_size = 1
            return

        path: List[Tuple[_Node[K, V], bool]] = []
        cur = self._root
        while True:
            if key == cur.key:
                cur.value = value
                return
            if key < cur.key:
                path.append((cur, True))
                if cur.left is None:
                    cur.left = _Node(key, value)
                    break
                cur = cur.left
            else:
                path.append((cur, False))
                if cur.right is None:
                    cur.right = _Node(key, value)
                    break
                cur = cur.right

        self._size += 1
        if self._size > self._max_size:
            self._max_size = self._size

        depth = len(path)
        if depth > self._h_alpha(self._size):
            # Walk back up to find the highest (or first) scapegoat violating alpha-weight-balance
            scapegoat_idx = -1
            child_sz = 1
            for idx in range(len(path) - 1, -1, -1):
                parent, went_left = path[idx]
                sibling = parent.right if went_left else parent.left
                parent_sz = 1 + child_sz + self._subtree_size(sibling)
                if child_sz > self.alpha * parent_sz:
                    scapegoat_idx = idx
                child_sz = parent_sz
            if scapegoat_idx == 0:
                self._root = self._rebuild(self._root)
            elif scapegoat_idx > 0:
                grand, grand_left = path[scapegoat_idx - 1]
                rebuilt = self._rebuild(path[scapegoat_idx][0])
                if grand_left:
                    grand.left = rebuilt
                else:
                    grand.right = rebuilt

    def delete(self, key: K) -> bool:
        parent: Optional[_Node[K, V]] = None
        is_left = False
        cur = self._root
        while cur is not None and cur.key != key:
            parent = cur
            if key < cur.key:
                cur = cur.left
                is_left = True
            else:
                cur = cur.right
                is_left = False
        if cur is None:
            return False

        if cur.left is not None and cur.right is not None:
            # Replace with in-order successor
            sp = cur
            succ = cur.right
            while succ.left is not None:
                sp = succ
                succ = succ.left
            cur.key, cur.value = succ.key, succ.value
            parent = sp
            is_left = (sp.left is succ)
            cur = succ

        child = cur.left if cur.left is not None else cur.right
        if parent is None:
            self._root = child
        elif is_left:
            parent.left = child
        else:
            parent.right = child

        self._size -= 1
        if self._size <= self.alpha * self._max_size:
            self._root = self._rebuild(self._root)
            self._max_size = self._size
        return True

    def range_query(self, lo: K, hi: K) -> List[Tuple[K, V]]:
        out: List[Tuple[K, V]] = []

        def dfs(node: Optional[_Node[K, V]]) -> None:
            if node is None:
                return
            if lo < node.key:
                dfs(node.left)
            if lo <= node.key <= hi:
                out.append((node.key, node.value))
            if node.key < hi:
                dfs(node.right)

        dfs(self._root)
        return out

    def verify_invariants(self) -> None:
        """Explicit ValueError checks including Scapegoat height bound (safe under python3 -O)."""
        keys: List[K] = []
        max_depth = 0

        def dfs(node: Optional[_Node[K, V]], depth: int) -> int:
            nonlocal max_depth
            if node is None:
                return 0
            if depth > max_depth:
                max_depth = depth
            lsz = dfs(node.left, depth + 1)
            keys.append(node.key)
            rsz = dfs(node.right, depth + 1)
            return 1 + lsz + rsz

        actual_size = dfs(self._root, 0)
        if actual_size != self._size:
            raise ValueError(f"Size mismatch: actual={actual_size}, tracked={self._size}")
        for i in range(1, len(keys)):
            if not (keys[i - 1] < keys[i]):
                raise ValueError("BST ordering violated")
        if self._size > 0 and self._size < self.alpha * self._max_size - 1e-9:
            raise ValueError("Lazy-deletion rebuild threshold violated")
        if self._size > 0 and max_depth > math.floor(self._h_alpha(self._max_size)) + 1:
            raise ValueError(f"Scapegoat height bound violated: max_depth={max_depth}, bound={math.floor(self._h_alpha(self._max_size)) + 1}")
