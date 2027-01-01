"""Graph Bridges & Articulation Points algorithm suite (P03).

Implements four exact undirected simple-graph algorithms:
1. Tarjan Recursive Lowlink DFS (O(V + E))
2. Tarjan Iterative Explicit-Stack Lowlink DFS (O(V + E), recursion-limit immune)
3. Schmidt's Chain Decomposition (2013, O(V + E) DFS spanning tree + chain cover)
4. Naive Edge-Removal BFS (O(E * (V + E)) reference baseline)
"""
from __future__ import annotations

from collections import deque
from typing import List, Set, Tuple

Edge = Tuple[int, int]


def _norm_edge(u: int, v: int) -> Edge:
    return (u, v) if u < v else (v, u)


def tarjan_recursive(n: int, adj: List[List[int]]) -> Tuple[Set[int], Set[Edge]]:
    disc = [-1] * n
    low = [0] * n
    timer = 0
    aps: Set[int] = set()
    bridges: Set[Edge] = set()

    def dfs(u: int, parent: int) -> None:
        nonlocal timer
        disc[u] = low[u] = timer
        timer += 1
        children = 0
        for v in adj[u]:
            if v == parent:
                continue
            if disc[v] == -1:
                children += 1
                dfs(v, u)
                if low[v] < low[u]:
                    low[u] = low[v]
                if parent != -1 and low[v] >= disc[u]:
                    aps.add(u)
                if low[v] > disc[u]:
                    bridges.add(_norm_edge(u, v))
            else:
                if disc[v] < low[u]:
                    low[u] = disc[v]
        if parent == -1 and children > 1:
            aps.add(u)

    for s in range(n):
        if disc[s] == -1:
            dfs(s, -1)
    return aps, bridges


def tarjan_iterative(n: int, adj: List[List[int]]) -> Tuple[Set[int], Set[Edge]]:
    disc = [-1] * n
    low = [0] * n
    parent = [-1] * n
    children = [0] * n
    timer = 0
    aps: Set[int] = set()
    bridges: Set[Edge] = set()

    for root in range(n):
        if disc[root] != -1:
            continue
        disc[root] = low[root] = timer
        timer += 1
        stack: List[Tuple[int, int]] = [(root, 0)]
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                if v == parent[u]:
                    continue
                if disc[v] == -1:
                    parent[v] = u
                    children[u] += 1
                    disc[v] = low[v] = timer
                    timer += 1
                    stack.append((v, 0))
                else:
                    if disc[v] < low[u]:
                        low[u] = disc[v]
            else:
                stack.pop()
                p = parent[u]
                if p != -1:
                    if low[u] < low[p]:
                        low[p] = low[u]
                    if parent[p] != -1 and low[u] >= disc[p]:
                        aps.add(p)
                    if low[u] > disc[p]:
                        bridges.add(_norm_edge(p, u))
                elif children[u] > 1:
                    aps.add(u)
    return aps, bridges


def schmidt_chain_bridges(n: int, adj: List[List[int]]) -> Set[Edge]:
    """Schmidt (2013) O(V + E) Chain Decomposition algorithm for all bridges."""
    disc = [-1] * n
    parent = [-1] * n
    order: List[int] = []
    back_from: List[List[int]] = [[] for _ in range(n)]
    tree_edges: List[Edge] = []
    timer = 0

    for root in range(n):
        if disc[root] != -1:
            continue
        disc[root] = timer
        timer += 1
        order.append(root)
        stack: List[Tuple[int, int]] = [(root, 0)]
        while stack:
            u, idx = stack[-1]
            nbrs = adj[u]
            if idx < len(nbrs):
                stack[-1] = (u, idx + 1)
                v = nbrs[idx]
                if v == parent[u]:
                    continue
                if disc[v] == -1:
                    parent[v] = u
                    disc[v] = timer
                    timer += 1
                    order.append(v)
                    tree_edges.append(_norm_edge(u, v))
                    stack.append((v, 0))
                elif disc[v] < disc[u]:
                    # Back-edge from descendant u to ancestor v: orient away from root (v -> u)
                    back_from[v].append(u)
            else:
                stack.pop()

    visited_chain = [False] * n
    covered_tree_edges: Set[Edge] = set()
    for v in order:
        for u in back_from[v]:
            visited_chain[v] = True
            cur = u
            while cur != v and not visited_chain[cur]:
                visited_chain[cur] = True
                p = parent[cur]
                covered_tree_edges.add(_norm_edge(cur, p))
                cur = p
            if cur != v:
                # Hit already visited chain node; no need to walk further
                pass

    return {e for e in tree_edges if e not in covered_tree_edges}


def naive_edge_removal_bridges(n: int, adj: List[List[int]]) -> Set[Edge]:
    """O(E * (V + E)) baseline: test each edge removal via BFS reachability."""
    edges: Set[Edge] = set()
    for u in range(n):
        for v in adj[u]:
            if u < v:
                edges.add((u, v))

    bridges: Set[Edge] = set()
    for u, v in edges:
        seen = [False] * n
        seen[u] = True
        q = deque([u])
        reached = False
        while q:
            cur = q.popleft()
            if cur == v:
                reached = True
                break
            for nxt in adj[cur]:
                if (cur == u and nxt == v) or (cur == v and nxt == u):
                    continue
                if not seen[nxt]:
                    seen[nxt] = True
                    q.append(nxt)
        if not reached:
            bridges.add((u, v))
    return bridges
