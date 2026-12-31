#!/usr/bin/env python3
"""
P16: Cartesian Tree O(n) Monotonic-Stack Builder & Binary-Lifting LCA-RMQ Engine
Batch: 20261231-gem-68q2 (gem68q2)
"""
import argparse
import random
import sys
import time


class CartesianTree:
    """Min-Cartesian Tree built in O(n) time using a monotonic stack, with O(log n) binary-lifting LCA RMQ."""

    def __init__(self, arr):
        if not arr:
            raise ValueError("Input array must be non-empty")
        self.arr = list(arr)
        self.n = len(self.arr)
        self.left = [-1] * self.n
        self.right = [-1] * self.n
        self.parent = [-1] * self.n
        self.root = self._build()
        self.depth = [0] * self.n
        self.log = max(1, (self.n).bit_length())
        self.up = [[-1] * self.n for _ in range(self.log)]
        self._prep_lca()

    def _build(self) -> int:
        stack = []
        for i, v in enumerate(self.arr):
            last = -1
            while stack and self.arr[stack[-1]] > v:
                last = stack.pop()
            if stack:
                p = stack[-1]
                self.right[p] = i
                self.parent[i] = p
            if last != -1:
                self.left[i] = last
                self.parent[last] = i
            stack.append(i)
        return stack[0]

    def _prep_lca(self):
        # Iterative BFS from root to avoid recursion depth limits on large n
        q = [self.root]
        self.depth[self.root] = 0
        self.up[0][self.root] = self.root
        head = 0
        while head < len(q):
            u = q[head]; head += 1
            for ch in (self.left[u], self.right[u]):
                if ch != -1:
                    self.depth[ch] = self.depth[u] + 1
                    self.up[0][ch] = u
                    q.append(ch)
        for k in range(1, self.log):
            prev = self.up[k - 1]
            cur = self.up[k]
            for i in range(self.n):
                cur[i] = prev[prev[i]]

    def lca(self, u: int, v: int) -> int:
        if self.depth[u] < self.depth[v]:
            u, v = v, u
        diff = self.depth[u] - self.depth[v]
        bit = 0
        while diff:
            if diff & 1:
                u = self.up[bit][u]
            diff >>= 1
            bit += 1
        if u == v:
            return u
        for k in range(self.log - 1, -1, -1):
            if self.up[k][u] != self.up[k][v]:
                u = self.up[k][u]
                v = self.up[k][v]
        return self.up[0][u]

    def rmq_index(self, l: int, r: int) -> int:
        if not (0 <= l <= r < self.n):
            raise IndexError(f"Invalid range [{l}, {r}] for n={self.n}")
        return self.lca(l, r)

    def rmq_value(self, l: int, r: int):
        return self.arr[self.rmq_index(l, r)]

    def inorder(self) -> list:
        res, stack, cur = [], [], self.root
        while stack or cur != -1:
            while cur != -1:
                stack.append(cur)
                cur = self.left[cur]
            cur = stack.pop()
            res.append(cur)
            cur = self.right[cur]
        return res

    def verify_invariants(self) -> bool:
        if self.inorder() != list(range(self.n)):
            return False
        for i in range(self.n):
            for ch in (self.left[i], self.right[i]):
                if ch != -1:
                    if self.parent[ch] != i or self.arr[ch] < self.arr[i]:
                        return False
        return True


def self_test() -> int:
    rng = random.Random(68016)
    # 1. Differential fuzz test: 3,000 random RMQ queries across 30 random arrays (with duplicates & negatives)
    queries_checked = 0
    for _ in range(30):
        n = rng.randint(1, 120)
        arr = [rng.randint(-50, 50) for _ in range(n)]
        ct = CartesianTree(arr)
        assert ct.verify_invariants(), "Cartesian Tree invariant violated!"
        for _ in range(100):
            a = rng.randrange(n)
            b = rng.randrange(n)
            l, r = (a, b) if a <= b else (b, a)
            got = ct.rmq_value(l, r)
            exp = min(arr[l:r + 1])
            assert got == exp, f"RMQ mismatch on [{l},{r}]: got {got}, exp {exp}"
            queries_checked += 1

    # 2. Micro-benchmark: O(n) build on 50,000 integers
    big = [rng.randint(0, 10**6) for _ in range(50000)]
    t0 = time.perf_counter()
    ct_big = CartesianTree(big)
    build_ms = (time.perf_counter() - t0) * 1000.0
    assert ct_big.verify_invariants()
    print(f"CARTESIAN TREE SELF-TEST PASS: fuzz_rmq={queries_checked}, build_50k_ms={build_ms:.2f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Cartesian Tree O(n) Builder & LCA-RMQ Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        sys.exit(self_test())
    ap.error("Use --self-test to run differential fuzzing & micro-benchmark")


if __name__ == "__main__":
    main()
