#!/usr/bin/env python3
from itertools import permutations

PUZZLES = {
    "SB-1": [
        [0, 0, 1, 1],
        [2, 0, 1, 1],
        [2, 2, 3, 1],
        [2, 3, 3, 3],
    ],
    "SB-2": [
        [1, 1, 0, 0],
        [1, 1, 0, 2],
        [1, 3, 2, 2],
        [3, 3, 3, 2],
    ],
}

def is_connected(reg, rid):
    cells = [(r, c) for r in range(4) for c in range(4) if reg[r][c] == rid]
    vis = {cells[0]}; q = [cells[0]]
    while q:
        r, c = q.pop()
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nb = (r+dr, c+dc)
            if nb in cells and nb not in vis:
                vis.add(nb); q.append(nb)
    return len(vis) == len(cells)

def solve(reg):
    sols = []
    for cols in permutations(range(4)):
        if any(abs(cols[r] - cols[r+1]) <= 1 for r in range(3)):
            continue
        if len({reg[r][cols[r]] for r in range(4)}) == 4:
            sols.append(cols)
    return sols

if __name__ == "__main__":
    for name, reg in PUZZLES.items():
        assert all(is_connected(reg, i) for i in range(4)), f"{name} disconnected region"
        sols = solve(reg)
        print(f"{name}: SOLUTIONS={len(sols)} sol={sols[0] if sols else None}")
        assert len(sols) == 1
    print("PASS: All Star Battle 4x4 puzzles verified unique.")
