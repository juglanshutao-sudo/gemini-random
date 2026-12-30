"""Bipartite Matching & Assignment Algorithms: Iterative Hopcroft-Karp, Greedy+Kuhn, and Kuhn-Munkres (Hungarian)."""
from __future__ import annotations
from collections import deque
from typing import List, Tuple


def hopcroft_karp_matching(n_left: int, n_right: int, adj: List[List[int]]) -> Tuple[int, List[int]]:
    """O(E sqrt(V)) Hopcroft-Karp maximum cardinality bipartite matching (fully iterative)."""
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    dist = [0] * n_left
    INF = 10**9

    # Greedy initial matching
    matching = 0
    for u in range(n_left):
        for v in adj[u]:
            if pair_v[v] == -1:
                pair_u[u] = v
                pair_v[v] = u
                matching += 1
                break

    while True:
        q = deque()
        found_aug = False
        for u in range(n_left):
            if pair_u[u] == -1:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = INF
        while q:
            u = q.popleft()
            du = dist[u]
            for v in adj[u]:
                pu = pair_v[v]
                if pu == -1:
                    found_aug = True
                elif dist[pu] == INF:
                    dist[pu] = du + 1
                    q.append(pu)
        if not found_aug:
            break

        # Iterative DFS with current-arc pointers
        it_ptr = [0] * n_left
        for start in range(n_left):
            if pair_u[start] != -1:
                continue
            stack = [start]
            edge_v = [-1]
            while stack:
                u = stack[-1]
                ptr = it_ptr[u]
                if ptr < len(adj[u]):
                    v = adj[u][ptr]
                    it_ptr[u] = ptr + 1
                    pu = pair_v[v]
                    if pu == -1:
                        # Augment along stack
                        cur_v = v
                        for idx in range(len(stack) - 1, -1, -1):
                            node_u = stack[idx]
                            prev_v = pair_u[node_u]
                            pair_u[node_u] = cur_v
                            pair_v[cur_v] = node_u
                            cur_v = prev_v
                        matching += 1
                        break
                    elif dist[pu] == dist[u] + 1:
                        edge_v.append(v)
                        stack.append(pu)
                else:
                    dist[u] = INF
                    stack.pop()
                    edge_v.pop()
    return matching, pair_u


def kuhn_matching(n_left: int, n_right: int, adj: List[List[int]]) -> Tuple[int, List[int]]:
    """O(V E) Kuhn augmenting-path matching with greedy initialization and iterative BFS/DFS timestamping."""
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    matching = 0
    for u in range(n_left):
        for v in adj[u]:
            if pair_v[v] == -1:
                pair_u[u] = v
                pair_v[v] = u
                matching += 1
                break

    seen = [0] * n_right
    timer = 0
    for start in range(n_left):
        if pair_u[start] != -1:
            continue
        timer += 1
        # Iterative DFS for single augmenting path
        stack = [(start, 0)]
        parent_v = {}  # v -> (u, prev_v_on_u)
        found_v = -1
        while stack:
            u, idx = stack[-1]
            if idx < len(adj[u]):
                stack[-1] = (u, idx + 1)
                v = adj[u][idx]
                if seen[v] == timer:
                    continue
                seen[v] = timer
                parent_v[v] = u
                if pair_v[v] == -1:
                    found_v = v
                    break
                stack.append((pair_v[v], 0))
            else:
                stack.pop()
        if found_v != -1:
            v = found_v
            while v != -1:
                u = parent_v[v]
                prev_v = pair_u[u]
                pair_u[u] = v
                pair_v[v] = u
                v = prev_v
            matching += 1
    return matching, pair_u


def hungarian_min_cost(cost: List[List[float]]) -> Tuple[float, List[int]]:
    """O(n^3) Jonker-Volgenant / Kuhn-Munkres potential algorithm for n x n min-cost assignment."""
    n = len(cost)
    if n == 0:
        return 0.0, []
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)
    INF = 1e18

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [INF] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = INF
            j1 = 0
            row = cost[i0 - 1]
            for j in range(1, n + 1):
                if not used[j]:
                    cur = row[j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    assign = [-1] * n
    total = 0.0
    for j in range(1, n + 1):
        if p[j] > 0:
            assign[p[j] - 1] = j - 1
            total += cost[p[j] - 1][j - 1]
    return total, assign


def verify_matching(n_left: int, n_right: int, adj: List[List[int]], pair_u: List[int]) -> int:
    adj_sets = [set(nbrs) for nbrs in adj]
    used_v = set()
    cnt = 0
    for u, v in enumerate(pair_u):
        if v != -1:
            assert 0 <= v < n_right and v in adj_sets[u], f"Invalid edge {(u, v)}"
            assert v not in used_v, f"Duplicate right vertex {v}"
            used_v.add(v)
            cnt += 1
    return cnt
