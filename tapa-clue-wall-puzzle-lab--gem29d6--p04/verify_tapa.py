#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Tapa 4x4 puzzles (Batch 29 P04)."""

MOORE_CW = [(-1,-1),(-1,0),(-1,1),(0,1),(1,1),(1,0),(1,-1),(0,-1)]
PUZZLES = [
    ({(0, 2): (5,), (1, 0): (5,), (3, 1): (1, 3)}, [[1, 1, 0, 1], [0, 1, 1, 1], [1, 1, 0, 1], [1, 0, 1, 1]]),
    ({(1, 2): (7,), (2, 1): (7,)}, [[0, 1, 1, 1], [1, 1, 0, 1], [1, 0, 1, 1], [1, 1, 1, 0]]),
]

def tapa_clue(grid, r, c):
    ring = [grid[r+dr][c+dc] if 0 <= r+dr < 4 and 0 <= c+dc < 4 else 0 for dr, dc in MOORE_CW]
    if all(x == 0 for x in ring): return (0,)
    if all(x == 1 for x in ring): return (8,)
    z = ring.index(0)
    rot = ring[z:] + ring[:z]
    runs, cur = [], 0
    for x in rot:
        if x == 1: cur += 1
        elif cur > 0: runs.append(cur); cur = 0
    if cur > 0: runs.append(cur)
    return tuple(sorted(runs))

def valid_wall(grid):
    for r in range(3):
        for c in range(3):
            if grid[r][c] and grid[r+1][c] and grid[r][c+1] and grid[r+1][c+1]:
                return False
    blacks = [(r,c) for r in range(4) for c in range(4) if grid[r][c] == 1]
    if not blacks: return False
    q, seen = [blacks[0]], {blacks[0]}
    while q:
        cr, cc = q.pop()
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = cr+dr, cc+dc
            if 0 <= nr < 4 and 0 <= nc < 4 and grid[nr][nc] == 1 and (nr,nc) not in seen:
                seen.add((nr,nc)); q.append((nr,nc))
    return len(seen) == len(blacks)

for idx, (clues, expected) in enumerate(PUZZLES, 1):
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
        if all(g[r][c] == 0 and tapa_clue(g, r, c) == target for (r,c), target in clues.items()) and valid_wall(g):
            sols.append(g)
    assert len(sols) == 1, f"Tapa Puzzle {idx} has {len(sols)} solutions!"
    assert sols[0] == expected, f"Tapa Puzzle {idx} mismatch!"
    print(f"[PASS] Tapa Puzzle {idx} (4x4): SOLUTIONS=1, matches embedded solution.")
