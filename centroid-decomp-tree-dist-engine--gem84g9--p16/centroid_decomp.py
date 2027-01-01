#!/usr/bin/env python3
"""
P16: Tree Centroid Decomposition Engine for Dynamic O(log N) Nearest-Marked-Node Queries
Batch: 20270101-gem-84g9 (gem84g9)
"""
from collections import deque
import random
import time

INF = 10 ** 9


class CentroidDecomposition:
    def __init__(self, n: int, edges):
        self.n = n
        self.adj = [[] for _ in range(n)]
        for u, v in edges:
            self.adj[u].append(v)
            self.adj[v].append(u)
        self.removed = [False] * n
        self.sub = [0] * n
        self.c_parent = [-1] * n
        # ancestors[u] = list of (centroid, dist(u, centroid)) from u up the centroid tree
        self.ancestors = [[] for _ in range(n)]
        self.best = [INF] * n
        if n > 0:
            self._build(0, -1)

    def _get_subtree(self, start: int):
        order = []
        parent = {start: -1}
        stack = [start]
        while stack:
            u = stack.pop()
            order.append(u)
            for v in self.adj[u]:
                if not self.removed[v] and v != parent[u]:
                    parent[v] = u
                    stack.append(v)
        for u in reversed(order):
            s = 1
            for v in self.adj[u]:
                if not self.removed[v] and v != parent[u]:
                    s += self.sub[v]
            self.sub[u] = s
        return order, parent

    def _find_centroid(self, start: int) -> int:
        order, parent = self._get_subtree(start)
        total = self.sub[start]
        for u in order:
            max_comp = total - self.sub[u]
            for v in self.adj[u]:
                if not self.removed[v] and v != parent[u]:
                    if self.sub[v] > max_comp:
                        max_comp = self.sub[v]
            if max_comp * 2 <= total:
                return u
        return start

    def _record_dists(self, centroid: int):
        q = deque([(centroid, -1, 0)])
        while q:
            u, p, d = q.popleft()
            self.ancestors[u].append((centroid, d))
            for v in self.adj[u]:
                if not self.removed[v] and v != p:
                    q.append((v, u, d + 1))

    def _build(self, start: int, p_cent: int):
        c = self._find_centroid(start)
        self.c_parent[c] = p_cent
        self._record_dists(c)
        self.removed[c] = True
        for v in self.adj[c]:
            if not self.removed[v]:
                self._build(v, c)

    def mark(self, u: int):
        for c, d in self.ancestors[u]:
            if d < self.best[c]:
                self.best[c] = d

    def query_nearest(self, u: int) -> int:
        ans = INF
        for c, d in self.ancestors[u]:
            cand = self.best[c] + d
            if cand < ans:
                ans = cand
        return ans


def _bfs_nearest(adj, marked, start):
    if not marked:
        return INF
    dist = [-1] * len(adj)
    dist[start] = 0
    q = deque([start])
    while q:
        u = q.popleft()
        if u in marked:
            return dist[u]
        for v in adj[u]:
            if dist[v] == -1:
                dist[v] = dist[u] + 1
                q.append(v)
    return INF


def self_test():
    rng = random.Random(8401)
    # 1. 3,000-step differential fuzz on random 120-node tree
    n = 120
    edges = [(i, rng.randrange(i)) for i in range(1, n)]
    cd = CentroidDecomposition(n, edges)
    marked = set()
    for step in range(3000):
        if step % 30 == 0 or rng.random() < 0.05:
            u = rng.randrange(n)
            cd.mark(u)
            marked.add(u)
        qnode = rng.randrange(n)
        got = cd.query_nearest(qnode)
        exp = _bfs_nearest(cd.adj, marked, qnode)
        assert got == exp, f"Mismatch at step {step}: got={got}, exp={exp}"

    # 2. Micro-benchmark on 4,000-node tree + 4,000 queries
    n2 = 4000
    edges2 = [(i, rng.randrange(i)) for i in range(1, n2)]
    t0 = time.perf_counter()
    cd2 = CentroidDecomposition(n2, edges2)
    t_build = (time.perf_counter() - t0) * 1000
    for u in rng.sample(range(n2), 40):
        cd2.mark(u)
    t1 = time.perf_counter()
    s = sum(cd2.query_nearest(rng.randrange(n2)) for _ in range(4000))
    t_q = (time.perf_counter() - t1) * 1000
    assert s > 0
    print(f"CENTROID DECOMP SELF-TEST PASS: fuzz=3000 steps (0 diffs), build_4k_ms={t_build:.2f}, query_4k_ms={t_q:.2f}")


if __name__ == "__main__":
    self_test()
