"""Wavelet Tree V2 supporting O(log sigma) access, rank, select, quantile, and range_freq."""

from __future__ import annotations
from typing import Sequence


class _WaveletNode:
    __slots__ = ("lo", "hi", "mid", "pref", "left", "right")

    def __init__(self, seq: list[int], lo: int, hi: int):
        self.lo = lo
        self.hi = hi
        self.mid = (lo + hi) // 2
        self.pref: list[int] = []
        self.left: _WaveletNode | None = None
        self.right: _WaveletNode | None = None
        if lo == hi or not seq:
            return
        pref = [0] * (len(seq) + 1)
        left_seq = []
        right_seq = []
        cnt = 0
        for i, v in enumerate(seq):
            if v <= self.mid:
                cnt += 1
                left_seq.append(v)
            else:
                right_seq.append(v)
            pref[i + 1] = cnt
        self.pref = pref
        if left_seq:
            self.left = _WaveletNode(left_seq, lo, self.mid)
        if right_seq:
            self.right = _WaveletNode(right_seq, self.mid + 1, hi)


class WaveletTree:
    def __init__(self, data: Sequence[int]):
        if not data:
            raise ValueError("Input sequence must be non-empty.")
        vals = []
        for x in data:
            if isinstance(x, bool) or not isinstance(x, int):
                raise TypeError("WaveletTree elements must be integers.")
            vals.append(x)
        self.n = len(vals)
        self.lo = min(vals)
        self.hi = max(vals)
        self.root = _WaveletNode(vals, self.lo, self.hi)

    def access(self, idx: int) -> int:
        if isinstance(idx, bool) or not isinstance(idx, int) or not (0 <= idx < self.n):
            raise IndexError("Index out of range.")
        node = self.root
        pos = idx
        while node.lo != node.hi:
            in_left = node.pref[pos + 1] - node.pref[pos]
            if in_left:
                pos = node.pref[pos]
                node = node.left  # type: ignore[assignment]
            else:
                pos = pos - node.pref[pos]
                node = node.right  # type: ignore[assignment]
        return node.lo

    def rank(self, val: int, end: int) -> int:
        if isinstance(val, bool) or isinstance(end, bool) or not isinstance(val, int) or not isinstance(end, int):
            raise TypeError("val and end must be integers (not bool).")
        if end < 0 or end > self.n:
            raise ValueError("end must be in [0, n].")
        if val < self.lo or val > self.hi or end == 0:
            return 0
        node = self.root
        pos = end
        while node is not None and node.lo != node.hi:
            if val <= node.mid:
                pos = node.pref[pos]
                node = node.left
            else:
                pos = pos - node.pref[pos]
                node = node.right
        return pos if node is not None else 0

    def select(self, val: int, k: int) -> int:
        """Return the 0-based index of the k-th (1-indexed) occurrence of val, or -1 if fewer than k exist."""
        if isinstance(val, bool) or isinstance(k, bool) or not isinstance(val, int) or not isinstance(k, int):
            raise TypeError("val and k must be integers (not bool).")
        if k <= 0:
            raise ValueError("k must be >= 1.")
        total = self.rank(val, self.n)
        if k > total:
            return -1
        # Binary search over rank(val, mid) >= k in O(log n * log sigma)
        lo, hi = 1, self.n
        while lo < hi:
            mid = (lo + hi) // 2
            if self.rank(val, mid) >= k:
                hi = mid
            else:
                lo = mid + 1
        return lo - 1

    def quantile(self, left: int, right: int, k: int) -> int:
        if not (0 <= left < right <= self.n):
            raise ValueError("Invalid slice [left, right).")
        if not (1 <= k <= right - left):
            raise ValueError("k out of range for slice.")
        node = self.root
        l, r, rem = left, right, k
        while node.lo != node.hi:
            left_cnt = node.pref[r] - node.pref[l]
            if rem <= left_cnt:
                l = node.pref[l]
                r = node.pref[r]
                node = node.left  # type: ignore[assignment]
            else:
                rem -= left_cnt
                l = l - node.pref[l]
                r = r - node.pref[r]
                node = node.right  # type: ignore[assignment]
        return node.lo

    def range_freq(self, left: int, right: int, low: int, high: int) -> int:
        if not (0 <= left <= right <= self.n):
            raise ValueError("Invalid slice [left, right).")
        if left == right or low > high or high < self.lo or low > self.hi:
            return 0

        def _rec(node: _WaveletNode | None, l: int, r: int) -> int:
            if node is None or l >= r or node.hi < low or node.lo > high:
                return 0
            if low <= node.lo and node.hi <= high:
                return r - l
            lb, rb = node.pref[l], node.pref[r]
            return _rec(node.left, lb, rb) + _rec(node.right, l - lb, r - rb)

        return _rec(self.root, left, right)
