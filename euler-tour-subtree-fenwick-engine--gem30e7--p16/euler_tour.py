#!/usr/bin/env python3
"""Iterative Euler Tour Tree Flattening + Fenwick Tree (BIT) Subtree Query Engine."""
from __future__ import annotations
import argparse
from collections import deque
import random
import sys
from typing import Iterable, List, Sequence, Tuple

class EulerTourFenwick:
    """Flattens a rooted tree iteratively for O(log n) point updates, subtree sums, and O(1) ancestor checks."""

    def __init__(self, n: int, edges: Sequence[Tuple[int, int]], values: Sequence[int], root: int = 0) -> None:
        if n <= 0:
            raise ValueError("n must be positive")
        if len(values) != n:
            raise ValueError("values length must equal n")
        if not (0 <= root < n):
            raise ValueError(f"root {root} out of range [0, {n - 1}]")
        if len(edges) != n - 1:
            raise ValueError(f"tree must have exactly n-1={n - 1} edges, got {len(edges)}")

        adj: List[List[int]] = [[] for _ in range(n)]
        for u, v in edges:
            if not (0 <= u < n and 0 <= v < n):
                raise ValueError(f"edge ({u}, {v}) out of range")
            if u == v:
                raise ValueError(f"self-loop on node {u}")
            adj[u].append(v)
            adj[v].append(u)

        self.n = n
        self.root = root
        self.tin = [0] * n
        self.tout = [0] * n
        self.values = list(values)
        self._bit = [0] * (n + 1)

        # Iterative DFS Euler Tour (immune to Python recursion limit)
        parent = [-1] * n
        visited = [False] * n
        timer = 0
        # Stack items: (node, state) where state 0 = enter, 1 = exit
        stack: List[Tuple[int, int]] = [(root, 0)]
        visited[root] = True
        while stack:
            u, state = stack.pop()
            if state == 0:
                timer += 1
                self.tin[u] = timer
                stack.append((u, 1))
                for v in reversed(adj[u]):
                    if v == parent[u]:
                        continue
                    if visited[v]:
                        raise ValueError("graph contains a cycle")
                    visited[v] = True
                    parent[v] = u
                    stack.append((v, 0))
            else:
                self.tout[u] = timer

        if timer != n:
            raise ValueError("graph is disconnected")

        # O(n) Fenwick build
        arr = [0] * (n + 1)
        for u in range(n):
            arr[self.tin[u]] = self.values[u]
        for i in range(1, n + 1):
            self._bit[i] += arr[i]
            j = i + (i & -i)
            if j <= n:
                self._bit[j] += self._bit[i]

    def _check_node(self, u: int) -> None:
        if not (0 <= u < self.n):
            raise IndexError(f"node {u} out of range [0, {self.n - 1}]")

    def _bit_add(self, idx: int, delta: int) -> None:
        n = self.n
        while idx <= n:
            self._bit[idx] += delta
            idx += idx & -idx

    def _bit_prefix(self, idx: int) -> int:
        s = 0
        while idx > 0:
            s += self._bit[idx]
            idx -= idx & -idx
        return s

    def point_add(self, u: int, delta: int) -> None:
        self._check_node(u)
        self.values[u] += delta
        self._bit_add(self.tin[u], delta)

    def point_set(self, u: int, val: int) -> None:
        self._check_node(u)
        delta = val - self.values[u]
        self.values[u] = val
        self._bit_add(self.tin[u], delta)

    def subtree_sum(self, u: int) -> int:
        self._check_node(u)
        return self._bit_prefix(self.tout[u]) - self._bit_prefix(self.tin[u] - 1)

    def is_ancestor(self, u: int, v: int) -> bool:
        self._check_node(u)
        self._check_node(v)
        return self.tin[u] <= self.tin[v] and self.tout[v] <= self.tout[u]


def _naive_oracle(n: int, edges: Sequence[Tuple[int, int]], values: List[int], root: int):
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    children: List[List[int]] = [[] for _ in range(n)]
    parent = [-1] * n
    q = deque([root])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v != parent[u]:
                parent[v] = u
                children[u].append(v)
                q.append(v)

    def sub_sum(u: int) -> int:
        s = 0
        st = [u]
        while st:
            x = st.pop()
            s += values[x]
            st.extend(children[x])
        return s

    def is_anc(u: int, v: int) -> bool:
        cur = v
        while cur != -1:
            if cur == u:
                return True
            cur = parent[cur]
        return False

    return sub_sum, is_anc


def run_self_test() -> int:
    rng = random.Random(3016)
    total_queries = 0

    # 1. Differential tests on 10 random trees (n=60, 150 queries each = 1,500 queries)
    for t in range(10):
        n = 60
        edges = [(rng.randrange(i), i) for i in range(1, n)]
        vals = [rng.randint(-100, 100) for _ in range(n)]
        root = rng.randrange(n)
        eng = EulerTourFenwick(n, edges, vals, root=root)
        oracle_vals = list(vals)
        sub_sum, is_anc = _naive_oracle(n, edges, oracle_vals, root)
        for _ in range(150):
            op = rng.randrange(4)
            u = rng.randrange(n)
            if op == 0:
                d = rng.randint(-50, 50)
                eng.point_add(u, d)
                oracle_vals[u] += d
            elif op == 1:
                nv = rng.randint(-100, 100)
                eng.point_set(u, nv)
                oracle_vals[u] = nv
            elif op == 2:
                assert eng.subtree_sum(u) == sub_sum(u), f"subtree_sum mismatch on tree {t}, u={u}"
            else:
                v = rng.randrange(n)
                assert eng.is_ancestor(u, v) == is_anc(u, v), f"is_ancestor mismatch ({u},{v})"
            total_queries += 1

    # 2. Deep path graph (n=5000, exceeds default Python recursion limit ~1000)
    deep_n = 5000
    deep_edges = [(i, i + 1) for i in range(deep_n - 1)]
    deep_vals = [1] * deep_n
    deep_eng = EulerTourFenwick(deep_n, deep_edges, deep_vals, root=0)
    assert deep_eng.subtree_sum(0) == deep_n
    assert deep_eng.subtree_sum(2500) == 2500
    deep_eng.point_add(4999, 99)
    assert deep_eng.subtree_sum(0) == deep_n + 99
    assert deep_eng.is_ancestor(10, 4999) and not deep_eng.is_ancestor(4999, 10)

    # 3. Validation / negative tests
    for bad_fn in (
        lambda: EulerTourFenwick(0, [], []),
        lambda: EulerTourFenwick(3, [(0, 1), (1, 0)], [1, 2, 3]),  # cycle / disconnected
        lambda: EulerTourFenwick(3, [(0, 1)], [1, 2, 3]),          # missing edge
        lambda: EulerTourFenwick(2, [(0, 1)], [1, 2], root=5),     # invalid root
    ):
        try:
            bad_fn()
            raise AssertionError("Expected ValueError")
        except ValueError:
            pass

    print(f"SELF-TEST PASSED: {total_queries} differential queries + deep path (n={deep_n}) + 4 negative checks verified.")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser(description="Iterative Euler Tour + Fenwick Tree Subtree Engine")
    ap.add_argument("--self-test", action="store_true", help="Run differential & edge-case tests")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    ap.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
