"""Gomory-Hu All-Pairs Minimum-Cut Tree Engine via Gusfield's (1990) simplified n-1 max-flow algorithm."""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Set, Tuple


class UndirectedFlowGraph:
    def __init__(self, n: int) -> None:
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("n must be a positive integer")
        self.n = n
        self.cap: List[Dict[int, int]] = [{} for _ in range(n)]

    def add_edge(self, u: int, v: int, weight: int) -> None:
        if any(isinstance(x, bool) or not isinstance(x, int) for x in (u, v, weight)):
            raise TypeError("u, v, weight must be integers")
        if not (0 <= u < self.n and 0 <= v < self.n) or u == v:
            raise ValueError("invalid endpoints")
        if weight < 0:
            raise ValueError("edge weight must be non-negative")
        if weight == 0:
            return
        self.cap[u][v] = self.cap[u].get(v, 0) + weight
        self.cap[v][u] = self.cap[v].get(u, 0) + weight

    def max_flow_min_cut(self, s: int, t: int) -> Tuple[int, Set[int]]:
        """Edmonds-Karp max-flow returning (flow_value, S_side_reachable_in_residual)."""
        if s == t:
            raise ValueError("s and t must differ")
        res: List[Dict[int, int]] = [dict(adj) for adj in self.cap]
        total_flow = 0
        while True:
            parent = [-1] * self.n
            parent[s] = s
            q = deque([s])
            while q and parent[t] == -1:
                u = q.popleft()
                for v, c in res[u].items():
                    if c > 0 and parent[v] == -1:
                        parent[v] = u
                        q.append(v)
            if parent[t] == -1:
                break
            bottleneck = 1 << 60
            cur = t
            while cur != s:
                p = parent[cur]
                if res[p][cur] < bottleneck:
                    bottleneck = res[p][cur]
                cur = p
            cur = t
            while cur != s:
                p = parent[cur]
                res[p][cur] -= bottleneck
                res[cur][p] = res[cur].get(p, 0) + bottleneck
                cur = p
            total_flow += bottleneck

        # Reachable set from s in residual graph forms the S-side of the min-cut
        reachable: Set[int] = {s}
        q = deque([s])
        while q:
            u = q.popleft()
            for v, c in res[u].items():
                if c > 0 and v not in reachable:
                    reachable.add(v)
                    q.append(v)
        return total_flow, reachable


class GomoryHuTree:
    """All-pairs min-cut tree built in exactly n-1 max-flow calls via Gusfield's algorithm."""

    def __init__(self, graph: UndirectedFlowGraph) -> None:
        self.n = graph.n
        self.parent = [0] * self.n
        self.weight = [0] * self.n
        self.adj: List[List[Tuple[int, int]]] = [[] for _ in range(self.n)]
        if self.n <= 1:
            return

        for s in range(1, self.n):
            t = self.parent[s]
            cut_val, s_side = graph.max_flow_min_cut(s, t)
            self.weight[s] = cut_val
            for i in range(s + 1, self.n):
                if self.parent[i] == t and i in s_side:
                    self.parent[i] = s

        for s in range(1, self.n):
            p = self.parent[s]
            w = self.weight[s]
            self.adj[s].append((p, w))
            self.adj[p].append((s, w))

    def min_cut(self, u: int, v: int) -> int:
        """Exact s-t minimum cut equals the minimum edge weight on the unique tree path u -> v."""
        if not (0 <= u < self.n and 0 <= v < self.n):
            raise ValueError("vertex out of range")
        if u == v:
            return 0
        q = deque([(u, -1, 1 << 60)])
        while q:
            cur, prev, best = q.popleft()
            if cur == v:
                return best
            for nxt, w in self.adj[cur]:
                if nxt != prev:
                    q.append((nxt, cur, w if w < best else best))
        return 0
