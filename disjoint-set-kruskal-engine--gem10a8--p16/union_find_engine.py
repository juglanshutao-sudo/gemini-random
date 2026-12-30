#!/usr/bin/env python3
"""Disjoint-Set Union (Union-Find with Path Compression + Rollback DSU) & Kruskal MST Engine (V3)."""
from __future__ import annotations

import argparse
import heapq
import json
import random
import time


class UnionFind:
    """Standard Disjoint-Set Union with path halving & union by rank: amortized O(alpha(n))."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self.n = n
        self.parent = list(range(n))
        self.rank = [0] * n
        self.components = n

    def _check(self, x: int) -> None:
        if x < 0 or x >= self.n:
            raise IndexError(f"Node index {x} out of range [0, {self.n})")

    def find(self, x: int) -> int:
        self._check(x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True

    def connected(self, a: int, b: int) -> bool:
        return self.find(a) == self.find(b)


class RollbackDSU:
    """Persistent/Rollback Disjoint-Set Union (union by size, no path compression): O(log n) ops + O(1) rollback."""

    def __init__(self, n: int) -> None:
        if n < 0:
            raise ValueError("n must be non-negative")
        self.n = n
        self.parent = list(range(n))
        self.size = [1] * n
        self.components = n
        self._history: list[tuple[int, int, int]] = []

    def _check(self, x: int) -> None:
        if x < 0 or x >= self.n:
            raise IndexError(f"Node index {x} out of range [0, {self.n})")

    def find(self, x: int) -> int:
        self._check(x)
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def snapshot(self) -> int:
        return len(self._history)

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            self._history.append((-1, -1, 0))
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self._history.append((rb, ra, self.size[ra]))
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.components -= 1
        return True

    def rollback(self, snap: int) -> None:
        if snap < 0 or snap > len(self._history):
            raise ValueError(f"Invalid snapshot {snap} (valid range: 0..{len(self._history)})")
        while len(self._history) > snap:
            rb, ra, old_sz = self._history.pop()
            if rb != -1:
                self.parent[rb] = rb
                self.size[ra] = old_sz
                self.components += 1


def kruskal_mst(n: int, edges: list[tuple[float, int, int]]) -> tuple[float, list[tuple[float, int, int]]]:
    """Return (total_weight, chosen_edges) for minimum spanning forest."""
    uf = UnionFind(n)
    chosen: list[tuple[float, int, int]] = []
    total = 0.0
    for w, u, v in sorted(edges, key=lambda e: e[0]):
        if uf.union(u, v):
            chosen.append((w, u, v))
            total += w
            if len(chosen) == max(0, n - 1):
                break
    return total, chosen


def _prim_mst_weight(n: int, edges: list[tuple[float, int, int]]) -> float:
    adj: list[list[tuple[float, int]]] = [[] for _ in range(n)]
    for w, u, v in edges:
        adj[u].append((w, v))
        adj[v].append((w, u))
    seen = [False] * n
    total = 0.0
    for start in range(n):
        if seen[start]:
            continue
        pq: list[tuple[float, int]] = [(0.0, start)]
        while pq:
            w, u = heapq.heappop(pq)
            if seen[u]:
                continue
            seen[u] = True
            total += w
            for nw, v in adj[u]:
                if not seen[v]:
                    heapq.heappush(pq, (nw, v))
    return total


def self_test() -> int:
    rng = random.Random(42)
    # 1. Edge cases: n=0, n=1, negative weights, bounds check
    assert kruskal_mst(0, []) == (0.0, [])
    assert kruskal_mst(1, []) == (0.0, [])
    w_neg, e_neg = kruskal_mst(3, [(-5.0, 0, 1), (2.0, 1, 2), (10.0, 0, 2)])
    assert abs(w_neg - (-3.0)) < 1e-9 and len(e_neg) == 2
    uf_chk = UnionFind(3)
    try:
        uf_chk.find(-1)
        raise AssertionError("Expected IndexError for negative node index")
    except IndexError:
        pass

    # 2. Fuzz Kruskal vs Prim across 100 random graphs (including disconnected)
    for _ in range(100):
        n = rng.randint(5, 35)
        m = rng.randint(0, n * 3)
        edges = [(round(rng.uniform(-20.0, 50.0), 3), rng.randrange(n), rng.randrange(n)) for _ in range(m)]
        kw, _ = kruskal_mst(n, edges)
        pw = _prim_mst_weight(n, edges)
        assert abs(kw - pw) < 1e-6, f"MST mismatch: Kruskal={kw} vs Prim={pw}"

    # 3. RollbackDSU nested snapshot + no-op union rollback + invalid snap guard
    dsu = RollbackDSU(6)
    dsu.union(0, 1)
    s1 = dsu.snapshot()
    dsu.union(0, 1)  # no-op union
    dsu.union(1, 2)
    s2 = dsu.snapshot()
    dsu.union(3, 4)
    assert dsu.components == 3
    dsu.rollback(s2)
    assert dsu.components == 4 and dsu.find(0) == dsu.find(2)
    dsu.rollback(s1)
    assert dsu.components == 5 and dsu.find(0) != dsu.find(2)
    try:
        dsu.rollback(-1)
        raise AssertionError("Expected ValueError for negative snap")
    except ValueError:
        pass

    # 4. Performance benchmark: 20,000 nodes, 100,000 edges
    n_big, m_big = 20_000, 100_000
    big_edges = [(rng.random(), rng.randrange(n_big), rng.randrange(n_big)) for _ in range(m_big)]
    t0 = time.perf_counter()
    bw, bchosen = kruskal_mst(n_big, big_edges)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(json.dumps({
        "status": "PASS",
        "fuzz_trials": 100,
        "edge_cases": "PASS (n=0, n=1, negative weights, bounds, nested rollback)",
        "bench_20k_100k_ms": round(dt_ms, 2),
        "bench_mst_edges": len(bchosen),
        "bench_mst_weight": round(bw, 3),
    }, indent=2))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Union-Find, Rollback DSU & Kruskal MST Engine")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    raise SystemExit(self_test())
