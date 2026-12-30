#!/usr/bin/env python3
"""Exact solver & uniqueness verifier for Thermometers puzzles (Batch 27 P04)."""
PUZZLES = [
    {
        "name": "Puzzle 1 (4x4)",
        "thermos": [
            [(0,0),(0,1),(0,2)], [(0,3),(1,3),(2,3)], [(1,0),(1,1),(1,2)],
            [(2,0),(2,1),(2,2)], [(3,0),(3,1)], [(3,3),(3,2)]
        ],
        "row_clues": [3, 2, 3, 2],
        "col_clues": [4, 2, 1, 3],
        "sol": [[1,1,0,1],[1,0,0,1],[1,1,1,0],[1,0,0,1]],
    },
    {
        "name": "Puzzle 2 (4x4)",
        "thermos": [
            [(0,0),(1,0),(2,0)], [(3,0),(3,1),(3,2)], [(0,1),(0,2),(0,3)],
            [(1,1),(1,2)], [(2,1),(2,2)], [(3,3),(2,3),(1,3)]
        ],
        "row_clues": [3, 2, 3, 3],
        "col_clues": [3, 4, 2, 2],
        "sol": [[1,1,1,0],[1,1,0,0],[0,1,1,1],[1,1,0,1]],
    },
]

def count_solutions(thermos, rc, cc):
    sols = []
    def bt(ti, grid):
        if ti == len(thermos):
            if [sum(row) for row in grid] == rc and [sum(grid[r][c] for r in range(4)) for c in range(4)] == cc:
                sols.append([row[:] for row in grid])
            return
        t = thermos[ti]
        for fill in range(len(t) + 1):
            for k, (r, c) in enumerate(t):
                grid[r][c] = 1 if k < fill else 0
            bt(ti + 1, grid)
    bt(0, [[0]*4 for _ in range(4)])
    return sols

for p in PUZZLES:
    sols = count_solutions(p["thermos"], p["row_clues"], p["col_clues"])
    assert len(sols) == 1, f"{p['name']} expected 1 solution, got {len(sols)}"
    assert sols[0] == p["sol"], f"{p['name']} solution mismatch"
    print(f"[PASS] Thermometers {p['name']}: SOLUTIONS=1, matches embedded solution.")
