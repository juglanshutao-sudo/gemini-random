"""Persistent Segment Tree for Versioned Range Sums & Static Range k-th Queries (V2 hardened)."""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional


def _chk_int(v, name: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise TypeError(f"{name} must be int (not bool)")
    return v


@dataclass(frozen=True)
class _Node:
    val: int
    left: Optional["_Node"] = None
    right: Optional["_Node"] = None


class PersistentSegmentTree:
    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("arr must be non-empty")
        clean = [_chk_int(x, "arr element") for x in arr]
        self.n = len(clean)
        self.roots: List[_Node] = [self._build(clean, 0, self.n - 1)]

    def _build(self, arr: List[int], l: int, r: int) -> _Node:
        if l == r:
            return _Node(arr[l])
        m = (l + r) // 2
        ln = self._build(arr, l, m)
        rn = self._build(arr, m + 1, r)
        return _Node(ln.val + rn.val, ln, rn)

    def _update(self, node: _Node, l: int, r: int, idx: int, delta: int) -> _Node:
        if l == r:
            return _Node(node.val + delta)
        m = (l + r) // 2
        if idx <= m:
            ln = self._update(node.left, l, m, idx, delta)
            return _Node(ln.val + node.right.val, ln, node.right)
        rn = self._update(node.right, m + 1, r, idx, delta)
        return _Node(node.left.val + rn.val, node.left, rn)

    def add(self, version: int, idx: int, delta: int) -> int:
        version = _chk_int(version, "version")
        idx = _chk_int(idx, "idx")
        delta = _chk_int(delta, "delta")
        if not (0 <= version < len(self.roots)):
            raise IndexError("version out of range")
        if not (0 <= idx < self.n):
            raise IndexError("idx out of range")
        new_root = self._update(self.roots[version], 0, self.n - 1, idx, delta)
        self.roots.append(new_root)
        return len(self.roots) - 1

    def _query(self, node: _Node, l: int, r: int, ql: int, qr: int) -> int:
        if ql <= l and r <= qr:
            return node.val
        m = (l + r) // 2
        res = 0
        if ql <= m:
            res += self._query(node.left, l, m, ql, qr)
        if qr > m:
            res += self._query(node.right, m + 1, r, ql, qr)
        return res

    def range_sum(self, version: int, ql: int, qr: int) -> int:
        version = _chk_int(version, "version")
        ql = _chk_int(ql, "ql")
        qr = _chk_int(qr, "qr")
        if not (0 <= version < len(self.roots)):
            raise IndexError("version out of range")
        if not (0 <= ql <= qr < self.n):
            raise ValueError("invalid range")
        return self._query(self.roots[version], 0, self.n - 1, ql, qr)


class RangeKthQuery:
    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("arr must be non-empty")
        clean = [_chk_int(x, "arr element") for x in arr]
        self.n = len(clean)
        self.vals = sorted(set(clean))
        self.m = len(self.vals)
        rank = {v: i for i, v in enumerate(self.vals)}
        self.pst = PersistentSegmentTree([0] * self.m)
        for x in clean:
            self.pst.add(len(self.pst.roots) - 1, rank[x], 1)

    def kth_smallest(self, ql: int, qr: int, k: int) -> int:
        ql = _chk_int(ql, "ql")
        qr = _chk_int(qr, "qr")
        k = _chk_int(k, "k")
        if not (0 <= ql <= qr < self.n):
            raise ValueError("invalid range")
        if not (1 <= k <= qr - ql + 1):
            raise ValueError("k out of range")
        left_node = self.pst.roots[ql]
        right_node = self.pst.roots[qr + 1]
        l, r = 0, self.m - 1
        while l < r:
            m = (l + r) // 2
            cnt_left = right_node.left.val - left_node.left.val
            if k <= cnt_left:
                left_node, right_node = left_node.left, right_node.left
                r = m
            else:
                k -= cnt_left
                left_node, right_node = left_node.right, right_node.right
                l = m + 1
        return self.vals[l]
