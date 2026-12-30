#!/usr/bin/env python3
"""Dinic Max-Flow & Min-Cut Graph Engine with Iterative DFS (V3 hardened)."""
from collections import deque
import random

class Dinic:
    def __init__(self, n: int):
        self.n = n
        self.g = [[] for _ in range(n)]
        self.total_cap = 0

    def add_edge(self, u: int, v: int, cap: int):
        if cap < 0:
            raise ValueError("Edge capacity must be non-negative")
        if u == v or cap == 0:
            return
        self.total_cap += cap
        fwd = [v, cap, len(self.g[v])]
        rev = [u, 0, len(self.g[u])]
        self.g[u].append(fwd)
        self.g[v].append(rev)

    def _bfs(self, s: int, t: int):
        level = [-1] * self.n
        level[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in self.g[u]:
                if cap > 0 and level[v] == -1:
                    level[v] = level[u] + 1
                    if v == t:
                        return level
                    q.append(v)
        return level

    def _dfs_iterative(self, s: int, t: int, level, ptr) -> int:
        # Iterative DFS to avoid Python recursion limits on deep path graphs (n >= 1500)
        total = 0
        inf = max(1, self.total_cap)
        while True:
            stack = [(s, inf, None, -1)]
            found = False
            while stack:
                u, pushed, parent_edge, rev_idx = stack[-1]
                if u == t:
                    # Augment along current path on stack
                    bn = pushed
                    for i in range(1, len(stack)):
                        _, _, edge, ridx = stack[i]
                        edge[1] -= bn
                        self.g[edge[0]][ridx][1] += bn
                    total += bn
                    found = True
                    break
                advanced = False
                while ptr[u] < len(self.g[u]):
                    e = self.g[u][ptr[u]]
                    v, cap, ridx = e
                    if cap > 0 and level[v] == level[u] + 1:
                        stack.append((v, min(pushed, cap), e, ridx))
                        advanced = True
                        break
                    ptr[u] += 1
                if not advanced:
                    stack.pop()
                    if stack:
                        ptr[stack[-1][0]] += 1
            if not found:
                break
        return total

    def max_flow(self, s: int, t: int) -> int:
        if s == t:
            return 0
        flow = 0
        while True:
            level = self._bfs(s, t)
            if level[t] == -1:
                break
            ptr = [0] * self.n
            pushed = self._dfs_iterative(s, t, level, ptr)
            if pushed == 0:
                break
            flow += pushed
        return flow

    def min_cut_reachable(self, s: int):
        vis = [False] * self.n
        vis[s] = True
        q = deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in self.g[u]:
                if cap > 0 and not vis[v]:
                    vis[v] = True
                    q.append(v)
        return vis

def edmonds_karp_oracle(n, edges, s, t):
    cap = [[0] * n for _ in range(n)]
    for u, v, c in edges:
        if u != v:
            cap[u][v] += c
    flow = 0
    while True:
        parent = [-1] * n
        parent[s] = s
        q = deque([s])
        while q and parent[t] == -1:
            u = q.popleft()
            for v in range(n):
                if parent[v] == -1 and cap[u][v] > 0:
                    parent[v] = u
                    q.append(v)
        if parent[t] == -1:
            break
        push = float("inf")
        v = t
        while v != s:
            u = parent[v]
            push = min(push, cap[u][v])
            v = u
        v = t
        while v != s:
            u = parent[v]
            cap[u][v] -= push
            cap[v][u] += push
            v = u
        flow += push
    return flow

def self_test():
    rng = random.Random(3716)
    for trial in range(40):
        n = rng.randint(5, 16)
        m = rng.randint(n, n * 3)
        edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 50)) for _ in range(m)]
        s, t = 0, n - 1
        d = Dinic(n)
        for u, v, c in edges:
            d.add_edge(u, v, c)
        mf = d.max_flow(s, t)
        ok = edmonds_karp_oracle(n, edges, s, t)
        assert mf == ok, f"Trial {trial}: Dinic {mf} != EK {ok}"
        vis = d.min_cut_reachable(s)
        cut_cap = sum(c for u, v, c in edges if u != v and vis[u] and not vis[v])
        assert cut_cap == mf, f"Min-cut {cut_cap} != Max-flow {mf}"

    # Deep path graph stress test (n=1500) to verify no RecursionError + huge capacity > 10**18
    n_deep = 1500
    big_cap = 10**22 + 7
    d_deep = Dinic(n_deep)
    for i in range(n_deep - 1):
        d_deep.add_edge(i, i + 1, big_cap if i != 750 else big_cap - 5)
    assert d_deep.max_flow(0, n_deep - 1) == big_cap - 5

    # 402-node bipartite matching stress test
    L, R = 200, 200
    S, T = L + R, L + R + 1
    db = Dinic(L + R + 2)
    for i in range(L):
        db.add_edge(S, i, 1)
        db.add_edge(i, L + i, 1)
        db.add_edge(i, L + (i + 1) % R, 1)
    for j in range(R):
        db.add_edge(L + j, T, 1)
    assert db.max_flow(S, T) == 200

    # Negative capacity check
    try:
        Dinic(2).add_edge(0, 1, -1)
        raise AssertionError("Should reject negative capacity")
    except ValueError:
        pass

    print("[PASS] Dinic engine self-test: 40/40 EK oracle + min-cut + n=1500 deep path (10^22 cap) + 402-node bipartite passed")

if __name__ == "__main__":
    self_test()
