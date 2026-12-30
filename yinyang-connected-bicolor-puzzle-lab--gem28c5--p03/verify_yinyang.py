#!/usr/bin/env python3
"""Exact exhaustive uniqueness verifier for Yin-Yang 4x4 puzzles (Batch 28 P03)."""
import collections

def valid_yinyang(g):
    for r in range(3):
        for c in range(3):
            s = g[r][c] + g[r][c+1] + g[r+1][c] + g[r+1][c+1]
            if s in (0, 4):
                return False
    for color in (0, 1):
        cells = [(r, c) for r in range(4) for c in range(4) if g[r][c] == color]
        if not cells:
            return False
        vis = {cells[0]}
        q = collections.deque([cells[0]])
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < 4 and 0 <= nc < 4 and g[nr][nc] == color and (nr, nc) not in vis:
                    vis.add((nr, nc))
                    q.append((nr, nc))
        if len(vis) != len(cells):
            return False
    return True

def solve(clues):
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r*4 + c)) & 1 for c in range(4)] for r in range(4)]
        if all(g[r][c] == v for (r, c), v in clues.items()) and valid_yinyang(g):
            sols.append(g)
    return sols

PUZZLES = [
    ("Puzzle 1", {(0,0):0, (0,3):1, (1,2):1, (2,3):0}, [[0,1,1,1],[0,0,1,0],[0,1,1,0],[0,0,0,0]]),
    ("Puzzle 2", {(0,3):1, (1,1):1, (2,2):1, (2,3):1, (3,3):0}, [[0,0,0,1],[0,1,0,1],[0,1,1,1],[0,0,0,0]]),
]

for name, clues, expected in PUZZLES:
    sols = solve(clues)
    assert len(sols) == 1, f"{name} expected SOLUTIONS=1, got {len(sols)}"
    assert sols[0] == expected, f"{name} solution mismatch: {sols[0]}"
    print(f"[PASS] Yin-Yang {name} (4x4): SOLUTIONS=1, matches embedded solution.")
