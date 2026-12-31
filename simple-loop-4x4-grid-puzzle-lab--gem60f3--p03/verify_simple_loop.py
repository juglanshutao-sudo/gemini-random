#!/usr/bin/env python3
"""Exhaustive verifier for 4x4 Simple Loop puzzles (24 edges -> 2^24? No, fast DFS over 16 cells!)."""
# A Simple Loop visits every non-black cell in a single orthogonal closed cycle (each white cell degree 2).
PUZZLES = {
    "SL-1": {"black": {0, 6}},            # 14 white cells
    "SL-2": {"black": {0, 9}},            # 14 white cells
}

def solve_simple_loop(black_set):
    white = sorted(set(range(16)) - black_set)
    wset = set(white)
    # Build adjacency
    adj = {}
    for u in white:
        r, c = divmod(u, 4)
        adj[u] = []
        for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr * 4 + nc
                if v in wset:
                    adj[u].append(v)
    start = white[0]
    sols = set()
    visited = {start}
    path = [start]

    def dfs(u):
        if len(path) == len(white):
            if start in adj[u]:
                # Canonicalize undirected edge set
                edges = []
                for i in range(len(path)):
                    a, b = path[i], path[(i + 1) % len(path)]
                    edges.append((min(a, b), max(a, b)))
                sols.add(tuple(sorted(edges)))
            return
        for v in adj[u]:
            if v not in visited:
                visited.add(v)
                path.append(v)
                dfs(v)
                path.pop()
                visited.remove(v)

    dfs(start)
    return list(sols)

if __name__ == "__main__":
    for name, puz in PUZZLES.items():
        sols = solve_simple_loop(puz["black"])
        print(f"{name}: SOLUTIONS={len(sols)} EDGES={list(sols[0]) if sols else []}")
        assert len(sols) == 1, f"{name} expected unique solution, got {len(sols)}"
