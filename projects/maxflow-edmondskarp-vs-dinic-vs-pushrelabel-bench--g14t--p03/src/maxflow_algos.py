"""Exact Maximum Flow / Minimum Cut algorithms: Edmonds-Karp, iterative Dinic, and Push-Relabel (V2)."""

from collections import deque
from typing import List, Set, Tuple

EdgeList = List[Tuple[int, int, int]]


def build_adj(n: int, edges: EdgeList):
    adj = [[] for _ in range(n)]
    for u, v, cap in edges:
        if cap < 0:
            raise ValueError(f"Negative edge capacity not allowed: ({u}, {v}, {cap})")
        if cap == 0 or u == v:
            continue
        fwd = [v, cap, len(adj[v])]
        rev = [u, 0, len(adj[u])]
        adj[u].append(fwd)
        adj[v].append(rev)
    return adj


def min_cut_from_residual(adj, s: int) -> Set[int]:
    vis = {s}
    q = deque([s])
    while q:
        u = q.popleft()
        for v, cap, _ in adj[u]:
            if cap > 0 and v not in vis:
                vis.add(v)
                q.append(v)
    return vis


def edmonds_karp_adj(n: int, adj, s: int, t: int) -> Tuple[int, Set[int]]:
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    flow = 0
    while True:
        parent = [None] * n
        parent[s] = (-1, -1)
        q = deque([s])
        while q and parent[t] is None:
            u = q.popleft()
            for idx, (v, cap, _) in enumerate(adj[u]):
                if cap > 0 and parent[v] is None:
                    parent[v] = (u, idx)
                    q.append(v)
                    if v == t:
                        break
        if parent[t] is None:
            break
        bottleneck = None
        cur = t
        while cur != s:
            u, idx = parent[cur]
            c = adj[u][idx][1]
            bottleneck = c if bottleneck is None or c < bottleneck else bottleneck
            cur = u
        cur = t
        while cur != s:
            u, idx = parent[cur]
            e = adj[u][idx]
            e[1] -= bottleneck
            adj[cur][e[2]][1] += bottleneck
            cur = u
        flow += bottleneck
    return flow, min_cut_from_residual(adj, s)


def edmonds_karp(n: int, edges: EdgeList, s: int, t: int) -> Tuple[int, Set[int]]:
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    return edmonds_karp_adj(n, build_adj(n, edges), s, t)


def dinic_adj(n: int, adj, s: int, t: int) -> Tuple[int, Set[int]]:
    """Iterative Dinic blocking-flow solver (immune to Python recursion limits on long paths)."""
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    flow = 0
    while True:
        level = [-1] * n
        level[s] = 0
        q = deque([s])
        while q:
            u = q.popleft()
            for v, cap, _ in adj[u]:
                if cap > 0 and level[v] == -1:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[t] == -1:
            break

        it = [0] * n
        # Iterative DFS maintaining path of (node, edge_index)
        while True:
            path = []  # entries: (u, edge_idx)
            u = s
            while u != t:
                adj_u = adj[u]
                advanced = False
                while it[u] < len(adj_u):
                    idx = it[u]
                    v, cap, _ = adj_u[idx]
                    if cap > 0 and level[v] == level[u] + 1:
                        path.append((u, idx))
                        u = v
                        advanced = True
                        break
                    it[u] += 1
                if not advanced:
                    level[u] = -1  # dead end in current level graph
                    if not path:
                        break
                    u, prev_idx = path.pop()
                    it[u] = prev_idx + 1
            if u != t:
                break
            bottleneck = None
            for pu, pidx in path:
                c = adj[pu][pidx][1]
                bottleneck = c if bottleneck is None or c < bottleneck else bottleneck
            for pu, pidx in path:
                e = adj[pu][pidx]
                e[1] -= bottleneck
                adj[e[0]][e[2]][1] += bottleneck
            flow += bottleneck

    return flow, min_cut_from_residual(adj, s)


def dinic(n: int, edges: EdgeList, s: int, t: int) -> Tuple[int, Set[int]]:
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    return dinic_adj(n, build_adj(n, edges), s, t)


def push_relabel_adj(n: int, adj, s: int, t: int) -> Tuple[int, Set[int]]:
    """FIFO Push-Relabel with gap relabeling heuristic and current-arc pointer reset."""
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    height = [0] * n
    height[s] = n
    excess = [0] * n
    count = [0] * (2 * n + 2)
    count[0] = n - 1
    count[n] = 1
    in_queue = [False] * n
    q = deque()

    def enqueue(v: int):
        if v != s and v != t and not in_queue[v] and excess[v] > 0:
            in_queue[v] = True
            q.append(v)

    for e in adj[s]:
        v, cap, rev = e[0], e[1], e[2]
        if cap > 0:
            e[1] = 0
            adj[v][rev][1] += cap
            excess[v] += cap
            excess[s] -= cap
            enqueue(v)

    ptr = [0] * n

    def gap(h_old: int):
        for v in range(n):
            if v != s and v != t and h_old < height[v] < n:
                count[height[v]] -= 1
                height[v] = n + 1
                count[height[v]] += 1
                ptr[v] = 0

    def relabel(u: int):
        h_old = height[u]
        min_h = 2 * n
        for v, cap, _ in adj[u]:
            if cap > 0 and height[v] < min_h:
                min_h = height[v]
        count[h_old] -= 1
        height[u] = min_h + 1
        if height[u] < len(count):
            count[height[u]] += 1
        if count[h_old] == 0 and h_old < n:
            gap(h_old)

    while q:
        u = q.popleft()
        in_queue[u] = False
        while excess[u] > 0:
            if ptr[u] < len(adj[u]):
                e = adj[u][ptr[u]]
                v, cap, rev = e[0], e[1], e[2]
                if cap > 0 and height[u] == height[v] + 1:
                    delta = excess[u] if excess[u] < cap else cap
                    e[1] -= delta
                    adj[v][rev][1] += delta
                    excess[u] -= delta
                    excess[v] += delta
                    enqueue(v)
                else:
                    ptr[u] += 1
            else:
                relabel(u)
                ptr[u] = 0

    return excess[t], min_cut_from_residual(adj, s)


def push_relabel(n: int, edges: EdgeList, s: int, t: int) -> Tuple[int, Set[int]]:
    if n == 0 or s == t:
        return 0, {s} if n > 0 else set()
    return push_relabel_adj(n, build_adj(n, edges), s, t)


def cut_capacity(edges: EdgeList, s_side: Set[int]) -> int:
    return sum(cap for u, v, cap in edges if u in s_side and v not in s_side)
