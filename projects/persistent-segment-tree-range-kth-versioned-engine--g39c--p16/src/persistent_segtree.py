from dataclasses import dataclass
from typing import List, Optional


@dataclass(slots=True)
class _Node:
    val: int = 0
    left: Optional["_Node"] = None
    right: Optional["_Node"] = None


class PersistentSegmentTree:
    """Immutable versioned segment tree supporting O(log N) point updates and historical range sums."""

    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("Initial array must be non-empty")
        self.n = len(arr)
        self._roots: List[_Node] = [self._build(arr, 0, self.n - 1)]

    def _build(self, arr: List[int], lo: int, hi: int) -> _Node:
        if lo == hi:
            return _Node(val=int(arr[lo]))
        mid = (lo + hi) // 2
        ln = self._build(arr, lo, mid)
        rn = self._build(arr, mid + 1, hi)
        return _Node(val=ln.val + rn.val, left=ln, right=rn)

    def _update(self, node: _Node, lo: int, hi: int, idx: int, delta: int) -> _Node:
        if lo == hi:
            return _Node(val=node.val + delta)
        mid = (lo + hi) // 2
        if idx <= mid:
            ln = self._update(node.left, lo, mid, idx, delta)
            rn = node.right
        else:
            ln = node.left
            rn = self._update(node.right, mid + 1, hi, idx, delta)
        return _Node(val=ln.val + rn.val, left=ln, right=rn)

    def _query(self, node: _Node, lo: int, hi: int, ql: int, qr: int) -> int:
        if qr < lo or hi < ql:
            return 0
        if ql <= lo and hi <= qr:
            return node.val
        mid = (lo + hi) // 2
        return self._query(node.left, lo, mid, ql, qr) + self._query(node.right, mid + 1, hi, ql, qr)

    @property
    def version_count(self) -> int:
        return len(self._roots)

    def add(self, version: int, idx: int, delta: int) -> int:
        if not (0 <= version < len(self._roots)):
            raise IndexError("Invalid version")
        if not (0 <= idx < self.n):
            raise IndexError("Index out of range")
        new_root = self._update(self._roots[version], 0, self.n - 1, idx, int(delta))
        self._roots.append(new_root)
        return len(self._roots) - 1

    def range_sum(self, version: int, left: int, right: int) -> int:
        if not (0 <= version < len(self._roots)):
            raise IndexError("Invalid version")
        if not (0 <= left <= right < self.n):
            raise IndexError("Query range out of bounds")
        return self._query(self._roots[version], 0, self.n - 1, left, right)


class SubarrayKthOrderTree:
    """Chairman Tree for O(log N) k-th smallest element queries on any static subarray [left, right]."""

    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("Array must be non-empty")
        self.n = len(arr)
        self.coords = sorted(set(arr))
        self.m = len(self.coords)
        rank = {v: i for i, v in enumerate(self.coords)}
        self.pst = PersistentSegmentTree([0] * self.m)
        for v in arr:
            self.pst.add(self.pst.version_count - 1, rank[v], 1)

    def kth_smallest(self, left: int, right: int, k: int) -> int:
        """Return 1-indexed k-th smallest element in arr[left..right] inclusive."""
        if not (0 <= left <= right < self.n):
            raise IndexError("Subarray bounds out of range")
        if not (1 <= k <= right - left + 1):
            raise ValueError("k out of range for subarray length")
        u = self.pst._roots[left]
        v = self.pst._roots[right + 1]
        lo, hi = 0, self.m - 1
        while lo < hi:
            mid = (lo + hi) // 2
            left_cnt = v.left.val - u.left.val
            if k <= left_cnt:
                u, v = u.left, v.left
                hi = mid
            else:
                k -= left_cnt
                u, v = u.right, v.right
                lo = mid + 1
        return self.coords[lo]
