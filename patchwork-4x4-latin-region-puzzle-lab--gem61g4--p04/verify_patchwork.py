#!/usr/bin/env python3
"""Exhaustive unique-solution verifier for Patchwork 4x4 (P04, gem61g4).
Rules:
  - Fill 4x4 grid with digits 1..4 so every row, column, and irregular 4-cell region contains 1..4 once.
"""

PUZZLES = [{'id': 'PW-1', 'regions': [[0, 0, 0, 1], [2, 0, 1, 1], [2, 2, 3, 1], [2, 3, 3, 3]], 'clues': {(2, 1): 1, (0, 3): 4, (3, 2): 2, (1, 3): 2}}, {'id': 'PW-2', 'regions': [[2, 2, 2, 0], [3, 2, 0, 0], [3, 3, 1, 0], [3, 1, 1, 1]], 'clues': {(1, 3): 1, (0, 1): 3, (0, 3): 2, (2, 0): 3}}]

def solve_patchwork(puz):
    regs = puz["regions"]
    clues = puz["clues"]
    grid = [[0] * 4 for _ in range(4)]
    row_m = [0] * 4
    col_m = [0] * 4
    reg_m = [0] * 4
    for (r, c), v in clues.items():
        b = 1 << v
        grid[r][c] = v
        row_m[r] |= b; col_m[c] |= b; reg_m[regs[r][c]] |= b
    empties = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == 0]
    sols = []
    def dfs(idx):
        if idx == len(empties):
            sols.append([row[:] for row in grid])
            return
        r, c = empties[idx]
        rg = regs[r][c]
        used = row_m[r] | col_m[c] | reg_m[rg]
        for v in range(1, 5):
            b = 1 << v
            if not (used & b):
                grid[r][c] = v
                row_m[r] |= b; col_m[c] |= b; reg_m[rg] |= b
                dfs(idx + 1)
                row_m[r] ^= b; col_m[c] ^= b; reg_m[rg] ^= b
                grid[r][c] = 0
    dfs(0)
    return sols

if __name__ == "__main__":
    for p in PUZZLES:
        sols = solve_patchwork(p)
        print(f"{p['id']}: SOLUTIONS={len(sols)}")
        if len(sols) == 1:
            print("  UNIQUE:", sols[0])
