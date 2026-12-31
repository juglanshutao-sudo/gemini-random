#!/usr/bin/env python3
"""Exhaustive 2^16 verifier for P04 Four-Cells 4x4 puzzles (Batch 72, gem72u6)."""
from collections import deque

PUZZLES = [
    ("FC-1", {1: 1, 2: 1, 5: 2, 10: 2, 13: 1, 14: 1}),
    ("FC-2", {1: 2, 4: 1, 6: 2, 9: 2, 11: 1, 14: 2}),
]

def comp_sizes(mask):
    vis = [False] * 16
    sizes = []
    for i in range(16):
        if vis[i]: continue
        col = (mask >> i) & 1
        q = deque([i]); vis[i] = True; cnt = 0
        while q:
            u = q.popleft(); cnt += 1
            r, c = divmod(u, 4)
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4:
                    v = nr * 4 + nc
                    if not vis[v] and ((mask >> v) & 1) == col:
                        vis[v] = True; q.append(v)
        sizes.append(cnt)
    return sizes

def same_nbrs(mask, idx):
    r, c = divmod(idx, 4)
    col = (mask >> idx) & 1
    return sum(
        1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1))
        if 0 <= r + dr < 4 and 0 <= c + dc < 4 and ((mask >> ((r + dr) * 4 + (c + dc))) & 1) == col
    )

def solve_all(clues):
    sols = []
    for mask in range(1 << 16):
        if not (mask & 1):  # Cell 0 fixed black
            continue
        if bin(mask).count("1") != 8:
            continue
        if any(same_nbrs(mask, k) != v for k, v in clues.items()):
            continue
        if all(s == 4 for s in comp_sizes(mask)):
            sols.append([i for i in range(16) if (mask >> i) & 1])
    return sols

if __name__ == "__main__":
    for name, clues in PUZZLES:
        sols = solve_all(clues)
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0] if sols else []}")
        assert len(sols) == 1, f"{name} not unique!"
