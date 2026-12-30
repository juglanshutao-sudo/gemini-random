#!/usr/bin/env python3
"""
Hierholzer O(V + E) Eulerian Circuit & Semi-Eulerian Path Engine.
Supports directed and undirected multigraphs with self-loops and isolated vertices.
"""
import argparse, random
from collections import Counter, defaultdict, deque


def _is_connected_non_isolated(n: int, edges, directed: bool) -> bool:
    adj = defaultdict(list)
    active = set()
    for u, v in edges:
        active.add(u); active.add(v)
        adj[u].append(v)
        adj[v].append(u)
    if not active:
        return True
    start = next(iter(active))
    seen = {start}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nxt in adj[cur]:
            if nxt not in seen:
                seen.add(nxt); q.append(nxt)
    return len(seen) == len(active)


def find_eulerian_directed(n: int, edges: list[tuple[int, int]]):
    """Return (kind, path) where kind in {'circuit', 'path', 'none'}."""
    if not edges:
        return ("circuit", [0] if n > 0 else [])
    if not _is_connected_non_isolated(n, edges, directed=True):
        return ("none", [])
    indeg = [0] * n
    outdeg = [0] * n
    adj = [[] for _ in range(n)]
    for u, v in edges:
        outdeg[u] += 1; indeg[v] += 1
        adj[u].append(v)
    starts, ends = [], []
    for v in range(n):
        diff = outdeg[v] - indeg[v]
        if diff == 1: starts.append(v)
        elif diff == -1: ends.append(v)
        elif diff != 0: return ("none", [])
    if len(starts) == 0 and len(ends) == 0:
        kind = "circuit"
        start = next(v for v in range(n) if outdeg[v] > 0)
    elif len(starts) == 1 and len(ends) == 1:
        kind = "path"
        start = starts[0]
    else:
        return ("none", [])

    # Iterative Hierholzer
    stack = [start]
    circuit = []
    while stack:
        v = stack[-1]
        if adj[v]:
            stack.append(adj[v].pop())
        else:
            circuit.append(stack.pop())
    circuit.reverse()
    if len(circuit) != len(edges) + 1:
        return ("none", [])
    return (kind, circuit)


def find_eulerian_undirected(n: int, edges: list[tuple[int, int]]):
    """Return (kind, path) where kind in {'circuit', 'path', 'none'}."""
    if not edges:
        return ("circuit", [0] if n > 0 else [])
    if not _is_connected_non_isolated(n, edges, directed=False):
        return ("none", [])
    deg = [0] * n
    adj = [[] for _ in range(n)]
    for eid, (u, v) in enumerate(edges):
        deg[u] += 1; deg[v] += 1
        adj[u].append((v, eid))
        if u != v:
            adj[v].append((u, eid))
    odd = [v for v in range(n) if deg[v] % 2 == 1]
    if len(odd) == 0:
        kind = "circuit"
        start = next(v for v in range(n) if deg[v] > 0)
    elif len(odd) == 2:
        kind = "path"
        start = odd[0]
    else:
        return ("none", [])

    used = [False] * len(edges)
    it = [0] * n
    stack = [start]
    circuit = []
    while stack:
        v = stack[-1]
        while it[v] < len(adj[v]) and used[adj[v][it[v]][1]]:
            it[v] += 1
        if it[v] < len(adj[v]):
            nxt, eid = adj[v][it[v]]
            it[v] += 1
            used[eid] = True
            stack.append(nxt)
        else:
            circuit.append(stack.pop())
    circuit.reverse()
    if len(circuit) != len(edges) + 1:
        return ("none", [])
    return (kind, circuit)


def verify_walk(edges, path, directed: bool) -> bool:
    if not edges:
        return len(path) == 0
    if len(path) != len(edges) + 1:
        return False
    if directed:
        return Counter(edges) == Counter(zip(path, path[1:]))
    norm = lambda a, b: (a, b) if a <= b else (b, a)
    return Counter(norm(u, v) for u, v in edges) == Counter(norm(u, v) for u, v in zip(path, path[1:]))


def run_self_test():
    # 1. Disconnected multigraph -> none
    assert find_eulerian_directed(4, [(0, 1), (1, 0), (2, 3), (3, 2)])[0] == "none"
    assert find_eulerian_undirected(4, [(0, 1), (1, 0), (2, 3), (3, 2)])[0] == "none"
    # 2. Isolated vertex + self-loops + parallel edges
    k, p = find_eulerian_directed(4, [(0, 0), (0, 1), (1, 2), (2, 0), (0, 1), (1, 0)])
    assert k == "circuit" and verify_walk([(0, 0), (0, 1), (1, 2), (2, 0), (0, 1), (1, 0)], p, True)
    ku, pu = find_eulerian_undirected(4, [(0, 0), (0, 1), (1, 2), (2, 0), (0, 2)])
    assert ku == "path" and verify_walk([(0, 0), (0, 1), (1, 2), (2, 0), (0, 2)], pu, False)
    # 3. 100 random Eulerian directed & undirected multigraphs (planted walk -> guaranteed Eulerian)
    rng = random.Random(4242)
    for trial in range(100):
        n = rng.randint(4, 15)
        m = rng.randint(6, 40)
        seq = [rng.randrange(n) for _ in range(m)]
        if trial % 2 == 0:
            seq.append(seq[0]) # circuit
        edges = list(zip(seq, seq[1:]))
        rng.shuffle(edges)
        kd, pd = find_eulerian_directed(n, edges)
        assert kd in ("circuit", "path") and verify_walk(edges, pd, True), f"Dir fail trial {trial}"
        ku, pu = find_eulerian_undirected(n, edges)
        assert ku in ("circuit", "path") and verify_walk(edges, pu, False), f"Undir fail trial {trial}"
    # 4. Large stress test: m=20000 edges
    big_seq = [i % 500 for i in range(20000)] + [0]
    big_edges = list(zip(big_seq, big_seq[1:]))
    kd, pd = find_eulerian_directed(500, big_edges)
    assert kd == "circuit" and verify_walk(big_edges, pd, True)
    print("[PASS] Hierholzer Eulerian Engine self-test: disconnected + self-loops/multigraph + 100/100 planted trials + m=20000 stress test")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test or True:
        run_self_test()


if __name__ == "__main__":
    main()
