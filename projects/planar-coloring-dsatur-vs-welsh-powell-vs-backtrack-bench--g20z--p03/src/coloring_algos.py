"""Graph coloring: DSATUR, Welsh-Powell, Smallest-Last Greedy, and Exact DSATUR Branch-and-Bound with Clique LB."""
from __future__ import annotations

import numpy as np


def _validate_simple_graph(adj: list[set[int]]) -> None:
    n = len(adj)
    for u, nbrs in enumerate(adj):
        for v in nbrs:
            if not isinstance(v, (int, np.integer)) or v < 0 or v >= n:
                raise ValueError(f"Neighbor {v} out of bounds for graph of size {n}")
            if v == u:
                raise ValueError(f"Self-loop detected at vertex {u}")
            if u not in adj[v]:
                raise ValueError(f"Asymmetric edge ({u}, {v}) in undirected graph")


def is_valid_coloring(adj: list[set[int]], colors: list[int]) -> bool:
    _validate_simple_graph(adj)
    if len(colors) != len(adj):
        return False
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
    _validate_simple_graph(adj)
    order = sorted(range(len(adj)), key=lambda u: (-len(adj[u]), u))
    return _greedy_with_order(adj, order)


def smallest_last_coloring(adj: list[set[int]]) -> tuple[int, list[int]]:
    """Matula-Beck (1983) Smallest-Last ordering greedy coloring."""
    _validate_simple_graph(adj)
    n = len(adj)
    deg = [len(adj[u]) for u in range(n)]
    alive = [True] * n
    order = []
    for _ in range(n):
        best_u = -1
        best_d = n + 1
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
    _validate_simple_graph(adj)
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


def _greedy_clique(adj: list[set[int]]) -> list[int]:
    """Find a maximal clique via greedy highest-degree expansion for exact BnB lower bound & pre-coloring."""
    best: list[int] = []
    order = sorted(range(len(adj)), key=lambda u: -len(adj[u]))
    for start in order[:min(len(order), 12)]:
        clique = [start]
        cands = sorted(adj[start], key=lambda u: -len(adj[u]))
        for v in cands:
            if all(v in adj[c] for c in clique):
                clique.append(v)
        if len(clique) > len(best):
            best = clique
    return best


def exact_bnb_coloring(adj: list[set[int]], node_limit: int = 200000, return_stats: bool = False):
    """Exact chromatic number via DSATUR-guided branch-and-bound with clique pre-coloring and symmetry breaking."""
    _validate_simple_graph(adj)
    n = len(adj)
    if n == 0:
        return (0, [], True, 0) if return_stats else (0, [], True)
    best_k, best_colors = dsatur_coloring(adj)
    clique = _greedy_clique(adj)
    lb = len(clique)
    if best_k <= lb:
        return (best_k, best_colors, True, 0) if return_stats else (best_k, best_colors, True)

    colors = [-1] * n
    sat = [set() for _ in range(n)]
    deg = [len(adj[u]) for u in range(n)]
    # Pre-color maximal clique with 0..lb-1 (breaks color permutation symmetry)
    for c_idx, u in enumerate(clique):
        colors[u] = c_idx
        for v in adj[u]:
            if colors[v] == -1:
                sat[v].add(c_idx)

    nodes = 0
    aborted = False

    def dfs(colored_count: int, used_colors: int):
        nonlocal best_k, best_colors, nodes, aborted
        if aborted or best_k <= lb:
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

    dfs(len(clique), len(clique))
    if return_stats:
        return best_k, best_colors, not aborted, nodes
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
    """Adversarial bipartite crown graph (chi=2) where naive interleaved orderings use half_n colors."""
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
