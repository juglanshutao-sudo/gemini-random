#!/usr/bin/env python3
"""
Chu-Liu / Edmonds Directed Minimum Spanning Tree (Minimum Arborescence) Engine.
Exact cycle-contraction algorithm returning minimum arborescence total weight and selected edges.
"""
import argparse
import itertools
import math
import random
import sys
from typing import List, Optional, Tuple

sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))


def edmonds_dmst(n: int, root: int, edges: List[Tuple[int, int, float]]) -> Tuple[Optional[float], List[Tuple[int, int, float]]]:
    """
    Compute minimum-weight spanning arborescence rooted at `root`.
    edges: list of (u, v, w) directed edges.
    Returns (total_weight, chosen_edges) or (None, []) if not all vertices are reachable from root.
    """
    if n <= 0 or not (0 <= root < n):
        raise ValueError("Invalid vertex count or root")
    if n == 1:
        return 0.0, []

    # Keep original edge references (u, v, w, orig_edge)
    indexed = [(u, v, float(w), (u, v, float(w))) for u, v, w in edges if u != v]

    def _solve(num_v: int, r: int, elist):
        # 1. For each v != r, choose minimum incoming edge
        in_edge = [None] * num_v
        in_cost = [math.inf] * num_v
        for e in elist:
            u, v, w, orig = e
            if v == r:
                continue
            if w < in_cost[v]:
                in_cost[v] = w
                in_edge[v] = e

        for v in range(num_v):
            if v != r and in_edge[v] is None:
                return None

        # 2. Detect directed cycles in chosen incoming edges
        vis = [-1] * num_v
        comp = [-1] * num_v
        cid = 0
        for v in range(num_v):
            if v == r:
                continue
            cur = v
            while vis[cur] != v and comp[cur] == -1 and cur != r:
                vis[cur] = v
                cur = in_edge[cur][0]
            if cur != r and comp[cur] == -1:
                # Found cycle
                c_node = cur
                while True:
                    comp[c_node] = cid
                    c_node = in_edge[c_node][0]
                    if c_node == cur:
                        break
                cid += 1

        if cid == 0:
            # No cycles: return chosen edges
            return [in_edge[v] for v in range(num_v) if v != r]

        # Assign remaining vertices unique component IDs
        for v in range(num_v):
            if comp[v] == -1:
                comp[v] = cid
                cid += 1

        # 3. Contract cycles with reduced edge weights
        new_edges = []
        for e in elist:
            u, v, w, orig = e
            cu, cv = comp[u], comp[v]
            if cu != cv:
                nw = w - (in_cost[v] if v != r else 0.0)
                new_edges.append((cu, cv, nw, e))

        sub = _solve(cid, comp[r], new_edges)
        if sub is None:
            return None

        # 4. Expand: replace cycle incoming edge for the vertex entered from outside
        entered = set()
        result = []
        for _, _, _, wrapped in sub:
            result.append(wrapped)
            entered.add(wrapped[1])
        for v in range(num_v):
            if v != r and v not in entered:
                result.append(in_edge[v])
        return result

    chosen_wrapped = _solve(n, root, indexed)
    if chosen_wrapped is None:
        return None, []
    chosen_orig = [e[3] for e in chosen_wrapped]
    total = sum(e[2] for e in chosen_orig)
    return total, chosen_orig


def is_valid_arborescence(n: int, root: int, chosen: List[Tuple[int, int, float]]) -> bool:
    if len(chosen) != n - 1:
        return False
    indeg = [0] * n
    adj = [[] for _ in range(n)]
    for u, v, _ in chosen:
        if v == root:
            return False
        indeg[v] += 1
        adj[u].append(v)
    if any(indeg[v] != 1 for v in range(n) if v != root):
        return False
    seen = {root}
    stack = [root]
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return len(seen) == n


def brute_force_dmst(n: int, root: int, edges: List[Tuple[int, int, float]]) -> Optional[float]:
    # Deduplicate parallel edges by min weight for exact oracle
    best_e = {}
    for u, v, w in edges:
        if u != v and v != root:
            if (u, v) not in best_e or w < best_e[(u, v)]:
                best_e[(u, v)] = float(w)
    by_target = {v: [] for v in range(n) if v != root}
    for (u, v), w in best_e.items():
        by_target[v].append((u, v, w))
    targets = [v for v in range(n) if v != root]
    if any(not by_target[v] for v in targets):
        return None
    best = math.inf
    for combo in itertools.product(*(by_target[v] for v in targets)):
        if is_valid_arborescence(n, root, list(combo)):
            s = sum(e[2] for e in combo)
            if s < best:
                best = s
    return None if math.isinf(best) else best


def run_self_test():
    # 1. Disconnected graph
    w, ch = edmonds_dmst(4, 0, [(0, 1, 5), (2, 3, 2), (3, 2, 1)])
    assert w is None and ch == []

    # 2. Classic nested cycle graph
    edges_cyc = [(0, 1, 10), (0, 2, 10), (1, 2, 1), (2, 1, 1), (2, 3, 1), (3, 1, 1), (0, 3, 20)]
    w, ch = edmonds_dmst(4, 0, edges_cyc)
    bf = brute_force_dmst(4, 0, edges_cyc)
    assert abs(w - bf) < 1e-9 and is_valid_arborescence(4, 0, ch)

    # 3. 40 random directed graphs (n=5..6) vs exact brute-force oracle
    rng = random.Random(4116)
    for t in range(40):
        n = rng.choice([5, 6])
        root = rng.randrange(n)
        es = []
        for u in range(n):
            for v in range(n):
                if u != v and rng.random() < 0.55:
                    es.append((u, v, rng.randint(1, 25)))
        w_ed, ch_ed = edmonds_dmst(n, root, es)
        w_bf = brute_force_dmst(n, root, es)
        if w_bf is None:
            assert w_ed is None, f"Trial {t}: expected None, got {w_ed}"
        else:
            assert w_ed is not None and abs(w_ed - w_bf) < 1e-9, f"Trial {t}: {w_ed} != {w_bf}"
            assert is_valid_arborescence(n, root, ch_ed), f"Trial {t}: invalid arborescence"

    # 4. n=60 dense stress test
    n_big = 60
    es_big = [(i, (i + 1) % n_big, 1) for i in range(n_big)]
    for _ in range(400):
        u, v = rng.randrange(n_big), rng.randrange(n_big)
        if u != v:
            es_big.append((u, v, rng.randint(1, 100)))
    w_big, ch_big = edmonds_dmst(n_big, 0, es_big)
    assert w_big is not None and is_valid_arborescence(n_big, 0, ch_big)
    print("[PASS] Chu-Liu/Edmonds DMST self-test: disconnected + nested cycles + 40/40 brute-force oracle + n=60 stress test")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    run_self_test()
