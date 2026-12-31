"""Arne Andersson AA-Tree (right-leaning red-black equivalent) with skew/split & full invariant verifier."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class _Node:
    key: Any
    value: Any
    level: int = 1
    left: Optional[_Node] = None
    right: Optional[_Node] = None


def _level(node: Optional[_Node]) -> int:
    return node.level if node is not None else 0


def _skew(node: Optional[_Node]) -> Optional[_Node]:
    if node is None or node.left is None:
        return node
    if node.left.level == node.level:
        left = node.left
        node.left = left.right
        left.right = node
        return left
    return node


def _split(node: Optional[_Node]) -> Optional[_Node]:
    if node is None or node.right is None or node.right.right is None:
        return node
    if node.level == node.right.right.level:
        right = node.right
        node.right = right.left
        right.left = node
        right.level += 1
        return right
    return node


def _decrease_level(node: _Node) -> _Node:
    should_be = min(_level(node.left), _level(node.right)) + 1
    if should_be < node.level:
        node.level = should_be
        if node.right is not None and should_be < node.right.level:
            node.right.level = should_be
    return node


class AATree:
    """Self-balancing AA-Tree supporting O(log n) insert, delete, search, predecessor, successor, and range query."""

    def __init__(self) -> None:
        self._root: Optional[_Node] = None
        self._size: int = 0

    def __len__(self) -> int:
        return self._size

    def get(self, key: Any, default: Any = None) -> Any:
        cur = self._root
        while cur is not None:
            if key == cur.key:
                return cur.value
            cur = cur.left if key < cur.key else cur.right
        return default

    def __contains__(self, key: Any) -> bool:
        cur = self._root
        while cur is not None:
            if key == cur.key:
                return True
            cur = cur.left if key < cur.key else cur.right
        return False

    def insert(self, key: Any, value: Any = None) -> None:
        self._root, inserted = self._insert(self._root, key, value)
        if inserted:
            self._size += 1

    def _insert(self, node: Optional[_Node], key: Any, value: Any) -> tuple[_Node, bool]:
        if node is None:
            return _Node(key=key, value=value, level=1), True
        if key < node.key:
            node.left, inserted = self._insert(node.left, key, value)
        elif key > node.key:
            node.right, inserted = self._insert(node.right, key, value)
        else:
            node.value = value
            return node, False
        node = _skew(node)
        node = _split(node)
        return node, inserted

    def delete(self, key: Any) -> bool:
        self._root, deleted = self._delete(self._root, key)
        if deleted:
            self._size -= 1
        return deleted

    def _delete(self, node: Optional[_Node], key: Any) -> tuple[Optional[_Node], bool]:
        if node is None:
            return None, False
        deleted = False
        if key > node.key:
            node.right, deleted = self._delete(node.right, key)
        elif key < node.key:
            node.left, deleted = self._delete(node.left, key)
        else:
            deleted = True
            if node.left is None and node.right is None:
                return None, True
            if node.left is None:
                succ = node.right
                while succ.left is not None:
                    succ = succ.left
                node.key, node.value = succ.key, succ.value
                node.right, _ = self._delete(node.right, succ.key)
            else:
                pred = node.left
                while pred.right is not None:
                    pred = pred.right
                node.key, node.value = pred.key, pred.value
                node.left, _ = self._delete(node.left, pred.key)

        node = _decrease_level(node)
        node = _skew(node)
        if node is not None and node.right is not None:
            node.right = _skew(node.right)
            if node.right.right is not None:
                node.right.right = _skew(node.right.right)
        node = _split(node)
        if node is not None and node.right is not None:
            node.right = _split(node.right)
        return node, deleted

    def range_query(self, lo: Any, hi: Any) -> list[tuple[Any, Any]]:
        out: list[tuple[Any, Any]] = []
        def _walk(n: Optional[_Node]) -> None:
            if n is None:
                return
            if n.key > lo:
                _walk(n.left)
            if lo <= n.key <= hi:
                out.append((n.key, n.value))
            if n.key < hi:
                _walk(n.right)
        _walk(self._root)
        return out

    def predecessor(self, key: Any) -> Optional[Any]:
        cur = self._root
        best = None
        while cur is not None:
            if cur.key < key:
                best = cur.key
                cur = cur.right
            else:
                cur = cur.left
        return best

    def successor(self, key: Any) -> Optional[Any]:
        cur = self._root
        best = None
        while cur is not None:
            if cur.key > key:
                best = cur.key
                cur = cur.left
            else:
                cur = cur.right
        return best

    def verify_invariants(self) -> bool:
        """Verify all 5 Arne Andersson AA-tree structural & BST ordering invariants."""
        keys: list[Any] = []
        def _check(n: Optional[_Node]) -> None:
            if n is None:
                return
            # 1. Every leaf has level 1
            if n.left is None and n.right is None:
                assert n.level == 1, f"leaf {n.key} has level {n.level}"
            # 2. Left child level is strictly less than parent level
            if n.left is not None:
                assert n.left.level == n.level - 1, f"left child invariant violated at {n.key}"
            # 3. Right child level is equal or 1 less than parent level
            if n.right is not None:
                assert n.right.level in (n.level, n.level - 1), f"right child invariant violated at {n.key}"
                # 4. Right grandchild level is strictly less than parent level
                if n.right.right is not None:
                    assert n.right.right.level < n.level, f"right grandchild invariant violated at {n.key}"
            # 5. Every node of level > 1 has two children
            if n.level > 1:
                assert n.left is not None and n.right is not None, f"level>1 node {n.key} missing child"
            _check(n.left)
            keys.append(n.key)
            _check(n.right)

        _check(self._root)
        assert len(keys) == self._size
        assert keys == sorted(keys)
        return True
