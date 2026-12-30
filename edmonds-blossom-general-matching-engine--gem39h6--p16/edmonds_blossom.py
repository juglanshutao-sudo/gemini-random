#!/usr/bin/env python3
"""Edmonds' Blossom Algorithm for Maximum Cardinality Matching in General Graphs.

Pure Python O(V^3) implementation with LCA blossom contraction and BFS alternating forest.
Includes brute-force oracle verification on random general graphs, Petersen graph, odd cycles,
and n=100 stress test.
"""
from __future__ import annotations
import argparse
import random
from collections import deque


def edmonds_blossom(n: int, edges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Compute a maximum cardinality matching on an undirected graph with vertices 0..n-1."""
    adj: list[list[int]] = [[] for _ in range(n)]
    seen: set[tuple[int, int]] = set()
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"Edge ({u}, {v}) out of vertex range [0, {n})")
        if u == v:
            continue
        a, b = (u, v) if u < v else (v, u)
        if (a, b) not in seen:
            seen.add((a, b))
            adj[a].append(b)
            adj[b].append(a)

    match = [-1] * n
    parent = [-1] * n
    base = list(range(n))

    def lca(a: int, b: int) -> int:
        used = [False] * n
        while True:
            a = base[a]
            used[a] = True
            if match[a] == -1:
                break
            a = parent[match[a]]
        while True:
            b = base[b]
            if used[b]:
                return b
            b = parent[match[b]]

    def mark_path(v: int, b: int, children: int, blossom: list[bool]) -> None:
        while base[v] != b:
            blossom[base[v]] = blossom[base[match[v]]] = True
            parent[v] = children
            children = match[v]
            v = parent[match[v]]

    def find_path(root: int) -> int:
        used = [False] * n
        for i in range(n):
            parent[i] = -1
            base[i] = i
        used[root] = True
        q = deque([root])
        while q:
            v = q.popleft()
            for to in adj[v]:
                if base[v] == base[to] or match[v] == to:
                    continue
                if to == root or (match[to] != -1 and parent[match[to]] != -1):
                    curbase = lca(v, to)
                    blossom = [False] * n
                    mark_path(v, curbase, to, blossom)
                    mark_path(to, curbase, v, blossom)
                    for i in range(n):
                        if blossom[base[i]]:
                            base[i] = curbase
                            if not used[i]:
                                used[i] = True
                                q.append(i)
                elif parent[to] == -1:
                    parent[to] = v
                    if match[to] == -1:
                        return to
                    to_m = match[to]
                    used[to_m] = True
                    q.append(to_m)
        return -1

    for i in range(n):
        if match[i] == -1:
            v = find_path(i)
            while v != -1:
                pv = parent[v]
                ppv = match[pv]
                match[v] = pv
                match[pv] = v
                v = ppv

    return [(u, match[u]) for u in range(n) if match[u] > u]


def validate_matching(n: int, edges: list[tuple[int, int]], matching: list[tuple[int, int]]) -> None:
    edge_set = {(min(u, v), max(u, v)) for u, v in edges if u != v}
    used = [False] * n
    for u, v in matching:
        assert (min(u, v), max(u, v)) in edge_set, f"Non-edge {(u, v)} in matching"
        assert not used[u] and not used[v], f"Vertex reused in matching {(u, v)}"
        used[u] = used[v] = True


def brute_force_max_matching(n: int, edges: list[tuple[int, int]]) -> int:
    """Exact DP over bitmasks O(E * 2^n) for small n <= 12."""
    adj_mask = [0] * n
    for u, v in edges:
        if u != v:
            adj_mask[u] |= 1 << v
            adj_mask[v] |= 1 << u
    memo: dict[int, int] = {0: 0}

    def solve(mask: int) -> int:
        if mask in memo:
            return memo[mask]
        lsb = mask & -mask
        u = lsb.bit_length() - 1
        rest = mask ^ lsb
        best = solve(rest)
        nbrs = adj_mask[u] & rest
        while nbrs:
            vb = nbrs & -nbrs
            best = max(best, 1 + solve(rest ^ vb))
            nbrs ^= vb
        memo[mask] = best
        return best

    return solve((1 << n) - 1)


def run_self_test() -> None:
    for k in (5, 7, 9):
        c_edges = [(i, (i + 1) % k) for i in range(k)]
        m = edmonds_blossom(k, c_edges)
        validate_matching(k, c_edges, m)
        assert len(m) == k // 2, f"C_{k}: expected {k//2}, got {len(m)}"

    petersen = (
        [(i, (i + 1) % 5) for i in range(5)]
        + [(i, i + 5) for i in range(5)]
        + [(5 + i, 5 + (i + 2) % 5) for i in range(5)]
    )
    mp = edmonds_blossom(10, petersen)
    validate_matching(10, petersen, mp)
    assert len(mp) == 5, f"Petersen expected 5, got {len(mp)}"

    rng = random.Random(3916)
    for trial in range(50):
        n = rng.randint(6, 10)
        p = rng.uniform(0.2, 0.55)
        edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
        m = edmonds_blossom(n, edges)
        validate_matching(n, edges, m)
        opt = brute_force_max_matching(n, edges)
        assert len(m) == opt, f"Trial {trial}: blossom={len(m)} != opt={opt}"

    n = 100
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < 0.08]
    m100 = edmonds_blossom(n, edges)
    validate_matching(n, edges, m100)
    assert len(m100) >= 40, f"Expected large matching on G(100,0.08), got {len(m100)}"
    print(f"[PASS] Edmonds Blossom self-test: C5/C7/C9 + Petersen(|M|=5) + 50/50 exact oracle + n=100(|M|={len(m100)})")


def main() -> None:
    ap = argparse.ArgumentParser(description="Edmonds' Blossom Maximum Cardinality Matching Engine.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()


if __name__ == "__main__":
    main()
