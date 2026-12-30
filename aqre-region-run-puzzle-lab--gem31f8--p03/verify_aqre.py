#!/usr/bin/env python3
"""Exhaustive Aqre region-count & no-4-in-a-row puzzle uniqueness verifier."""
from collections import deque
import sys

PUZZLES = [
    {
        "name": "Puzzle 1 (4x4 Aqre)",
        "regions": [[0, 0, 1, 1], [0, 2, 2, 1], [3, 2, 4, 1], [3, 3, 4, 4]],
        "clues": {0: 2, 1: 3, 2: 2, 3: 2, 4: 0},
    },
    {
        "name": "Puzzle 2 (4x4 Aqre)",
        "regions": [[0, 0, 0, 1], [2, 2, 0, 1], [2, 3, 4, 1], [2, 3, 4, 4]],
        "clues": {0: 4, 1: 1, 2: 2, 3: 1, 4: 1},
    },
]

def solve_aqre(reg_grid, reg_clues):
    reg_cells = {}
    for r in range(4):
        for c in range(4):
            reg_cells.setdefault(reg_grid[r][c], []).append((r, c))
    sols = []
    for mask in range(1, (1 << 16) - 1):
        # No 4 consecutive identical (shaded or unshaded) cells in any row or column
        bad = False
        for r in range(4):
            rb = (mask >> (r * 4)) & 0xF
            if rb == 0 or rb == 0xF:
                bad = True
                break
        if bad:
            continue
        for c in range(4):
            s = sum((mask >> (r * 4 + c)) & 1 for r in range(4))
            if s == 0 or s == 4:
                bad = True
                break
        if bad:
            continue
        for rid, target in reg_clues.items():
            cnt = sum((mask >> (r * 4 + c)) & 1 for (r, c) in reg_cells[rid])
            if cnt != target:
                bad = True
                break
        if bad:
            continue
        shaded = [(r, c) for r in range(4) for c in range(4) if (mask >> (r * 4 + c)) & 1]
        sset = set(shaded)
        q = deque([shaded[0]])
        vis = {shaded[0]}
        while q:
            r, c = q.popleft()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in sset and nb not in vis:
                    vis.add(nb)
                    q.append(nb)
        if len(vis) != len(sset):
            continue
        sols.append(shaded)
    return sols

def main():
    ok = True
    for p in PUZZLES:
        sols = solve_aqre(p["regions"], p["clues"])
        print(f"{p['name']}: SOLUTIONS={len(sols)}")
        if len(sols) != 1:
            ok = False
        else:
            print("  Shaded cells:", sols[0])
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
