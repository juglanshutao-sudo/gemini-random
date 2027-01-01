"""Maximum Flow algorithms: Edmonds-Karp, Dinic, Push-Relabel (FIFO), and Capacity Scaling."""
from __future__ import annotations
from collections import deque
from typing import List, Tuple

EdgeSpec = Tuple[int, int, int]


def _build_residual(n: int, edges: List[EdgeSpec]):
    adj: List[List[List[int]]] = [[] for _ in range(n)]
    for u, v, c in edges:
        if c < 0:
            raise ValueError("Edge capacities must be non-negative")
        if u == v or c == 0:
            continue
        fwd = [v, c, len(adj[v])]
        bwd = [u, 0, len(adj[u])]
        adj[u].append(fwd)
        adj[v].append(bwd)
    return adj


def edmonds_karp(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    if s == t:
        return 0
    adj = _build_residual(n, edges)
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
                    if v == t:
                        break
                    q.append(v)
        if parent[t] is None:
            break
        push = 10**18
        cur = t
        while cur != s:
            u, idx = parent[cur]
            push = min(push, adj[u][idx][1])
            cur = u
        cur = t
        while cur != s:
            u, idx = parent[cur]
            rev = adj[u][idx][2]
            adj[u][idx][1] -= push
            adj[cur][rev][1] += push
            cur = u
        flow += push
    return flow


def dinic(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    if s == t:
        return 0
    adj = _build_residual(n, edges)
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

        def dfs(u: int, pushed: int) -> int:
            if u == t or pushed == 0:
                return pushed
            while it[u] < len(adj[u]):
                e = adj[u][it[u]]
                v, cap, rev = e
                if cap > 0 and level[v] == level[u] + 1:
                    tr = dfs(v, pushed if pushed < cap else cap)
                    if tr > 0:
                        e[1] -= tr
                        adj[v][rev][1] += tr
                        return tr
                it[u] += 1
            return 0

        while True:
            pushed = dfs(s, 10**18)
            if pushed == 0:
                break
            flow += pushed
    return flow


def push_relabel_fifo(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    if s == t:
        return 0
    adj = _build_residual(n, edges)
    height = [0] * n
    height[s] = n
    excess = [0] * n
    cur = [0] * n
    in_q = [False] * n
    q = deque()

    for e in adj[s]:
        v, cap, rev = e
        if cap > 0:
            e[1] = 0
            adj[v][rev][1] += cap
            excess[v] += cap
            excess[s] -= cap
            if v != s and v != t and not in_q[v]:
                in_q[v] = True
                q.append(v)

    while q:
        u = q.popleft()
        in_q[u] = False
        while excess[u] > 0:
            if cur[u] < len(adj[u]):
                e = adj[u][cur[u]]
                v, cap, rev = e
                if cap > 0 and height[u] == height[v] + 1:
                    d = excess[u] if excess[u] < cap else cap
                    e[1] -= d
                    adj[v][rev][1] += d
                    excess[u] -= d
                    excess[v] += d
                    if v != s and v != t and not in_q[v]:
                        in_q[v] = True
                        q.append(v)
                else:
                    cur[u] += 1
            else:
                min_h = 10**9
                for v, cap, _ in adj[u]:
                    if cap > 0 and height[v] < min_h:
                        min_h = height[v]
                if min_h < 10**9:
                    height[u] = min_h + 1
                else:
                    break
                cur[u] = 0
    return excess[t]


def capacity_scaling(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    if s == t:
        return 0
    adj = _build_residual(n, edges)
    max_cap = max((c for _, _, c in edges), default=0)
    if max_cap == 0:
        return 0
    delta = 1 << (max_cap.bit_length() - 1)
    flow = 0
    while delta >= 1:
        while True:
            parent = [None] * n
            parent[s] = (-1, -1)
            q = deque([s])
            while q and parent[t] is None:
                u = q.popleft()
                for idx, (v, cap, _) in enumerate(adj[u]):
                    if cap >= delta and parent[v] is None:
                        parent[v] = (u, idx)
                        if v == t:
                            break
                        q.append(v)
            if parent[t] is None:
                break
            push = 10**18
            cur = t
            while cur != s:
                u, idx = parent[cur]
                push = min(push, adj[u][idx][1])
                cur = u
            cur = t
            while cur != s:
                u, idx = parent[cur]
                rev = adj[u][idx][2]
                adj[u][idx][1] -= push
                adj[cur][rev][1] += push
                cur = u
            flow += push
        delta >>= 1
    return flow
