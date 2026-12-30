#!/usr/bin/env python3
"""Verify uniqueness of both 4x4 Nuribou puzzles via exhaustive 2^16 search."""
from collections import deque

def check_nuribou(grid, clues):
    for (r, c) in clues:
        if grid[r][c] == 1:
            return False
    vis = [[False]*4 for _ in range(4)]
    stripes = []
    for r in range(4):
        for c in range(4):
            if grid[r][c] == 1 and not vis[r][c]:
                q = deque([(r, c)]); vis[r][c] = True; cells = []
                while q:
                    cr, cc = q.popleft(); cells.append((cr, cc))
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        nr, nc = cr+dr, cc+dc
                        if 0<=nr<4 and 0<=nc<4 and grid[nr][nc]==1 and not vis[nr][nc]:
                            vis[nr][nc] = True; q.append((nr, nc))
                if len({x for x,_ in cells}) > 1 and len({y for _,y in cells}) > 1:
                    return False
                stripes.append(cells)
    for i in range(len(stripes)):
        for j in range(i+1, len(stripes)):
            if len(stripes[i]) == len(stripes[j]):
                for r1, c1 in stripes[i]:
                    for r2, c2 in stripes[j]:
                        if abs(r1-r2) == 1 and abs(c1-c2) == 1:
                            return False
    vis_w = [[False]*4 for _ in range(4)]
    for r in range(4):
        for c in range(4):
            if grid[r][c] == 0 and not vis_w[r][c]:
                q = deque([(r, c)]); vis_w[r][c] = True; cells = []; cl = []
                while q:
                    cr, cc = q.popleft(); cells.append((cr, cc))
                    if (cr, cc) in clues: cl.append(clues[(cr, cc)])
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        nr, nc = cr+dr, cc+dc
                        if 0<=nr<4 and 0<=nc<4 and grid[nr][nc]==0 and not vis_w[nr][nc]:
                            vis_w[nr][nc] = True; q.append((nr, nc))
                if len(cl) != 1 or len(cells) != cl[0]:
                    return False
    return True

PUZZLES = [
    ("NB-1", {(0, 0): 11, (3, 2): 2}, [[0,0,0,0],[0,0,0,0],[0,0,1,1],[0,1,0,0]]),
    ("NB-2", {(0, 1): 1, (0, 3): 6, (1, 0): 2, (3, 1): 1}, [[1,0,1,0],[0,1,0,0],[0,1,0,0],[1,0,1,0]]),
]
for name, clues, sol in PUZZLES:
    sols = []
    for mask in range(1 << 16):
        g = [[(mask >> (r*4+c)) & 1 for c in range(4)] for r in range(4)]
        if check_nuribou(g, clues):
            sols.append(g)
    assert len(sols) == 1 and sols[0] == sol, f"{name} failed: {len(sols)}"
    print(f"[PASS] {name}: unique 4x4 Nuribou solution verified (2^16 exhaustive)")
