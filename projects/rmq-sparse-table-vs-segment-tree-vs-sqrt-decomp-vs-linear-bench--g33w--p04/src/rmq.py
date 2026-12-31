"""Exact Range Minimum Query (RMQ) structures: LinearScan, SqrtDecomp, SegmentTree, SparseTable."""
from __future__ import annotations
import math
from typing import List


class LinearRMQ:
    def __init__(self, arr: List[int]):
        self.a = list(arr)

    def query(self, l: int, r: int) -> int:
        return min(self.a[l : r + 1])

    def update(self, idx: int, val: int) -> None:
        self.a[idx] = val


class SqrtDecompRMQ:
    def __init__(self, arr: List[int]):
        self.a = list(arr)
        self.n = len(arr)
        self.bs = max(1, int(math.isqrt(self.n)))
        self.blocks = [min(self.a[i : i + self.bs]) for i in range(0, self.n, self.bs)]

    def query(self, l: int, r: int) -> int:
        bs = self.bs
        bl, br = l // bs, r // bs
        if bl == br:
            return min(self.a[l : r + 1])
        ans = min(self.a[l : (bl + 1) * bs])
        if bl + 1 < br:
            m = min(self.blocks[bl + 1 : br])
            if m < ans:
                ans = m
        tail = min(self.a[br * bs : r + 1])
        return tail if tail < ans else ans

    def update(self, idx: int, val: int) -> None:
        self.a[idx] = val
        b = idx // self.bs
        s = b * self.bs
        self.blocks[b] = min(self.a[s : min(self.n, s + self.bs)])


class SegmentTreeRMQ:
    def __init__(self, arr: List[int]):
        self.n = len(arr)
        t = [0] * (2 * self.n)
        t[self.n :] = arr
        for i in range(self.n - 1, 0, -1):
            a, b = t[i << 1], t[(i << 1) | 1]
            t[i] = a if a < b else b
        self.t = t

    def query(self, l: int, r: int) -> int:
        l += self.n
        r += self.n
        t = self.t
        ans = 10**18
        while l <= r:
            if l & 1:
                if t[l] < ans:
                    ans = t[l]
                l += 1
            if not (r & 1):
                if t[r] < ans:
                    ans = t[r]
                r -= 1
            l >>= 1
            r >>= 1
        return ans

    def update(self, idx: int, val: int) -> None:
        p = idx + self.n
        t = self.t
        t[p] = val
        p >>= 1
        while p:
            a, b = t[p << 1], t[(p << 1) | 1]
            t[p] = a if a < b else b
            p >>= 1


class SparseTableRMQ:
    def __init__(self, arr: List[int]):
        self.a = list(arr)
        self._build()

    def _build(self) -> None:
        n = len(self.a)
        self.n = n
        k = n.bit_length()
        st = [list(self.a)]
        for j in range(1, k):
            prev = st[j - 1]
            step = 1 << (j - 1)
            limit = n - (1 << j) + 1
            st.append([prev[i] if prev[i] < prev[i + step] else prev[i + step] for i in range(limit)])
        self.st = st

    def query(self, l: int, r: int) -> int:
        j = (r - l + 1).bit_length() - 1
        row = self.st[j]
        a, b = row[l], row[r - (1 << j) + 1]
        return a if a < b else b

    def update(self, idx: int, val: int) -> None:
        self.a[idx] = val
        self._build()
