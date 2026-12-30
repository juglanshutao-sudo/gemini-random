"""Bipartite Matching & Assignment Algorithms (V2): Hopcroft-Karp, Kuhn (preallocated), Hungarian (math.inf)."""
from __future__ import annotations
from collections import deque
import math
from typing import Dict, List, Tuple


def hopcroft_karp_matching(
    n_left: int, n_right: int, adj: List[List[int]], use_greedy_init: bool = False
) -> Tuple[int, List[int], Dict[str, int]]:
    """O(E sqrt(V)) Hopcroft-Karp maximum unweighted bipartite matching."""
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    dist = [0] * n_left
    inf = 10 ** 9
    greedy_matched = 0

    if use_greedy_init:
        for u in range(n_left):
            for v in adj[u]:
                if pair_v[v] == -1:
                    pair_u[u] = v
                    pair_v[v] = u
                    greedy_matched += 1
                    break

    phases = 0
    matched = greedy_matched
    while True:
        q = deque()
        found_free = False
        for u in range(n_left):
            if pair_u[u] == -1:
                dist[u] = 0
                q.append(u)
            else:
                dist[u] = inf
        while q:
            u = q.popleft()
            du = dist[u] + 1
            for v in adj[u]:
                u2 = pair_v[v]
                if u2 == -1:
                    found_free = True
                elif dist[u2] == inf:
                    dist[u2] = du
                    q.append(u2)
        if not found_free:
            break
        phases += 1
        iter_idx = [0] * n_left
        for start in range(n_left):
            if pair_u[start] != -1:
                continue
            stack = [start]
            while stack:
                u = stack[-1]
                du = dist[u]
                idx = iter_idx[u]
                nbrs = adj[u]
                if idx < len(nbrs):
                    iter_idx[u] = idx + 1
                    v = nbrs[idx]
                    u2 = pair_v[v]
                    if u2 == -1:
                        matched += 1
                        cur_v = v
                        while stack:
                            cur_u = stack.pop()
                            prev_v = pair_u[cur_u]
                            pair_u[cur_u] = cur_v
                            pair_v[cur_v] = cur_u
                            cur_v = prev_v
                        break
                    elif dist[u2] == du + 1:
                        stack.append(u2)
                else:
                    dist[u] = inf
                    stack.pop()
    return matched, pair_u, {"phases": phases, "greedy_matched": greedy_matched, "aug_paths": matched - greedy_matched}


def kuhn_matching(
    n_left: int, n_right: int, adj: List[List[int]], use_greedy_init: bool = False
) -> Tuple[int, List[int], Dict[str, int]]:
    """O(V * E) Kuhn augmenting-path DFS matching with preallocated arrays (fair comparison)."""
    pair_u = [-1] * n_left
    pair_v = [-1] * n_right
    seen_v = [0] * n_right
    parent_v = [-1] * n_right
    greedy_matched = 0

    if use_greedy_init:
        for u in range(n_left):
            for v in adj[u]:
                if pair_v[v] == -1:
                    pair_u[u] = v
                    pair_v[v] = u
                    greedy_matched += 1
                    break

    matched = greedy_matched
    token = 0
    for start in range(n_left):
        if pair_u[start] != -1:
            continue
        token += 1
        stack = [(start, 0)]
        found = False
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                if seen_v[v] == token:
                    continue
                seen_v[v] = token
                parent_v[v] = u
                u2 = pair_v[v]
                if u2 == -1:
                    cur_v = v
                    while cur_v != -1:
                        cur_u = parent_v[cur_v]
                        prev_v = pair_u[cur_u]
                        pair_u[cur_u] = cur_v
                        pair_v[cur_v] = cur_u
                        cur_v = prev_v
                    matched += 1
                    found = True
                    break
                else:
                    stack.append((u2, 0))
            else:
                stack.pop()
        if found:
            continue
    return matched, pair_u, {"greedy_matched": greedy_matched, "aug_paths": matched - greedy_matched}


def hungarian_min_cost(cost: List[List[float]]) -> Tuple[float, List[int]]:
    """O(n^3) Kuhn-Munkres (Hungarian) algorithm using math.inf (safe for arbitrary finite weights)."""
    n = len(cost)
    if n == 0:
        return 0.0, []
    for row in cost:
        if len(row) != n:
            raise ValueError(f"Hungarian algorithm requires an n x n square matrix; got row len {len(row)} != {n}.")
        for val in row:
            if not math.isfinite(val):
                raise ValueError("Cost matrix entries must be finite numbers.")
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [math.inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            j1 = 0
            row = cost[i0 - 1]
            ui0 = u[i0]
            for j in range(1, n + 1):
                if not used[j]:
                    cur = row[j - 1] - ui0 - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            if j1 == 0 or not math.isfinite(delta):
                raise ValueError("No feasible assignment found.")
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
    for j in range(1, n + 1):
        if p[j] > 0:
            assign[p[j] - 1] = j - 1
    total_cost = sum(cost[i][assign[i]] for i in range(n))
    return total_cost, assign
