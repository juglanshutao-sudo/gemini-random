#!/usr/bin/env python3
"""Exhaustive 2^16 uniqueness verifier for both 4x4 Kuroshuto puzzles."""
from collections import deque

PUZZLES = [
    ("Kuroshuto-1", {(0,3):3,(1,1):1,(2,0):3,(3,2):3,(3,3):3}, [[1,0,1,0],[0,0,0,0],[0,1,0,1],[1,0,0,0]]),
    ("Kuroshuto-2", {(0,0):2,(1,1):2,(3,0):3,(3,1):3}, [[0,1,0,0],[0,0,0,1],[1,0,0,0],[0,0,0,1]]),
]

def is_valid(grid, clues):
    N = 4
    whites = []
    for r in range(N):
        for c in range(N):
            if grid[r][c] == 0:
                whites.append((r, c))
            else:
                if (r, c) in clues: return False
                if r + 1 < N and grid[r + 1][c] == 1: return False
                if c + 1 < N and grid[r][c + 1] == 1: return False
    if not whites: return False
    ws = {whites[0]}; q = deque([whites[0]])
    while q:
        rr, cc = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = rr+dr, cc+dc
            if 0<=nr<N and 0<=nc<N and grid[nr][nc]==0 and (nr, nc) not in ws:
                ws.add((nr, nc)); q.append((nr, nc))
    if len(ws) != len(whites): return False
    for (r, c), k in clues.items():
        if not any(0<=r+dr<N and 0<=c+dc<N and grid[r+dr][c+dc]==1 for dr, dc in ((-k,0),(k,0),(0,-k),(0,k))):
            return False
    return True

if __name__ == "__main__":
    for name, clues, expected in PUZZLES:
        sols = []
        for mask in range(1 << 16):
            g = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
            if is_valid(g, clues):
                sols.append(g)
        assert len(sols) == 1, f"{name}: expected 1 solution, got {len(sols)}"
        assert sols[0] == expected, f"{name}: solution mismatch"
        print(f"[PASS] {name}: unique solution verified (2^16 exhaustive)")
