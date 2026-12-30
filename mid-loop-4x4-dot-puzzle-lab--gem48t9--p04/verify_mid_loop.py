#!/usr/bin/env python3
"""Exhaustive uniqueness verifier for Mid-Loop 4x4 dot single-loop puzzles."""
N = 4

def all_simple_loops():
    adj_grid = {(r, c): [(r+dr, c+dc) for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)] if 0 <= r+dr < N and 0 <= c+dc < N]
                for r in range(N) for c in range(N)}
    loops = {}
    for sr in range(N):
        for sc in range(N):
            start = (sr, sc)
            stack = [(start, [start], {start})]
            while stack:
                u, path, vis = stack.pop()
                for v in adj_grid[u]:
                    if v == start and len(path) >= 4:
                        edges = frozenset(tuple(sorted((path[i], path[(i+1)%len(path)]))) for i in range(len(path)))
                        if edges not in loops:
                            loops[edges] = list(path)
                    elif v not in vis and v > start:
                        stack.append((v, path + [v], vis | {v}))
    return loops

def build_adj(edges):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    return adj

def seg_len_dir(adj, r, c, dr, dc):
    cr, cc, l = r, c, 0
    while (cr + dr, cc + dc) in adj.get((cr, cc), ()):
        cr += dr; cc += dc; l += 1
    return l

def midloop_ok(edges, dots):
    adj = build_adj(edges)
    for (r, c) in dots:
        if (r, c) not in adj:
            return False
        n1, n2 = adj[(r, c)]
        d1, d2 = (n1[0]-r, n1[1]-c), (n2[0]-r, n2[1]-c)
        if d1[0] + d2[0] != 0 or d1[1] + d2[1] != 0:
            return False
        if seg_len_dir(adj, r, c, d1[0], d1[1]) != seg_len_dir(adj, r, c, d2[0], d2[1]):
            return False
    return True

PUZZLES = [
    ("ML-1", [(0, 1), (2, 3), (3, 2), (1, 0)], 12),
    ("ML-2", [(0, 2), (1, 3), (3, 1), (2, 0)], 12),
]

if __name__ == "__main__":
    loops = all_simple_loops()
    for name, dots, exp_len in PUZZLES:
        sols = [p for e, p in loops.items() if midloop_ok(e, dots)]
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert len(sols[0]) == exp_len, f"{name}: expected len {exp_len}, got {len(sols[0])}"
        print(f"{name}: SOLUTIONS=1 loop_len={len(sols[0])} cyc={sols[0]}")
    print("ALL MID-LOOP PUZZLES VERIFIED UNIQUE.")
