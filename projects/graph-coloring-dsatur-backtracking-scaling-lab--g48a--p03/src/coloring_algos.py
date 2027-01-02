"""Graph Coloring algorithms (V2): self-loop rejection & explicit optimality/node telemetry for Exact B&B."""
from __future__ import annotations
from typing import List, Set, Tuple


def _check_no_self_loops(adj: List[Set[int]]) -> None:
    for u, nbrs in enumerate(adj):
        if u in nbrs:
            raise ValueError(f"Self-loop on vertex {u} cannot be properly colored")


def verify_coloring(adj: List[Set[int]], colors: List[int]) -> bool:
    n = len(adj)
    if len(colors) != n:
        return False
    for u in range(n):
        if colors[u] < 0:
            return False
        for v in adj[u]:
            if colors[u] == colors[v]:
                return False
    return True


def greedy_sequential(adj: List[Set[int]]) -> Tuple[int, List[int]]:
    _check_no_self_loops(adj)
    n = len(adj)
    colors = [-1] * n
    for u in range(n):
        used = {colors[v] for v in adj[u] if colors[v] != -1}
        c = 0
        while c in used:
            c += 1
        colors[u] = c
    return (max(colors) + 1 if n else 0), colors


def welsh_powell(adj: List[Set[int]]) -> Tuple[int, List[int]]:
    _check_no_self_loops(adj)
    n = len(adj)
    order = sorted(range(n), key=lambda u: (-len(adj[u]), u))
    colors = [-1] * n
    for u in order:
        used = {colors[v] for v in adj[u] if colors[v] != -1}
        c = 0
        while c in used:
            c += 1
        colors[u] = c
    return (max(colors) + 1 if n else 0), colors


def dsatur_heuristic(adj: List[Set[int]]) -> Tuple[int, List[int]]:
    _check_no_self_loops(adj)
    n = len(adj)
    colors = [-1] * n
    sat: List[Set[int]] = [set() for _ in range(n)]
    degrees = [len(adj[u]) for u in range(n)]
    uncolored = set(range(n))
    while uncolored:
        u = max(uncolored, key=lambda x: (len(sat[x]), degrees[x], -x))
        used = sat[u]
        c = 0
        while c in used:
            c += 1
        colors[u] = c
        uncolored.remove(u)
        for v in adj[u]:
            if colors[v] == -1:
                sat[v].add(c)
    return (max(colors) + 1 if n else 0), colors


def dsatur_exact_bnb(adj: List[Set[int]], node_limit: int = 50000) -> Tuple[int, List[int], bool, int]:
    """Exact chromatic number via DSATUR Branch-and-Bound; returns (k, colors, proved_optimal, nodes_visited)."""
    _check_no_self_loops(adj)
    n = len(adj)
    if n == 0:
        return 0, [], True, 0
    best_k, best_colors = dsatur_heuristic(adj)
    colors = [-1] * n
    degrees = [len(adj[u]) for u in range(n)]
    nodes = [0]
    truncated = [False]

    def backtrack(colored_count: int, used_k: int):
        nonlocal best_k, best_colors
        if used_k >= best_k:
            return
        if nodes[0] >= node_limit:
            truncated[0] = True
            return
        if colored_count == n:
            best_k = used_k
            best_colors = colors.copy()
            return
        nodes[0] += 1
        best_u, best_sat, best_deg, best_used = -1, -1, -1, set()
        for u in range(n):
            if colors[u] == -1:
                u_used = {colors[v] for v in adj[u] if colors[v] != -1}
                s = len(u_used)
                d = degrees[u]
                if s > best_sat or (s == best_sat and d > best_deg):
                    best_u, best_sat, best_deg, best_used = u, s, d, u_used
        for c in range(used_k):
            if c not in best_used:
                colors[best_u] = c
                backtrack(colored_count + 1, used_k)
                colors[best_u] = -1
        if used_k + 1 < best_k:
            colors[best_u] = used_k
            backtrack(colored_count + 1, used_k + 1)
            colors[best_u] = -1

    first = max(range(n), key=lambda u: degrees[u])
    colors[first] = 0
    backtrack(1, 1)
    return best_k, best_colors, (not truncated[0]), nodes[0]
