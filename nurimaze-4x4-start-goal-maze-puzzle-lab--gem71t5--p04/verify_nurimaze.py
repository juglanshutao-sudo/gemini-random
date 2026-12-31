#!/usr/bin/env python3
"""Exhaustive 2^16 uniqueness verifier for P04 Nurimaze 4x4 puzzles."""
from collections import deque

PUZZLES = [
    ("NM-1", 12, 4, [1, 3], [9]),
    ("NM-2", 15, 7, [3, 10], [4]),
]

def solve_nurimaze(S, G, circles, crosses):
    sols = []
    for mask in range(1 << 16):
        if ((mask >> S) & 1) or ((mask >> G) & 1):
            continue
        if any((mask >> c) & 1 for c in circles) or any((mask >> x) & 1 for x in crosses):
            continue
        bad22 = False
        for r in range(3):
            for c in range(3):
                s = sum((mask >> ((r + dr) * 4 + (c + dc))) & 1 for dr in (0, 1) for dc in (0, 1))
                if s in (0, 4):
                    bad22 = True; break
            if bad22: break
        if bad22:
            continue
        whites = [i for i in range(16) if not ((mask >> i) & 1)]
        adj = {w: [] for w in whites}
        edges = 0
        for w in whites:
            r, c = divmod(w, 4)
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if v in adj:
                        adj[w].append(v)
                        if v > w: edges += 1
        if edges != len(whites) - 1:
            continue
        q = deque([S]); parent = {S: -1}
        while q:
            u = q.popleft()
            for v in adj[u]:
                if v not in parent:
                    parent[v] = u; q.append(v)
        if len(parent) != len(whites):
            continue
        path = set(); cur = G
        while cur != -1:
            path.add(cur); cur = parent[cur]
        if all(c in path for c in circles) and all(x not in path for x in crosses):
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for name, S, G, circles, crosses in PUZZLES:
        sols = solve_nurimaze(S, G, circles, crosses)
        assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
