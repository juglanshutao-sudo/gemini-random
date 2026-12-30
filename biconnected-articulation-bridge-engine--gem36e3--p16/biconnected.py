#!/usr/bin/env python3
"""Iterative Tarjan algorithm for articulation points, bridges, and biconnected components."""
import random

def tarjan_biconnected(n: int, edges: list) -> tuple:
    adj = [[] for _ in range(n)]
    for eid, (u, v) in enumerate(edges):
        adj[u].append((v, eid))
        adj[v].append((u, eid))

    disc = [-1] * n
    low = [0] * n
    parent = [-1] * n
    parent_edge = [-1] * n
    timer = 0
    art = set()
    bridges = []
    edge_stack = []
    bccs = []

    for start in range(n):
        if disc[start] != -1:
            continue
        disc[start] = low[start] = timer
        timer += 1
        root_children = 0
        stack = [(start, 0)]
        while stack:
            u, idx = stack[-1]
            if idx < len(adj[u]):
                stack[-1] = (u, idx + 1)
                v, eid = adj[u][idx]
                if eid == parent_edge[u]:
                    continue
                if disc[v] == -1:
                    parent[v] = u
                    parent_edge[v] = eid
                    edge_stack.append(eid)
                    disc[v] = low[v] = timer
                    timer += 1
                    if u == start:
                        root_children += 1
                    stack.append((v, 0))
                elif disc[v] < disc[u]:
                    edge_stack.append(eid)
                    if disc[v] < low[u]:
                        low[u] = disc[v]
            else:
                stack.pop()
                p = parent[u]
                if p != -1:
                    if low[u] < low[p]:
                        low[p] = low[u]
                    if low[u] >= disc[p]:
                        if p != start:
                            art.add(p)
                        comp = []
                        while edge_stack:
                            top = edge_stack.pop()
                            comp.append(top)
                            if top == parent_edge[u]:
                                break
                        bccs.append(sorted(comp))
                    if low[u] > disc[p]:
                        bridges.append(parent_edge[u])
        if root_children > 1:
            art.add(start)

    return sorted(art), sorted(bridges), bccs

def brute_oracle(n: int, edges: list) -> tuple:
    def num_components(skip_v=-1, skip_e=-1):
        seen = [False] * n
        comps = 0
        adj = [[] for _ in range(n)]
        for eid, (u, v) in enumerate(edges):
            if eid == skip_e or u == skip_v or v == skip_v:
                continue
            adj[u].append(v); adj[v].append(u)
        for i in range(n):
            if i == skip_v or seen[i]:
                continue
            comps += 1
            st = [i]; seen[i] = True
            while st:
                x = st.pop()
                for y in adj[x]:
                    if not seen[y]:
                        seen[y] = True; st.append(y)
        return comps

    base = num_components()
    art = [v for v in range(n) if num_components(skip_v=v) > base]
    bridges = [eid for eid in range(len(edges)) if num_components(skip_e=eid) > base]
    return art, bridges

if __name__ == "__main__":
    rng = random.Random(36016)
    for t in range(40):
        n = rng.randint(2, 16)
        m = rng.randint(0, n * 2)
        edges = []
        seen_e = set()
        for _ in range(m):
            u, v = rng.randrange(n), rng.randrange(n)
            if u == v:
                continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b) not in seen_e:
                seen_e.add((a, b))
                edges.append((a, b))
        art, br, bccs = tarjan_biconnected(n, edges)
        o_art, o_br = brute_oracle(n, edges)
        assert art == o_art, f"Articulation mismatch on test {t}: {art} != {o_art}"
        assert br == o_br, f"Bridge mismatch on test {t}: {br} != {o_br}"
        all_bcc_edges = sorted(e for c in bccs for e in c)
        assert all_bcc_edges == list(range(len(edges))), "BCC edge partition mismatch"
    n_big = 20000
    big_edges = [(i, i + 1) for i in range(n_big - 1)]
    art_b, br_b, bccs_b = tarjan_biconnected(n_big, big_edges)
    assert len(art_b) == n_big - 2 and len(br_b) == n_big - 1 and len(bccs_b) == n_big - 1
    print(f"[PASS] biconnected engine: 40/40 oracle tests + {n_big}-node iterative chain stress test passed")
