#!/usr/bin/env python3
"""P03: Nurimeizu 4x4 Exhaustive Unique-Solution Verifier (Batch 110 / gem110h7)."""
from collections import deque

PUZZLES = {
    "NM-1": {"regions": [1, 1, 5, 6, 2, 1, 5, 6, 4, 0, 5, 6, 4, 0, 3, 3], "S": 0, "G": 15},
    "NM-2": {"regions": [4, 6, 6, 3, 0, 0, 0, 3, 5, 5, 1, 3, 2, 2, 1, 1], "S": 0, "G": 15},
}

def check_nurimeizu(mask: int, regions: list, s: int, g: int) -> bool:
    grid = [(mask >> i) & 1 for i in range(16)]
    if grid[s] == 1 or grid[g] == 1:
        return False
    reg_color = {}
    for i, r in enumerate(regions):
        if r in reg_color and reg_color[r] != grid[i]:
            return False
        reg_color[r] = grid[i]
    for r in range(3):
        for c in range(3):
            if len({grid[r*4+c], grid[r*4+c+1], grid[(r+1)*4+c], grid[(r+1)*4+c+1]}) == 1:
                return False
    whites = [i for i in range(16) if grid[i] == 0]
    if not whites:
        return False
    edges = sum(1 for i in whites if (i%4<3 and grid[i+1]==0)) + sum(1 for i in whites if (i//4<3 and grid[i+4]==0))
    if edges != len(whites) - 1:
        return False
    vis = {whites[0]}; q = deque([whites[0]])
    while q:
        u = q.popleft(); r, c = divmod(u, 4)
        for dr, dc in ((-1,0),(1,0),(0,-1),(0,1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < 4 and 0 <= nc < 4:
                v = nr*4+nc
                if grid[v] == 0 and v not in vis:
                    vis.add(v); q.append(v)
    return len(vis) == len(whites)

def solve_all(puz):
    return [[i for i in range(16) if (m >> i) & 1] for m in range(1 << 16) if check_nurimeizu(m, puz["regions"], puz["S"], puz["G"])]

if __name__ == "__main__":
    for name, puz in PUZZLES.items():
        sols = solve_all(puz)
        assert len(sols) == 1, f"{name} not unique: {len(sols)}"
        print(f"{name}: SOLUTIONS={len(sols)} BLACK={sols[0]}")
