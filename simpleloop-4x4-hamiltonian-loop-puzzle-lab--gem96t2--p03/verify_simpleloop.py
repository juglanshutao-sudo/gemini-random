#!/usr/bin/env python3
"""Exhaustive verifier for Simple Loop 4x4 (Hamiltonian cycle on white cells)."""

N = 4
# Horizontal edges: (r, c)-(r, c+1) for r in 0..3, c in 0..2 -> 12 edges
# Vertical edges: (r, c)-(r+1, c) for r in 0..2, c in 0..3 -> 12 edges
EDGES = []
for r in range(N):
    for c in range(N - 1):
        EDGES.append((r * N + c, r * N + c + 1))
for r in range(N - 1):
    for c in range(N):
        EDGES.append((r * N + c, (r + 1) * N + c))

PUZZLES = {
    "SL-1": {0, 6},         # cells (0,0) and (1,2) blocked -> 14 white cells, unique Hamiltonian cycle
    "SL-2": {0, 1, 4, 10},  # cells (0,0), (0,1), (1,0), (2,2) blocked -> 12 white cells, unique cycle
}


def solve_simple_loop(blocked):
    whites = [i for i in range(N * N) if i not in blocked]
    if not whites:
        return []
    valid_edges = [idx for idx, (u, v) in enumerate(EDGES) if u not in blocked and v not in blocked]
    adj = {w: [] for w in whites}
    for idx in valid_edges:
        u, v = EDGES[idx]
        adj[u].append((v, idx))
        adj[v].append((u, idx))
    start = whites[0]
    target_len = len(whites)
    sols = set()

    def dfs(u, visited_mask, path_edges):
        if len(path_edges) == target_len:
            return
        for v, eidx in adj[u]:
            if v == start and len(path_edges) == target_len - 1:
                sols.add(frozenset(path_edges + [eidx]))
            elif not (visited_mask & (1 << v)):
                dfs(v, visited_mask | (1 << v), path_edges + [eidx])

    dfs(start, 1 << start, [])
    return [sorted(s) for s in sols]


if __name__ == "__main__":
    for name, blk in PUZZLES.items():
        sols = solve_simple_loop(blk)
        print(f"{name}: blocked={sorted(blk)} SOLUTIONS={len(sols)} EDGES={sols[0] if sols else None}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
    print("SIMPLE LOOP 4x4 VERIFIER PASS")
