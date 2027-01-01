"""Linear-Time Cartesian Tree & Euler-Tour Sparse-Table O(1) RMQ Engine (P16 V2)."""
from __future__ import annotations

import math
from typing import List, Tuple, Union

Num = Union[int, float]


class CartesianTreeRMQ:
    def __init__(self, arr: List[Num]) -> None:
        cleaned: List[Num] = []
        for x in arr:
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                raise TypeError("Array elements must be int or finite float (not bool)")
            if isinstance(x, float) and not math.isfinite(x):
                raise ValueError("Array elements must be finite (no NaN/Inf)")
            cleaned.append(x)
        self.arr: List[Num] = cleaned
        n = len(self.arr)
        self.left: List[int] = [-1] * n
        self.right: List[int] = [-1] * n
        self.parent: List[int] = [-1] * n
        self.root: int = -1
        self.euler: List[int] = []
        self.depth: List[int] = []
        self.first: List[int] = [-1] * n
        self.log2: List[int] = []
        self.st: List[List[int]] = []
        if n > 0:
            self._build_cartesian_tree()
            self._build_euler_sparse_table()

    def _build_cartesian_tree(self) -> None:
        stack: List[int] = []
        for i, val in enumerate(self.arr):
            last_popped = -1
            while stack and self.arr[stack[-1]] > val:
                last_popped = stack.pop()
            if stack:
                self.right[stack[-1]] = i
                self.parent[i] = stack[-1]
            if last_popped != -1:
                self.left[i] = last_popped
                self.parent[last_popped] = i
            stack.append(i)
        self.root = stack[0]

    def _build_euler_sparse_table(self) -> None:
        n = len(self.arr)
        stack: List[Tuple[int, int, int]] = [(self.root, 0, 0)]
        while stack:
            u, d, st = stack.pop()
            if st == 0:
                if self.first[u] == -1:
                    self.first[u] = len(self.euler)
                self.euler.append(u)
                self.depth.append(d)
                if self.right[u] != -1:
                    stack.append((u, d, 2))
                    stack.append((self.right[u], d + 1, 0))
                if self.left[u] != -1:
                    stack.append((u, d, 1))
                    stack.append((self.left[u], d + 1, 0))
            else:
                self.euler.append(u)
                self.depth.append(d)

        m = len(self.euler)
        self.log2 = [0] * (m + 1)
        for i in range(2, m + 1):
            self.log2[i] = self.log2[i >> 1] + 1
        k_max = self.log2[m] + 1
        self.st = [list(range(m))]
        for k in range(1, k_max):
            prev = self.st[k - 1]
            half = 1 << (k - 1)
            row = [0] * (m - (1 << k) + 1)
            for i in range(len(row)):
                a = prev[i]
                b = prev[i + half]
                row[i] = a if self.depth[a] <= self.depth[b] else b
            self.st.append(row)

    def rmq_index(self, l: int, r: int) -> int:
        n = len(self.arr)
        if n == 0:
            raise ValueError("Empty array")
        if l < 0 or r >= n or l > r:
            raise IndexError(f"Invalid range [{l}, {r}] for length {n}")
        i = self.first[l]
        j = self.first[r]
        if i > j:
            i, j = j, i
        k = self.log2[j - i + 1]
        a = self.st[k][i]
        b = self.st[k][j - (1 << k) + 1]
        pos = a if self.depth[a] <= self.depth[b] else b
        return self.euler[pos]

    def rmq_value(self, l: int, r: int) -> Num:
        return self.arr[self.rmq_index(l, r)]

    def inorder_indices(self) -> List[int]:
        if self.root == -1:
            return []
        res: List[int] = []
        stack: List[int] = []
        cur = self.root
        while stack or cur != -1:
            while cur != -1:
                stack.append(cur)
                cur = self.left[cur]
            cur = stack.pop()
            res.append(cur)
            cur = self.right[cur]
        return res

    def verify_invariants(self) -> bool:
        n = len(self.arr)
        if n == 0:
            return self.root == -1 and len(self.euler) == 0
        if self.inorder_indices() != list(range(n)):
            return False
        for u in range(n):
            for ch in (self.left[u], self.right[u]):
                if ch != -1:
                    if self.arr[u] > self.arr[ch] or self.parent[ch] != u:
                        return False
        if len(self.euler) != 2 * n - 1 or len(self.depth) != 2 * n - 1:
            return False
        if self.euler[0] != self.root or self.depth[0] != 0:
            return False
        for u in range(n):
            pos = self.first[u]
            if not (0 <= pos < len(self.euler)) or self.euler[pos] != u:
                return False
        return True
