#!/usr/bin/env python3
"""Exact exhaustive unique-solution verifier for P04 Usowan 4x4 levels."""
from collections import deque

REG = [[0, 0, 1, 1], [0, 0, 1, 1], [2, 2, 3, 3], [2, 2, 3, 3]]
LEVELS = [
    {(1, 0): 2, (0, 1): 1, (1, 2): 2, (1, 3): 1, (2, 1): 0, (3, 0): 2, (2, 3): 1, (3, 2): 3},
    {(0, 1): 1, (0, 0): 3, (0, 3): 0, (1, 2): 3, (3, 0): 0, (3, 1): 3, (2, 3): 2, (3, 2): 2},
]

def solve_usowan(clues):
    free = [(r, c) for r in range(4) for c in range(4) if (r, c) not in clues]
    reg_clues = {}
    for (r, c), v in clues.items():
        reg_clues.setdefault(REG[r][c], []).append((r, c, v))
    sols = []
    for mask in range(1 << len(free)):
        blk = set()
        ok = True
        for i, (r, c) in enumerate(free):
            if (mask >> i) & 1:
                if (r - 1, c) in blk or (r, c - 1) in blk:
                    ok = False; break
                blk.add((r, c))
        if not ok:
            continue
        for clist in reg_clues.values():
            lies = sum(1 for r, c, v in clist if sum(1 for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)) if (r+dr, c+dc) in blk) != v)
            if lies != 1:
                ok = False; break
        if not ok:
            continue
        whites = [(r, c) for r in range(4) for c in range(4) if (r, c) not in blk]
        q, vis = deque([whites[0]]), {whites[0]}
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 4 and 0 <= nc < 4 and (nr, nc) not in blk and (nr, nc) not in vis:
                    vis.add((nr, nc)); q.append((nr, nc))
        if len(vis) == len(whites):
            sols.append(sorted(blk))
            if len(sols) >= 2:
                break
    return sols

for idx, cl in enumerate(LEVELS, 1):
    sols = solve_usowan(cl)
    assert len(sols) == 1, f"Usowan Level {idx} has {len(sols)} solutions"
    print(f"Usowan Level {idx}: SOLUTIONS=1 VERIFIED -> {sols[0]}")
