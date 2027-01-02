#!/usr/bin/env python3
from collections import deque

def is_valid_loute(mask):
    grid = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
    for r in range(4):
        for c in range(4):
            if grid[r][c]:
                if r+1 < 4 and grid[r+1][c]: return False
                if c+1 < 4 and grid[r][c+1]: return False
    whites = [(r,c) for r in range(4) for c in range(4) if not grid[r][c]]
    if not whites: return False
    seen = {whites[0]}
    q = deque([whites[0]])
    while q:
        r, c = q.popleft()
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0<=nr<4 and 0<=nc<4 and not grid[nr][nc] and (nr,nc) not in seen:
                seen.add((nr,nc))
                q.append((nr,nc))
    return len(seen) == len(whites)

def cross_reach(grid, r, c):
    cnt = 1
    for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
        nr, nc = r+dr, c+dc
        while 0<=nr<4 and 0<=nc<4 and not grid[nr][nc]:
            cnt += 1
            nr += dr; nc += dc
    return cnt

PUZZLES = {
    "LT-1": {(0, 1): 4, (0, 3): 2, (1, 0): 4, (1, 1): 7},
    "LT-2": {(0, 1): 5, (0, 2): 5, (1, 0): 5, (1, 3): 4},
}

for name, clues in PUZZLES.items():
    sols = []
    for m in range(1<<16):
        if not is_valid_loute(m):
            continue
        g = [[(m >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
        if all(g[r][c] == 0 and cross_reach(g, r, c) == val for (r,c), val in clues.items()):
            blacks = [r*4+c for r in range(4) for c in range(4) if g[r][c]]
            sols.append(blacks)
    assert len(sols) == 1, f"{name} expected 1 solution, got {len(sols)}"
    print(f"{name}: SOLUTIONS={len(sols)} BLACKS={sols[0]}")
print("P03 LOUTE VERIFY PASS")
