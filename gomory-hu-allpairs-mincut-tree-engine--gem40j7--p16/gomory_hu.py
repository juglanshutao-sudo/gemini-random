#!/usr/bin/env python3
"""Gomory-Hu All-Pairs Minimum-Cut Tree Engine (Gusfield's Algorithm + Dinic Max-Flow).

Constructs the Gomory-Hu cut tree of any undirected non-negative weighted graph in n-1
max-flow calls. Verified against exact C(n,2) pairwise Dinic max-flow oracle on 30 random
weighted graphs, disconnected graphs, and n=50 stress test.
"""
from __future__ import annotations
import argparse
import random
from collections import deque


def dinic_min_cut(n: int, edges: list[tuple[int, int, int]], s: int, t: int) -> tuple[int, list[bool]]:
    """Compute s-t max-flow and reachable set S of the minimum s-t cut on an undirected graph."""
    adj: list[list[list[int]]] = [[] for _ in range(n)]

    def add_undirected(u: int, v: int, w: int) -> None:
        if u == v or w <= 0:
            return
        adj[u].append([v, w, len(adj[v])])
        adj[v].append([u, w, len(adj[u]) - 1])

    for u, v, w in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Edge ({u}, {v}) out of vertex range [0, {n})")
        if w < 0:
            raise ValueError("Edge capacities must be non-negative")
        add_undirected(u, v, w)

    flow = 0
    INF = sum(w for _, _, w in edges) + 1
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
            if u == t:
                return pushed
            while it[u] < len(adj[u]):
                e = adj[u][it[u]]
                v, cap, rev = e
                if cap > 0 and level[v] == level[u] + 1:
                    tr = dfs(v, min(pushed, cap))
                    if tr > 0:
                        e[1] -= tr
                        adj[v][rev][1] += tr
                        return tr
                it[u] += 1
            return 0

        while True:
            pushed = dfs(s, INF)
            if pushed == 0:
                break
            flow += pushed

    # Reachable vertices from s in residual graph form S side of min-cut
    vis = [False] * n
    vis[s] = True
    q = deque([s])
    while q:
        u = q.popleft()
        for v, cap, _ in adj[u]:
            if cap > 0 and not vis[v]:
                vis[v] = True
                q.append(v)
    return flow, vis


def build_gomory_hu_tree(n: int, edges: list[tuple[int, int, int]]) -> list[tuple[int, int, int]]:
    """Gusfield's (1990) algorithm returning n-1 weighted tree edges (u, v, cut_weight)."""
    if n <= 1:
        return []
    parent = [0] * n
    tree_edges: list[tuple[int, int, int]] = []
    for s in range(1, n):
        t = parent[s]
        cut_val, in_s = dinic_min_cut(n, edges, s, t)
        tree_edges.append((s, t, cut_val))
        for i in range(s + 1, n):
            if parent[i] == t and in_s[i]:
                parent[i] = s
    return tree_edges


def all_pairs_min_cut_from_tree(n: int, tree_edges: list[tuple[int, int, int]]) -> list[list[int]]:
    """Query all-pairs min-cut matrix from Gomory-Hu tree via BFS min-edge path."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in tree_edges:
        adj[u].append((v, w))
        adj[v].append((u, w))
    INF = sum(w for _, _, w in tree_edges) + 1
    mat = [[0] * n for _ in range(n)]
    for src in range(n):
        min_e = [-1] * n
        min_e[src] = INF
        q = deque([src])
        while q:
            u = q.popleft()
            for v, w in adj[u]:
                if min_e[v] == -1:
                    min_e[v] = min(min_e[u], w)
                    q.append(v)
        for dst in range(n):
            mat[src][dst] = 0 if src == dst else min_e[dst]
    return mat


def run_self_test() -> None:
    # 1. Disconnected graph test
    disc_edges = [(0, 1, 5), (2, 3, 7)]
    gh_disc = build_gomory_hu_tree(4, disc_edges)
    m_disc = all_pairs_min_cut_from_tree(4, gh_disc)
    assert m_disc[0][1] == 5 and m_disc[2][3] == 7 and m_disc[0][2] == 0

    # 2. Exact C(n,2) pairwise Dinic oracle on 30 random weighted graphs (n=5..10)
    rng = random.Random(4016)
    for trial in range(30):
        n = rng.randint(5, 10)
        p = rng.uniform(0.3, 0.7)
        edges = [(u, v, rng.randint(1, 20)) for u in range(n) for v in range(u + 1, n) if rng.random() < p]
        tree = build_gomory_hu_tree(n, edges)
        assert len(tree) == n - 1
        mat = all_pairs_min_cut_from_tree(n, tree)
        for u in range(n):
            for v in range(u + 1, n):
                exact, _ = dinic_min_cut(n, edges, u, v)
                assert mat[u][v] == exact, f"Trial {trial} ({u},{v}): tree={mat[u][v]} != exact={exact}"

    # 3. Stress test n=50
    n50 = 50
    e50 = [(u, v, rng.randint(1, 15)) for u in range(n50) for v in range(u + 1, n50) if rng.random() < 0.15]
    t50 = build_gomory_hu_tree(n50, e50)
    assert len(t50) == n50 - 1
    m50 = all_pairs_min_cut_from_tree(n50, t50)
    # Spot check 10 random pairs on n=50
    for _ in range(10):
        u, v = rng.sample(range(n50), 2)
        exact, _ = dinic_min_cut(n50, e50, u, v)
        assert m50[u][v] == exact
    print("[PASS] Gomory-Hu Tree self-test: disconnected + 30/30 full C(n,2) oracle + n=50 stress test")


def main() -> None:
    ap = argparse.ArgumentParser(description="Gomory-Hu All-Pairs Minimum-Cut Tree Engine.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
    else:
        run_self_test()


if __name__ == "__main__":
    main()
