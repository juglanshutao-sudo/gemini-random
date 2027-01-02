from typing import List
import math


def _validate_range(l: int, r: int, n: int) -> None:
    if n <= 0:
        raise ValueError("RMQ array is empty.")
    if l < 0 or r >= n or l > r:
        raise ValueError(f"Invalid query range [{l}, {r}] for array length {n}.")


def _validate_index(idx: int, n: int) -> None:
    if n <= 0 or idx < 0 or idx >= n:
        raise ValueError(f"Invalid index {idx} for array length {n}.")


class LinearRMQ:
    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("RMQ requires a non-empty array.")
        self.arr = list(arr)

    def query(self, l: int, r: int) -> int:
        _validate_range(l, r, len(self.arr))
        return min(self.arr[l : r + 1])

    def update(self, idx: int, val: int) -> None:
        _validate_index(idx, len(self.arr))
        self.arr[idx] = val


class SqrtDecompRMQ:
    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("RMQ requires a non-empty array.")
        self.arr = list(arr)
        self.n = len(arr)
        self.b = max(1, int(math.isqrt(self.n)))
        self.nb = (self.n + self.b - 1) // self.b
        self.blocks = [min(self.arr[i * self.b : min(self.n, (i + 1) * self.b)]) for i in range(self.nb)]

    def query(self, l: int, r: int) -> int:
        _validate_range(l, r, self.n)
        bl, br = l // self.b, r // self.b
        if bl == br:
            return min(self.arr[l : r + 1])
        ans = min(self.arr[l : (bl + 1) * self.b])
        for blk in range(bl + 1, br):
            v = self.blocks[blk]
            if v < ans:
                ans = v
        tail = min(self.arr[br * self.b : r + 1])
        return tail if tail < ans else ans

    def update(self, idx: int, val: int) -> None:
        _validate_index(idx, self.n)
        self.arr[idx] = val
        blk = idx // self.b
        self.blocks[blk] = min(self.arr[blk * self.b : min(self.n, (blk + 1) * self.b)])


class SegmentTreeRMQ:
    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("RMQ requires a non-empty array.")
        self.n = len(arr)
        self.tree = [None] * (2 * self.n)
        for i, v in enumerate(arr):
            self.tree[self.n + i] = v
        for i in range(self.n - 1, 0, -1):
            a, b = self.tree[2 * i], self.tree[2 * i + 1]
            self.tree[i] = a if a <= b else b

    def query(self, l: int, r: int) -> int:
        _validate_range(l, r, self.n)
        l += self.n
        r += self.n
        ans = None
        while l <= r:
            if l & 1:
                v = self.tree[l]
                if ans is None or v < ans:
                    ans = v
                l += 1
            if not (r & 1):
                v = self.tree[r]
                if ans is None or v < ans:
                    ans = v
                r -= 1
            l >>= 1
            r >>= 1
        return ans

    def update(self, idx: int, val: int) -> None:
        _validate_index(idx, self.n)
        pos = idx + self.n
        self.tree[pos] = val
        pos >>= 1
        while pos:
            a, b = self.tree[2 * pos], self.tree[2 * pos + 1]
            self.tree[pos] = a if a <= b else b
            pos >>= 1


class SparseTableRMQ:
    """Static O(1)-query RMQ. Point update triggers full O(n log n) rebuild."""

    def __init__(self, arr: List[int]):
        if not arr:
            raise ValueError("RMQ requires a non-empty array.")
        self.arr = list(arr)
        self.n = len(arr)
        self._build()

    def _build(self) -> None:
        n = self.n
        k = n.bit_length()
        st = [list(self.arr)]
        j = 1
        while (1 << j) <= n:
            prev = st[j - 1]
            half = 1 << (j - 1)
            limit = n - (1 << j) + 1
            cur = [prev[i] if prev[i] <= prev[i + half] else prev[i + half] for i in range(limit)]
            st.append(cur)
            j += 1
        self.st = st

    def query(self, l: int, r: int) -> int:
        _validate_range(l, r, self.n)
        length = r - l + 1
        j = length.bit_length() - 1
        row = self.st[j]
        a = row[l]
        b = row[r - (1 << j) + 1]
        return a if a <= b else b

    def update(self, idx: int, val: int) -> None:
        _validate_index(idx, self.n)
        self.arr[idx] = val
        self._build()
