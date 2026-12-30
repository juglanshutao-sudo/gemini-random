"""Graph coloring: DSATUR, Welsh-Powell, Smallest-Last Greedy, and Exact DSATUR Branch-and-Bound."""
from __future__ import annotations

import numpy as np


def is_valid_coloring(adj: list[set[int]], colors: list[int]) -> bool:
    for u, nbrs in enumerate(adj):
        if colors[u] < 0:
            return False
        for v in nbrs:
            if colors[u] == colors[v]:
                return False
    return True


def _greedy_with_order(adj: list[set[int]], order: list[int]) -> tuple[int, list[int]]:
    n = len(adj)
    colors = [-1] * n
    max_c = -1
    for u in order:
        used = {colors[v] for v in adj[u] if colors[v] != -1}
        c = 0
        while c in used:
            c += 1
        colors[u] = c
        if c > max_c:
            max_c = c
    return max_c + 1, colors


def welsh_powell_coloring(adj: list[set[int]]) -> tuple[int, list[int]]:
    order = sorted(range(len(adj)), key=lambda u: (-len(adj[u]), u))
    return _greedy_with_order(adj, order)


def smallest_last_coloring(adj: list[set[int]]) -> tuple[int, list[int]]:
    """Matula-Beck (1983) Smallest-Last ordering greedy coloring."""
    n = len(adj)
    deg = [len(adj[u]) for u in range(n)]
    alive = [True] * n
    order = []
    for _ in range(n):
        best_u = -1
        best_d = 10 ** 9
        for u in range(n):
            if alive[u] and deg[u] < best_d:
                best_d = deg[u]
                best_u = u
        alive[best_u] = False
        order.append(best_u)
        for v in adj[best_u]:
            if alive[v]:
                deg[v] -= 1
    order.reverse()
    return _greedy_with_order(adj, order)


def dsatur_coloring(adj: list[set[int]]) -> tuple[int, list[int]]:
    """Brelaz (1979) DSATUR saturation-degree heuristic."""
    n = len(adj)
    colors = [-1] * n
    sat = [set() for _ in range(n)]
    deg = [len(adj[u]) for u in range(n)]
    max_c = -1
    for _ in range(n):
        best_u = -1
        best_key = (-1, -1, 1)
        for u in range(n):
            if colors[u] == -1:
                key = (len(sat[u]), deg[u], -u)
                if key > best_key:
                    best_key = key
                    best_u = u
        used = sat[best_u]
        c = 0
        while c in used:
            c += 1
        colors[best_u] = c
        if c > max_c:
            max_c = c
        for v in adj[best_u]:
            if colors[v] == -1:
                sat[v].add(c)
    return max_c + 1, colors


def exact_bnb_coloring(adj: list[set[int]], node_limit: int = 200000) -> tuple[int, list[int], bool]:
    """Exact chromatic number via DSATUR-guided branch-and-bound with symmetry breaking."""
    n = len(adj)
    if n == 0:
        return 0, [], True
    best_k, best_colors = dsatur_coloring(adj)
    colors = [-1] * n
    sat = [set() for _ in range(n)]
    deg = [len(adj[u]) for u in range(n)]
    nodes = 0
    aborted = False

    def dfs(colored_count: int, used_colors: int):
        nonlocal best_k, best_colors, nodes, aborted
        if aborted:
            return
        if used_colors >= best_k:
            return
        if colored_count == n:
            best_k = used_colors
            best_colors = colors.copy()
            return
        nodes += 1
        if nodes > node_limit:
            aborted = True
            return
        best_u = -1
        best_key = (-1, -1, 1)
        for u in range(n):
            if colors[u] == -1:
                key = (len(sat[u]), deg[u], -u)
                if key > best_key:
                    best_key = key
                    best_u = u
        for c in range(min(used_colors + 1, best_k)):
            if c in sat[best_u]:
                continue
            colors[best_u] = c
            added = []
            for v in adj[best_u]:
                if colors[v] == -1 and c not in sat[v]:
                    sat[v].add(c)
                    added.append(v)
            dfs(colored_count + 1, max(used_colors, c + 1))
            for v in added:
                sat[v].remove(c)
            colors[best_u] = -1

    dfs(0, 0)
    return best_k, best_colors, not aborted


def gen_er_graph(n: int, p: float, seed: int) -> list[set[int]]:
    rng = np.random.default_rng(seed)
    adj = [set() for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if rng.random() < p:
                adj[i].add(j)
                adj[j].add(i)
    return adj


def gen_crown_graph(half_n: int) -> list[set[int]]:
    """Adversarial bipartite crown graph (chi=2) where naive orderings can use O(n) colors."""
    n = 2 * half_n
    adj = [set() for _ in range(n)]
    for i in range(half_n):
        for j in range(half_n):
            if i != j:
                u, v = i, half_n + j
                adj[u].add(v)
                adj[v].add(u)
    return adj


def gen_planar_delaunay(n: int, seed: int) -> list[set[int]]:
    from scipy.spatial import Delaunay
    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2))
    tri = Delaunay(pts)
    adj = [set() for _ in range(n)]
    for simplex in tri.simplices:
        for a, b in ((simplex[0], simplex[1]), (simplex[1], simplex[2]), (simplex[2], simplex[0])):
            adj[int(a)].add(int(b))
            adj[int(b)].add(int(a))
    return adj
