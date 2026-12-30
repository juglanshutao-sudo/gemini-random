#!/usr/bin/env python3
"""Exact exhaustive uniqueness verifier for Aquarium 4x4 puzzles (Batch 28 P04)."""
import collections

def solve_aquarium(regions, row_t, col_t):
    reg_rows = collections.defaultdict(list)
    for r in range(4):
        for c in range(4):
            reg_rows[regions[r][c]].append((r, c))
    reg_ids = sorted(reg_rows.keys())
    opts = {}
    for rid in reg_ids:
        rp = sorted({r for r, _ in reg_rows[rid]}, reverse=True)
        opts[rid] = []
        for k in range(len(rp) + 1):
            fr = set(rp[:k])
            opts[rid].append([(r, c) for r, c in reg_rows[rid] if r in fr])
    sols = []
    grid = [[0]*4 for _ in range(4)]
    def bt(i):
        if i == len(reg_ids):
            if all(sum(grid[r]) == row_t[r] for r in range(4)) and all(sum(grid[r][c] for r in range(4)) == col_t[c] for c in range(4)):
                sols.append([row[:] for row in grid])
            return
        for cells in opts[reg_ids[i]]:
            for r, c in cells: grid[r][c] = 1
            bt(i + 1)
            for r, c in cells: grid[r][c] = 0
    bt(0)
    return sols

PUZZLES = [
    ("Puzzle 1", [[0,0,1,1],[0,2,2,1],[0,2,3,3],[4,4,3,3]], [0,1,3,2], [2,0,2,2], [[0,0,0,0],[1,0,0,0],[1,0,1,1],[0,0,1,1]]),
    ("Puzzle 2", [[0,1,1,2],[0,1,3,2],[4,3,3,2],[4,4,5,5]], [0,3,3,0], [1,2,2,1], [[0,0,0,0],[1,1,1,0],[0,1,1,1],[0,0,0,0]]),
]

for name, reg, rt, ct, exp in PUZZLES:
    sols = solve_aquarium(reg, rt, ct)
    assert len(sols) == 1, f"{name} expected SOLUTIONS=1, got {len(sols)}"
    assert sols[0] == exp, f"{name} mismatch"
    print(f"[PASS] Aquarium {name} (4x4): SOLUTIONS=1, matches embedded solution.")
