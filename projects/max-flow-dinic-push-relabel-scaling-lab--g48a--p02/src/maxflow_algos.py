"""Maximum Flow algorithms (V2): iterative Dinic DFS, dynamic push bound, strict int/bounds validation."""
from __future__ import annotations
from collections import deque
from typing import List, Tuple

EdgeSpec = Tuple[int, int, int]


def _validate_and_build(n: int, edges: List[EdgeSpec], s: int, t: int):
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("n must be positive int")
    if not (0 <= s < n and 0 <= t < n):
        raise ValueError("s and t must be in [0, n)")
    adj: List[List[List[int]]] = [[] for _ in range(n)]
    max_src_cap = 0
    for u, v, c in edges:
        if isinstance(c, bool) or not isinstance(c, int) or c < 0:
            raise ValueError("Edge capacities must be non-negative integers")
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError("Edge endpoints out of range")
        if u == v or c == 0:
            continue
        if u == s:
            max_src_cap += c
        fwd = [v, c, len(adj[v])]
        bwd = [u, 0, len(adj[u])]
        adj[u].append(fwd)
        adj[v].append(bwd)
    return adj, max(1, max_src_cap)


def edmonds_karp(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    adj, cap_bound = _validate_and_build(n, edges, s, t)
    if s == t:
        return 0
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
        push = cap_bound
        cur = t
        while cur != s:
            u, idx = parent[cur]
            c = adj[u][idx][1]
            if c < push:
                push = c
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
    """Stack-safe iterative Dinic blocking-flow algorithm."""
    adj, cap_bound = _validate_and_build(n, edges, s, t)
    if s == t:
        return 0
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
        # Iterative blocking flow DFS
        while True:
            path_u = [s]
            path_e: List[List[int]] = []
            while path_u and path_u[-1] != t:
                u = path_u[-1]
                advanced = False
                while it[u] < len(adj[u]):
                    e = adj[u][it[u]]
                    v, cap, _ = e
                    if cap > 0 and level[v] == level[u] + 1:
                        path_e.append(e)
                        path_u.append(v)
                        advanced = True
                        break
                    it[u] += 1
                if not advanced:
                    path_u.pop()
                    if path_e:
                        path_e.pop()
                        it[path_u[-1]] += 1
            if not path_u:
                break
            push = min(e[1] for e in path_e)
            for e in path_e:
                v, _, rev = e
                e[1] -= push
                adj[v][rev][1] += push
            flow += push
    return flow


def push_relabel_fifo(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    adj, _ = _validate_and_build(n, edges, s, t)
    if s == t:
        return 0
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
                min_h = float("inf")
                for v, cap, _ in adj[u]:
                    if cap > 0 and height[v] < min_h:
                        min_h = height[v]
                if min_h != float("inf"):
                    height[u] = int(min_h) + 1
                else:
                    break
                cur[u] = 0
    return excess[t]


def capacity_scaling(n: int, edges: List[EdgeSpec], s: int, t: int) -> int:
    adj, cap_bound = _validate_and_build(n, edges, s, t)
    if s == t:
        return 0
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
            push = cap_bound
            cur = t
            while cur != s:
                u, idx = parent[cur]
                c = adj[u][idx][1]
                if c < push:
                    push = c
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
