#!/usr/bin/env python3
"""Heavy-Light Decomposition (HLD) + Iterative Segment Tree Engine (Batch 29 P16).

Supports O(log^2 n) tree path sum & path max queries, O(log n) point updates,
and O(log n) lowest common ancestor (LCA) on arbitrary rooted trees.
"""
import argparse, math, random
from collections import deque

class HeavyLightTree:
    def __init__(self, n: int, edges, values=None, root: int = 0):
        if n <= 0:
            raise ValueError("n must be positive")
        if not (0 <= root < n):
            raise IndexError(f"root {root} out of range [0, {n})")
        self.n = n
        self.root = root
        adj = [[] for _ in range(n)]
        for u, v in edges:
            if not (0 <= u < n and 0 <= v < n) or u == v:
                raise ValueError(f"Invalid edge ({u}, {v})")
            adj[u].append(v)
            adj[v].append(u)
        if len(edges) != n - 1:
            raise ValueError("Graph must have exactly n - 1 edges to be a tree")

        # Iterative BFS order to avoid recursion limit and verify connectivity
        parent = [-1] * n
        depth = [0] * n
        order = []
        q = deque([root])
        visited = [False] * n
        visited[root] = True
        while q:
            u = q.popleft()
            order.append(u)
            for v in adj[u]:
                if not visited[v]:
                    visited[v] = True
                    parent[v] = u
                    depth[v] = depth[u] + 1
                    q.append(v)
        if len(order) != n:
            raise ValueError("Graph is not connected")

        # Compute subtree sizes & heavy child bottom-up
        size = [1] * n
        heavy = [-1] * n
        for u in reversed(order):
            best = 0
            for v in adj[u]:
                if v == parent[u]:
                    continue
                size[u] += size[v]
                if size[v] > best:
                    best = size[v]
                    heavy[u] = v

        # Decompose into heavy paths iteratively
        head = [0] * n
        pos = [0] * n
        cur_pos = 0
        stack = [(root, root)]
        while stack:
            u, h = stack.pop()
            head[u] = h
            pos[u] = cur_pos
            cur_pos += 1
            # Push light children first so heavy child is popped next (contiguous!)
            for v in adj[u]:
                if v != parent[u] and v != heavy[u]:
                    stack.append((v, v))
            if heavy[u] != -1:
                stack.append((heavy[u], h))

        self.parent = parent
        self.depth = depth
        self.head = head
        self.pos = pos

        # Iterative segment trees for sum and max
        m = 1
        while m < n:
            m <<= 1
        self._m = m
        self._sum = [0] * (2 * m)
        self._max = [-math.inf] * (2 * m)
        init_vals = values if values is not None else [0] * n
        if len(init_vals) != n:
            raise ValueError("values length must equal n")
        for u in range(n):
            p = m + pos[u]
            self._sum[p] = init_vals[u]
            self._max[p] = init_vals[u]
        for i in range(m - 1, 0, -1):
            self._sum[i] = self._sum[2 * i] + self._sum[2 * i + 1]
            self._max[i] = max(self._max[2 * i], self._max[2 * i + 1])

    def _check_node(self, u: int):
        if not (0 <= u < self.n):
            raise IndexError(f"Node {u} out of range [0, {self.n})")

    def update(self, u: int, val: int):
        self._check_node(u)
        p = self._m + self.pos[u]
        self._sum[p] = val
        self._max[p] = val
        p >>= 1
        while p:
            self._sum[p] = self._sum[2 * p] + self._sum[2 * p + 1]
            self._max[p] = max(self._max[2 * p], self._max[2 * p + 1])
            p >>= 1

    def _seg_query_sum(self, l: int, r: int) -> int:
        res = 0
        l += self._m
        r += self._m
        while l <= r:
            if l & 1:
                res += self._sum[l]; l += 1
            if not (r & 1):
                res += self._sum[r]; r -= 1
            l >>= 1; r >>= 1
        return res

    def _seg_query_max(self, l: int, r: int) -> int:
        res = -math.inf
        l += self._m
        r += self._m
        while l <= r:
            if l & 1:
                if self._max[l] > res: res = self._max[l]
                l += 1
            if not (r & 1):
                if self._max[r] > res: res = self._max[r]
                r -= 1
            l >>= 1; r >>= 1
        return res

    def lca(self, u: int, v: int) -> int:
        self._check_node(u); self._check_node(v)
        while self.head[u] != self.head[v]:
            if self.depth[self.head[u]] < self.depth[self.head[v]]:
                u, v = v, u
            u = self.parent[self.head[u]]
        return u if self.depth[u] < self.depth[v] else v

    def path_sum(self, u: int, v: int) -> int:
        self._check_node(u); self._check_node(v)
        ans = 0
        while self.head[u] != self.head[v]:
            if self.depth[self.head[u]] < self.depth[self.head[v]]:
                u, v = v, u
            ans += self._seg_query_sum(self.pos[self.head[u]], self.pos[u])
            u = self.parent[self.head[u]]
        if self.depth[u] > self.depth[v]:
            u, v = v, u
        ans += self._seg_query_sum(self.pos[u], self.pos[v])
        return ans

    def path_max(self, u: int, v: int) -> int:
        self._check_node(u); self._check_node(v)
        ans = -math.inf
        while self.head[u] != self.head[v]:
            if self.depth[self.head[u]] < self.depth[self.head[v]]:
                u, v = v, u
            ans = max(ans, self._seg_query_max(self.pos[self.head[u]], self.pos[u]))
            u = self.parent[self.head[u]]
        if self.depth[u] > self.depth[v]:
            u, v = v, u
        ans = max(ans, self._seg_query_max(self.pos[u], self.pos[v]))
        return ans

def _naive_path(n, edges, vals, u, v):
    adj = [[] for _ in range(n)]
    for a, b in edges:
        adj[a].append(b); adj[b].append(a)
    par = [-1] * n
    vis = [False] * n
    vis[u] = True
    q = deque([u])
    while q:
        cur = q.popleft()
        if cur == v: break
        for nxt in adj[cur]:
            if not vis[nxt]:
                vis[nxt] = True; par[nxt] = cur; q.append(nxt)
    nodes = []
    cur = v
    while cur != -1:
        nodes.append(cur); cur = par[cur]
    return sum(vals[x] for x in nodes), max(vals[x] for x in nodes)

def self_test():
    rng = random.Random(2916)
    n = 45
    edges = [(i, rng.randint(0, i - 1)) for i in range(1, n)]
    vals = [rng.randint(-50, 50) for _ in range(n)]
    hld = HeavyLightTree(n, edges, vals, root=0)
    queries = 0
    for _ in range(800):
        op = rng.random()
        if op < 0.3:
            u = rng.randrange(n); nv = rng.randint(-100, 100)
            vals[u] = nv; hld.update(u, nv)
        else:
            u, v = rng.randrange(n), rng.randrange(n)
            ref_s, ref_m = _naive_path(n, edges, vals, u, v)
            assert hld.path_sum(u, v) == ref_s
            assert hld.path_max(u, v) == ref_m
            queries += 2
    # Bounds check
    for bad in (-1, n):
        try:
            hld.path_sum(bad, 0)
            assert False, "Expected IndexError"
        except IndexError:
            pass
    big_neg = HeavyLightTree(2, [(0, 1)], [-10**19, -2 * 10**19])
    assert big_neg.path_max(0, 1) == -10**19
    print(f"[PASS] hld_engine self-test passed ({queries}+ differential queries + bounds & arbitrary-int checks).")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    if ap.parse_args().self_test:
        self_test()
